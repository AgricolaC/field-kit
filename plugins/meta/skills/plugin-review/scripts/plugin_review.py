#!/usr/bin/env python3
"""
Foreign-artifact review engine for field-kit.

`SkillAuditor` audits skills field-kit already owns and explicitly skips
vendored trees (`skill_auditor.py:73`). `TwoAxisReviewer` audits a diff we
wrote. `meta:cannibalize` is a prose recipe with no mechanical gate. Nothing
audits a *candidate* before adoption. This closes that.

Four layers, in increasing order of what field-kit had to author itself:

  structure   Wraps `claude plugin validate --strict` (official, deterministic,
              exit-1 in CI). Optionally runs the vendored per-component
              validators in ./ alongside this file.
  cost        Wraps `claude plugin details` for projected token cost. Extends
              field-kit's Context Token Budget Ceiling invariant, which today
              binds only subagent prompts and nothing on skills.
  usage       Reconstructs the `/skill-doctor` report from local session
              transcripts. `/skill-doctor` is gated off in this build, and its
              data is local telemetry rather than model calls -- so this arm
              costs nothing to run and works for non-Claude harnesses too.
  provenance  The part that exists nowhere upstream: license presence,
              dependency/network surface, description-vs-source drift, drift of
              vendored copies against the commit their header pins, and overlap
              against the skills already installed here.

Zero third-party dependencies, matching `SkillAuditor`.

The `Finding` shape is grafted from tonone-ai/tonone `team/shared/report_schema.py`
(MIT) -- it carries `recommendation` and `effort`, which field-kit's existing
`{rule, file, line, snippet, message}` lacks, and validates in `__post_init__`
so an invalid severity cannot be constructed.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Tuple

SCHEMA_VERSION = "2.0"

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")
EFFORTS = ("S", "M", "L")
BLOCKING = ("CRITICAL", "HIGH")


# --------------------------------------------------------------------------- #
# Report schema
# --------------------------------------------------------------------------- #


@dataclass
class Finding:
    severity: str
    title: str
    detail: str
    location: str
    recommendation: str
    effort: str
    id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}, got {self.severity!r}")
        if self.effort not in EFFORTS:
            raise ValueError(f"effort must be one of {EFFORTS}, got {self.effort!r}")


@dataclass
class ReviewReport:
    target: str
    layers_run: List[str] = field(default_factory=list)
    layers_skipped: Dict[str, str] = field(default_factory=dict)
    findings: List[Finding] = field(default_factory=list)
    facts: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    schema_version: str = SCHEMA_VERSION

    @property
    def counts(self) -> Dict[str, int]:
        out = {s: 0 for s in SEVERITIES}
        for f in self.findings:
            out[f.severity] += 1
        return out

    @property
    def blocked(self) -> bool:
        return any(f.severity in BLOCKING for f in self.findings)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "target": self.target,
            "layers_run": self.layers_run,
            "layers_skipped": self.layers_skipped,
            "blocked": self.blocked,
            "counts": self.counts,
            "duration_ms": round(self.duration_ms, 2),
            "findings": [asdict(f) for f in self.findings],
            "facts": self.facts,
        }


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #

TEXT_SUFFIXES = {
    ".md", ".py", ".sh", ".bash", ".zsh", ".ts", ".tsx", ".js", ".jsx", ".mjs",
    ".cjs", ".json", ".yaml", ".yml", ".toml", ".txt", ".rb", ".go", ".rs",
}

SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "build", ".venv", "venv"}

# A signal appearing in executable source is a behavior; the same signal in prose
# is a mention. `meta:cannibalize` documents "npm install" as a liability to avoid,
# and this scanner carries the pattern strings themselves -- neither runs anything.
CODE_SUFFIXES = {".py", ".ts", ".js", ".tsx", ".jsx", ".mjs", ".cjs", ".sh",
                 ".bash", ".zsh", ".rs", ".go", ".rb"}

SELF_PATH = Path(__file__).resolve()


def iter_files(root: Path, suffixes: Optional[set] = None) -> Iterable[Path]:
    suffixes = suffixes if suffixes is not None else TEXT_SUFFIXES
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            # A scanner matches its own pattern table; that is not a finding.
            if p.resolve() == SELF_PATH:
                continue
            if suffixes is None or p.suffix.lower() in suffixes:
                yield p


def downgrade(severity: str, steps: int = 2) -> str:
    """Lower a severity by `steps`, clamped at INFO."""
    return SEVERITIES[min(SEVERITIES.index(severity) + steps, len(SEVERITIES) - 1)]


def read_text(path: Path, limit: int = 400_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:limit]
    except OSError:
        return ""


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def have_claude_cli() -> bool:
    return shutil.which("claude") is not None


def run(cmd: List[str], cwd: Optional[Path] = None, timeout: int = 120) -> Tuple[int, str]:
    """Run a command, returning (exit_code, combined_output). Never raises."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except (OSError, ValueError) as exc:
        return 127, str(exc)


BLOCK_SCALAR = (">", ">-", ">+", "|", "|-", "|+")


def parse_frontmatter(text: str) -> Dict[str, str]:
    """Minimal YAML frontmatter reader -- flat `key: value` pairs and block scalars.

    Kept standalone so this engine can audit a candidate before field-kit's own
    lib is on the path. It must still read `description: >`: a candidate whose
    description folds would otherwise report as a one-char description, which is
    the cheapest-looking skill in any cost comparison and the least honest.
    """
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out: Dict[str, str] = {}
    lines = text[3:end].splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t", "-")):
            continue
        if ":" not in line:
            continue
        k, _, v = line.partition(":")
        v = v.strip()
        if v not in BLOCK_SCALAR:
            out[k.strip()] = v.strip("\"'")
            continue
        body: List[str] = []
        while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
            body.append(lines[i])
            i += 1
        while body and not body[-1].strip():
            body.pop()
        if not body:
            out[k.strip()] = ""
            continue
        pad = min(len(b) - len(b.lstrip()) for b in body if b.strip())
        kept = [b[pad:].rstrip() if b.strip() else "" for b in body]
        sep = "\n" if v.startswith("|") else " "
        out[k.strip()] = sep.join(x for x in kept if x) if sep == " " else "\n".join(kept)
    return out


# --------------------------------------------------------------------------- #
# Layer: structure  (wraps official `claude plugin validate --strict`)
# --------------------------------------------------------------------------- #


def layer_structure(target: Path, report: ReviewReport, strict: bool = True) -> None:
    if not have_claude_cli():
        report.layers_skipped["structure"] = "`claude` CLI not on PATH"
        return

    cmd = ["claude", "plugin", "validate", str(target)]
    if strict:
        cmd.append("--strict")
    code, out = run(cmd)
    report.layers_run.append("structure")
    report.facts["structure"] = {"exit_code": code, "strict": strict, "output": out.strip()}

    if code == 0:
        return

    # The validator prints one bullet per problem, prefixed with a marker glyph.
    problems = [
        ln.strip().lstrip("❯").strip()
        for ln in out.splitlines()
        if ln.strip().startswith("❯")
    ]
    if not problems:
        problems = [out.strip()[:400] or f"validator exited {code} with no parseable output"]

    for problem in problems:
        # A missing path is a genuine runtime load failure, not a style nit.
        is_load_failure = "Path not found" in problem or "load failure" in problem
        report.findings.append(
            Finding(
                severity="HIGH" if is_load_failure else "MEDIUM",
                title="Manifest or component validation failed",
                detail=problem,
                location=rel(target, target.parent) or str(target),
                recommendation=(
                    "Fix the manifest path or field. Reproduce with: "
                    f"claude plugin validate {target}" + (" --strict" if strict else "")
                ),
                effort="S",
                id="structure/plugin-validate",
            )
        )


def layer_structure_components(target: Path, report: ReviewReport) -> None:
    """Run the vendored per-component validators over agents and hook scripts."""
    here = Path(__file__).resolve().parent
    agent_validator = here / "validate-agent.sh"
    hook_linter = here / "hook-linter.sh"
    checked = {"agents": 0, "hook_scripts": 0}

    if agent_validator.exists():
        for agent_file in sorted((target / "agents").glob("*.md")) if (target / "agents").is_dir() else []:
            checked["agents"] += 1
            code, out = run(["bash", str(agent_validator), str(agent_file)])
            if code != 0:
                errs = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("❌")]
                report.findings.append(
                    Finding(
                        severity="MEDIUM",
                        title="Agent definition failed structural validation",
                        detail="; ".join(errs)[:500] or out.strip()[:500],
                        location=rel(agent_file, target),
                        recommendation="Fix the agent frontmatter fields the validator names.",
                        effort="S",
                        id="structure/validate-agent",
                    )
                )

    if hook_linter.exists():
        hooks_dir = target / "hooks"
        for hook_script in sorted(hooks_dir.glob("*.sh")) if hooks_dir.is_dir() else []:
            checked["hook_scripts"] += 1
            code, out = run(["bash", str(hook_linter), str(hook_script)])
            if code != 0:
                report.findings.append(
                    Finding(
                        severity="LOW",
                        title="Hook script failed lint",
                        detail=out.strip()[:500],
                        location=rel(hook_script, target),
                        recommendation="Address the hook-linter findings (shebang, set -euo pipefail, quoting).",
                        effort="S",
                        id="structure/hook-linter",
                    )
                )

    report.facts.setdefault("structure", {})["components_checked"] = checked


# --------------------------------------------------------------------------- #
# Layer: cost  (wraps official `claude plugin details`)
# --------------------------------------------------------------------------- #

_TOK_RE = re.compile(r"~?([\d.]+)\s*([km]?)", re.IGNORECASE)


def parse_tokens(raw: str) -> Optional[int]:
    m = _TOK_RE.search(raw.strip())
    if not m:
        return None
    value = float(m.group(1))
    suffix = m.group(2).lower()
    if suffix == "k":
        value *= 1_000
    elif suffix == "m":
        value *= 1_000_000
    return int(value)


def layer_cost(plugin_name: str, report: ReviewReport, always_on_ceiling: int) -> None:
    if not have_claude_cli():
        report.layers_skipped["cost"] = "`claude` CLI not on PATH"
        return

    code, out = run(["claude", "plugin", "details", plugin_name])
    report.layers_run.append("cost")
    if code != 0:
        report.layers_skipped["cost"] = f"`claude plugin details {plugin_name}` exited {code}"
        report.facts["cost"] = {"exit_code": code, "output": out.strip()[:400]}
        return

    always_on_total: Optional[int] = None
    components: Dict[str, Dict[str, Optional[int]]] = {}
    in_table = False

    for line in out.splitlines():
        stripped = line.strip()
        if stripped.startswith("Always-on:"):
            always_on_total = parse_tokens(stripped.split(":", 1)[1])
            continue
        if stripped.startswith("component") and "always-on" in stripped:
            in_table = True
            continue
        if in_table:
            if not stripped:
                in_table = False
                continue
            parts = stripped.split()
            if len(parts) >= 3:
                name = parts[0]
                components[name] = {
                    "always_on": parse_tokens(parts[-2]),
                    "on_invoke": parse_tokens(parts[-1]),
                }

    report.facts["cost"] = {
        "plugin": plugin_name,
        "always_on_total": always_on_total,
        "components": components,
    }

    if always_on_total is not None and always_on_total > always_on_ceiling:
        report.findings.append(
            Finding(
                severity="MEDIUM",
                title="Always-on token cost exceeds ceiling",
                detail=(
                    f"{plugin_name} adds ~{always_on_total} tokens to every session, "
                    f"over the configured ceiling of {always_on_ceiling}."
                ),
                location=f"{plugin_name} (plugin manifest)",
                recommendation=(
                    "Trim skill descriptions, or set disable-model-invocation on skills that "
                    "should be deliberate-invoke only -- that keeps discovery cost without "
                    "paying for ambient matching."
                ),
                effort="M",
                id="cost/always-on-ceiling",
            )
        )


# --------------------------------------------------------------------------- #
# Layer: usage  (free /skill-doctor substitute, from local transcripts)
# --------------------------------------------------------------------------- #


_AG_READ_TOOLS = {"view_file", "client_view_file", "read_file"}
_AG_PATH_KEYS = ("AbsolutePath", "absolute_path", "Path", "path", "file_path", "target_file")
_AG_CMD_KEYS = ("CommandLine", "command", "cmd")
_READ_CMDS = {"cat", "sed", "head", "grep", "tail", "nl", "rg", "bat", "less"}
_READ_CMD_VALUE_FLAGS = {
    "head": {"-n", "-c"},
    "tail": {"-n", "-c"},
    "sed": {"-e", "-f"},
    "grep": {"-e", "-f", "-m", "-A", "-B", "-C", "--include", "--exclude", "--exclude-dir"},
    "rg": {"-e", "-f", "-m", "-A", "-B", "-C", "-g", "--glob", "-t", "--type", "-T", "--type-not", "--max-count", "--regexp", "--file"},
    "bat": {"-r", "--line-range", "-l", "--language", "--style"},
    "nl": {"-b", "-d", "-f", "-h", "-i", "-l", "-n", "-p", "-s", "-v", "-w"},
}
_CMD_SEPS = {";", "&&", "||", "|", "&", "\n", "(", ")"}
_REDIRECT_OPS = {">", ">>", "<", "<<", "<<<", ">|", "&>", "&>>", ">&", "2>", "2>>", "1>", "1>>"}
_SHELL_KEYWORDS = {"if", "then", "elif", "else", "do", "while", "until", "!", "time"}
_WRAPPER_CMDS = {"sudo", "env", "command", "nohup", "xargs"}
_WRAPPER_VALUE_FLAGS = {
    "sudo": {"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U"},
    "env": {"-u", "-C", "-S"},
    "xargs": {"-n", "-P", "-I", "-L", "-E", "-s", "-d", "-a"},
}
_HEREDOC_START_RE = re.compile(
    r"<<(-?)\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"|([A-Za-z0-9_.-]+))"
)


def unique_bare_skill_map(owned: Iterable[str]) -> Dict[str, str]:
    """Map bare skill name -> `plugin:skill` only when the bare name is unique."""
    by_bare: Dict[str, List[str]] = {}
    for full in owned:
        if ":" not in full:
            continue
        _, bare = full.split(":", 1)
        by_bare.setdefault(bare, []).append(full)
    return {bare: matches[0] for bare, matches in by_bare.items() if len(matches) == 1}


def skill_from_path(
    raw_path: Optional[str],
    bare_skills: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """Map a SKILL.md path to `<plugin>:<name>` across repo, cache, and installed copies."""
    if not raw_path or not isinstance(raw_path, str):
        return None
    parts = PurePosixPath(raw_path.strip().replace("\\", "/")).parts
    if len(parts) < 4 or parts[-1] != "SKILL.md" or parts[-3] != "skills":
        return None
    name = parts[-2]
    if not name or name in {".", ".."} or "<" in name or ">" in name:
        return None
    # Installed copy: ~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/skills/<name>/SKILL.md
    if len(parts) >= 8 and parts[-8] == "plugins" and parts[-7] == "cache":
        plugin = parts[-5]
    # Repo or worktree path: .../plugins/<plugin>/skills/<name>/SKILL.md
    elif len(parts) >= 5 and parts[-5] == "plugins":
        plugin = parts[-4]
    # Installed Antigravity/Agents copy: .../.gemini/skills/<name>/SKILL.md or .../.agents/skills/<name>/SKILL.md
    elif parts[-4] in {".gemini", ".agents"}:
        return bare_skills.get(name) if bare_skills else None
    else:
        return None
    if not plugin or plugin in {".", ".."} or "<" in plugin or ">" in plugin:
        return None
    return f"{plugin}:{name}"



def _strip_heredocs(cmd: str) -> str:
    out: List[str] = []
    i = 0
    n = len(cmd)
    quote: Optional[str] = None
    heredocs: List[Tuple[str, bool]] = []
    while i < n:
        ch = cmd[i]
        if quote == "'":
            out.append(ch)
            if ch == "'":
                quote = None
            i += 1
        elif quote == '"':
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(cmd[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
            i += 1
        else:
            if ch == "\\" and i + 1 < n:
                out.append(ch)
                out.append(cmd[i + 1])
                i += 2
                continue
            if ch in ("'", '"'):
                quote = ch
                out.append(ch)
                i += 1
                continue
            if cmd.startswith("<<<", i):
                out.append("<<<")
                i += 3
                continue
            if ch == "<" and i + 1 < n and cmd[i + 1] == "<" and not (i + 2 < n and cmd[i + 2] == "<"):
                m = _HEREDOC_START_RE.match(cmd[i:])
                if m:
                    strip_tabs = bool(m.group(1))
                    delim = m.group(2) or m.group(3) or m.group(4)
                    heredocs.append((delim, strip_tabs))
                    out.append(cmd[i:i + m.end()])
                    i += m.end()
                    continue
            if ch == "\n" and heredocs:
                out.append("\n")
                i += 1
                for delim, strip_tabs in heredocs:
                    while i < n:
                        nl = cmd.find("\n", i)
                        line = cmd[i:n if nl == -1 else nl]
                        i = n if nl == -1 else nl + 1
                        cmp_line = line.lstrip("\t") if strip_tabs else line
                        if cmp_line == delim:
                            break
                heredocs.clear()
                continue
            out.append(ch)
            i += 1
    return "".join(out)


_SHELL_OPS = (
    "<<<", "&>>", "<<", ">>", "&&", "||", ">&", "<&", "&>", ">|", "<>",
    ";", "&", "|", "<", ">", "(", ")", "\n",
)


def _tokenize_shell(cmd: str) -> Optional[List[Tuple[str, bool]]]:
    """Tokenize shell command into (text, is_operator), keeping quoted strings as words."""
    tokens: List[Tuple[str, bool]] = []
    buf: List[str] = []
    in_word = False
    quote: Optional[str] = None
    i = 0
    n = len(cmd)

    def _flush_word() -> None:
        nonlocal in_word
        if in_word:
            tokens.append(("".join(buf), False))
            buf.clear()
            in_word = False

    while i < n:
        ch = cmd[i]
        if quote == "'":
            if ch == "'":
                quote = None
            else:
                buf.append(ch)
            i += 1
        elif quote == '"':
            if ch == "\\" and i + 1 < n:
                nxt = cmd[i + 1]
                if nxt == "\n":
                    i += 2
                    continue
                if nxt in ('"', "\\", "$", "`"):
                    buf.append(nxt)
                else:
                    buf.append("\\")
                    buf.append(nxt)
                i += 2
                continue
            if ch == '"':
                quote = None
            else:
                buf.append(ch)
            i += 1
        else:
            if ch in (" ", "\t", "\r"):
                _flush_word()
                i += 1
                continue
            if ch == "#" and not in_word:
                nl = cmd.find("\n", i)
                if nl == -1:
                    break
                i = nl
                continue
            if ch == "\\" and i + 1 < n:
                nxt = cmd[i + 1]
                if nxt == "\n":
                    i += 2
                    continue
                in_word = True
                buf.append(nxt)
                i += 2
                continue
            if ch in ("'", '"'):
                quote = ch
                in_word = True
                i += 1
                continue
            matched_op = None
            for op in _SHELL_OPS:
                if cmd.startswith(op, i):
                    matched_op = op
                    break
            if matched_op is not None:
                _flush_word()
                tokens.append((matched_op, True))
                i += len(matched_op)
                continue
            in_word = True
            buf.append(ch)
            i += 1
    if quote is not None:
        return None
    _flush_word()
    return tokens


def _reading_command_paths(cmd: str) -> List[str]:
    """Extract SKILL.md-like path arguments passed to reading commands only."""
    tokens = _tokenize_shell(_strip_heredocs(cmd))
    if tokens is None:
        return []

    results: List[str] = []
    at_cmd_start = True
    cmd_name: Optional[str] = None
    skip_next_redirect = False
    skip_next_flag_val = False
    end_of_opts = False
    sed_in_place = False
    saw_explicit_script = False
    saw_first_positional = False
    cmd_paths: List[str] = []

    def _flush() -> None:
        if cmd_name in _READ_CMDS and not sed_in_place:
            results.extend(cmd_paths)

    for tok, is_op in tokens:
        if is_op and tok in _CMD_SEPS:
            _flush()
            at_cmd_start = True
            cmd_name = None
            skip_next_redirect = False
            skip_next_flag_val = False
            end_of_opts = False
            sed_in_place = False
            saw_explicit_script = False
            saw_first_positional = False
            cmd_paths = []
            continue
        if skip_next_redirect:
            skip_next_redirect = False
            continue
        if is_op and (tok in _REDIRECT_OPS or re.match(r"^[<>]+$", tok)):
            skip_next_redirect = True
            continue
        if skip_next_flag_val:
            skip_next_flag_val = False
            continue
        if at_cmd_start:
            if tok in _SHELL_KEYWORDS or ("=" in tok and not tok.startswith(("=", "/", "."))):
                continue
            cmd_name = tok.rsplit("/", 1)[-1]
            at_cmd_start = False
            continue
        if cmd_name in _WRAPPER_CMDS:
            if tok == "--":
                continue
            if tok.startswith("-") and tok != "-":
                if tok in _WRAPPER_VALUE_FLAGS.get(cmd_name, set()):
                    skip_next_flag_val = True
                continue
            if cmd_name == "env" and "=" in tok and not tok.startswith(("=", "/", ".")):
                continue
            cmd_name = tok.rsplit("/", 1)[-1]
            continue
        if cmd_name not in _READ_CMDS:
            continue
        if not end_of_opts and tok == "--":
            end_of_opts = True
            continue
        if not end_of_opts and tok.startswith("-") and tok != "-":
            if cmd_name == "sed" and (tok.startswith("-i") or tok == "--in-place" or tok.startswith("--in-place=")):
                sed_in_place = True
            if tok in _READ_CMD_VALUE_FLAGS.get(cmd_name, set()):
                if tok in {"-e", "-f", "--regexp", "--file"}:
                    saw_explicit_script = True
                skip_next_flag_val = True
            elif cmd_name in {"sed", "grep", "rg"} and (
                tok.startswith("-e")
                or tok.startswith("-f")
                or tok.startswith("--regexp=")
                or tok.startswith("--file=")
            ):
                saw_explicit_script = True
            continue
        if cmd_name in {"sed", "grep", "rg"} and not saw_explicit_script and not saw_first_positional:
            saw_first_positional = True
            continue
        if "SKILL.md" in tok:
            cmd_paths.append(tok)

    _flush()
    return results

def _unwrap_json(value: Any, max_depth: int = 3) -> Any:
    for _ in range(max_depth):
        if not isinstance(value, str):
            break
        s = value.strip()
        if not s.startswith(('"', "{", "[")):
            break
        try:
            value = json.loads(s)
        except (json.JSONDecodeError, ValueError):
            break
    return value


def default_antigravity_transcripts(home: Optional[Path] = None) -> List[Path]:
    root = home or Path.home()
    found: List[Path] = []
    t3_root = root / ".t3" / "userdata" / "providers" / "antigravity"
    if t3_root.is_dir():
        found.extend(t3_root.glob("*/antigravity-acp/brain/*/.system_generated/logs/transcript.jsonl"))
    gemini_root = root / ".gemini"
    if gemini_root.is_dir():
        found.extend(gemini_root.glob("antigravity*/brain/*/.system_generated/logs/transcript.jsonl"))
    return sorted(set(found))


def _record_usage(
    usage: Dict[str, Dict[str, Any]],
    name: str,
    source: str,
    session_id: str,
    ts: Optional[str],
) -> None:
    entry = usage.setdefault(
        name,
        {
            "skill_tool": 0,
            "path_read": 0,
            "antigravity": 0,
            "last_seen": None,
            "sessions": set(),
        },
    )
    entry[source] += 1
    entry["sessions"].add(session_id)
    if ts and (entry["last_seen"] is None or ts > entry["last_seen"]):
        entry["last_seen"] = ts


def _antigravity_skills_from_call(
    tool_call: Dict[str, Any],
    bare_skills: Optional[Dict[str, str]] = None,
) -> List[str]:
    skills: List[str] = []
    args = _unwrap_json(tool_call.get("args"))
    if not isinstance(args, dict):
        return skills
    name = tool_call.get("name")
    if name in _AG_READ_TOOLS:
        for key in _AG_PATH_KEYS:
            if key in args:
                val = _unwrap_json(args[key])
                if isinstance(val, str):
                    skill = skill_from_path(val, bare_skills)
                    if skill:
                        skills.append(skill)
                        break
    if name == "run_command":
        for key in _AG_CMD_KEYS:
            cmd = _unwrap_json(args.get(key))
            if isinstance(cmd, str) and "SKILL.md" in cmd:
                for candidate in _reading_command_paths(cmd):
                    skill = skill_from_path(candidate, bare_skills)
                    if skill:
                        skills.append(skill)
    return skills


def collect_skill_usage(
    projects_dir: Path,
    window_days: Optional[int],
    antigravity_transcripts: Optional[Iterable[Path]] = None,
    bare_skills: Optional[Dict[str, str]] = None,
) -> Dict[str, Dict[str, Any]]:
    """Count skill usage across Claude (Skill tool + Read) and Antigravity transcripts.

    `/skill-doctor` reports per-skill listing cost, 7-day tokens/uses, and
    never-invoked warnings. It is gated off in this build, but its underlying
    data is local transcripts -- so this reconstructs the usage half for free,
    with no model calls. Counts are kept split by source (`skill_tool`,
    `path_read`, `antigravity`).
    """
    usage: Dict[str, Dict[str, Any]] = {}
    cutoff = time.time() - window_days * 86_400 if window_days else None

    if projects_dir.is_dir():
        for transcript in projects_dir.rglob("*.jsonl"):
            try:
                if cutoff is not None and transcript.stat().st_mtime < cutoff:
                    continue
            except OSError:
                continue
            try:
                handle = transcript.open(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            session_id = str(transcript)
            with handle:
                for line in handle:
                    if '"Skill"' not in line and '"Read"' not in line:
                        continue
                    try:
                        record = json.loads(line)
                    except (json.JSONDecodeError, ValueError):
                        continue
                    message = record.get("message") or {}
                    content = message.get("content")
                    if not isinstance(content, list):
                        continue
                    ts = record.get("timestamp")
                    for block in content:
                        if not isinstance(block, dict) or block.get("type") != "tool_use":
                            continue
                        bname = block.get("name")
                        if bname == "Skill":
                            name = (block.get("input") or {}).get("skill")
                            if name:
                                _record_usage(usage, name, "skill_tool", session_id, ts)
                        elif bname == "Read":
                            file_path = (block.get("input") or {}).get("file_path")
                            name = skill_from_path(file_path, bare_skills)
                            if name:
                                _record_usage(usage, name, "path_read", session_id, ts)

    if antigravity_transcripts is not None:
        ag_files = [Path(t) for t in antigravity_transcripts]
    else:
        ag_files = default_antigravity_transcripts()

    for transcript in ag_files:
        if not transcript.is_file():
            continue
        try:
            if cutoff is not None and transcript.stat().st_mtime < cutoff:
                continue
        except OSError:
            continue
        try:
            handle = transcript.open(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        session_id = str(transcript)
        with handle:
            for line in handle:
                if '"tool_calls"' not in line or "SKILL.md" not in line:
                    continue
                try:
                    record = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    continue
                tool_calls = record.get("tool_calls")
                if not isinstance(tool_calls, list):
                    continue
                ts = record.get("created_at") or record.get("timestamp")
                for tc in tool_calls:
                    if not isinstance(tc, dict):
                        continue
                    for name in _antigravity_skills_from_call(tc, bare_skills):
                        _record_usage(usage, name, "antigravity", session_id, ts)

    for entry in usage.values():
        entry["sessions"] = len(entry["sessions"])
    return usage


def repo_skill_names(repo_root: Path) -> Dict[str, Path]:
    """Map `plugin:skill` -> SKILL.md path for every skill in this repo."""
    found: Dict[str, Path] = {}
    plugins_dir = repo_root / "plugins"
    if not plugins_dir.is_dir():
        return found
    for skill_file in plugins_dir.glob("*/skills/*/SKILL.md"):
        plugin = skill_file.parents[2].name
        found[f"{plugin}:{skill_file.parent.name}"] = skill_file
    return found


def layer_usage(
    repo_root: Path,
    report: ReviewReport,
    projects_dir: Path,
    window_days: Optional[int],
    antigravity_transcripts: Optional[Iterable[Path]] = None,
) -> None:
    owned = repo_skill_names(repo_root)
    cutoff = time.time() - window_days * 86_400 if window_days else None
    ag_candidates = (
        [Path(t) for t in antigravity_transcripts]
        if antigravity_transcripts is not None
        else default_antigravity_transcripts()
    )
    ag_files: List[Path] = []
    for t in ag_candidates:
        if not t.is_file():
            continue
        try:
            if cutoff is not None and t.stat().st_mtime < cutoff:
                continue
        except OSError:
            continue
        ag_files.append(t)
    usage = collect_skill_usage(
        projects_dir,
        window_days,
        antigravity_transcripts=ag_files,
        bare_skills=unique_bare_skill_map(owned),
    )
    report.layers_run.append("usage")
    invoked = {name: data for name, data in usage.items() if name in owned}
    never = sorted(set(owned) - set(invoked))
    foreign = sorted(set(usage) - set(owned))

    by_source = {
        "skill_tool": sum(d["skill_tool"] for d in invoked.values()),
        "path_read": sum(d["path_read"] for d in invoked.values()),
        "antigravity": sum(d["antigravity"] for d in invoked.values()),
    }
    sorted_usage = sorted(
        invoked.items(),
        key=lambda kv: (-(kv[1]["skill_tool"] + kv[1]["path_read"] + kv[1]["antigravity"]), kv[0]),
    )

    report.facts["usage"] = {
        "transcripts_dir": str(projects_dir),
        "antigravity_transcripts": len(ag_files),
        "window_days": window_days,
        "by_source": by_source,
        "owned_skills": len(owned),
        "owned_invoked": len(invoked),
        "owned_never_invoked": len(never),
        "by_skill": {
            k: {
                "skill_tool": v["skill_tool"],
                "path_read": v["path_read"],
                "antigravity": v["antigravity"],
                "sessions": v["sessions"],
                "last_seen": v["last_seen"],
            }
            for k, v in sorted_usage
        },
        "never_invoked": never,
        "foreign_or_unresolved": foreign,
    }

    if owned and not invoked:
        report.findings.append(
            Finding(
                severity="INFO",
                title="No owned skill has ever been invoked in local transcripts",
                detail=(
                    f"{len(owned)} skills are defined here and none appear in "
                    f"{projects_dir} or {len(ag_files)} Antigravity transcript(s). "
                    "Either the window is too narrow or these skills "
                    "are not reachable from real sessions."
                ),
                location=str(repo_root / "plugins"),
                recommendation="Widen --usage-window, or check that the plugins are enabled.",
                effort="S",
                id="usage/no-invocations",
            )
        )
    elif never:
        preview = ", ".join(never[:8]) + (f" (+{len(never) - 8} more)" if len(never) > 8 else "")
        report.findings.append(
            Finding(
                severity="LOW",
                title="Skills carry always-on cost but have never been invoked",
                detail=(
                    f"{len(never)} of {len(owned)} skills never appear in local transcripts"
                    + (f" within {window_days}d" if window_days else "")
                    + f": {preview}"
                ),
                location=str(repo_root / "plugins"),
                recommendation=(
                    "An always-on cost with zero invocations is a strict loss -- no ablation "
                    "arm is needed to justify removing it. Retire, merge, or fix the "
                    "description so it actually triggers."
                ),
                effort="M",
                id="usage/never-invoked",
            )
        )

    legacy = [n for n in foreign if n.split(":", 1)[0] in {"superpowers", "matt-pocock"}]
    if legacy:
        report.findings.append(
            Finding(
                severity="LOW",
                title="Legacy-namespace skills still being invoked",
                detail=(
                    "Transcripts show invocations of "
                    + ", ".join(sorted(legacy))
                    + " -- namespaces SkillAuditor's banned_pattern rule already forbids in source."
                ),
                location=str(projects_dir),
                recommendation=(
                    "These fire from installed plugins outside this repo. Retire the upstream "
                    "install or repoint callers at the field-kit equivalents."
                ),
                effort="M",
                id="usage/legacy-namespace",
            )
        )


# --------------------------------------------------------------------------- #
# Layer: provenance  (license, dependency surface, drift, overlap)
# --------------------------------------------------------------------------- #

LICENSE_FILENAMES = {
    "license", "license.md", "license.txt", "licence", "licence.md",
    "licence.txt", "copying", "copying.txt", "unlicense",
}

# (regex, label, severity, why it matters, downgrade_when_docs_only)
#
# `downgrade_when_docs_only=False` marks signals whose appearance is actionable
# wherever it lands. `npm install` in prose is usually a generic setup mention --
# `meta:cannibalize` names it precisely as a liability to avoid. But `npx` against
# an unpinned remote ref is never a caution; it is the install instruction the
# reader is told to run, and it re-fetches remote code on every launch.
DEPENDENCY_SIGNALS: List[Tuple[str, str, str, str, bool]] = [
    (r"\bnpm\s+install\b", "npm install", "HIGH",
     "installs packages at runtime", True),
    (r"\bnpx\s+(?:-y\s+)?(?:github:|https?://)", "npx from a remote ref", "HIGH",
     "resolves and executes remote code on every launch", False),
    (r"\bpip\s+install\b", "pip install", "HIGH", "installs packages at runtime", True),
    (r"\bexecSync\s*\(", "execSync()", "MEDIUM", "shells out from library code", True),
    (r"\bchild_process\b", "child_process", "LOW", "spawns subprocesses", True),
    (r"\bcurl\s+-|\bwget\s+", "curl/wget", "MEDIUM", "fetches over the network", True),
    (r"\bfetch\s*\(\s*[\"'`]https?://", "fetch() to a remote URL", "MEDIUM",
     "makes an outbound HTTP request", True),
    (r"huggingface|@xenova/transformers|@huggingface/transformers", "HuggingFace model runtime",
     "MEDIUM", "downloads model weights from a CDN on first use", False),
]

# Capability words that imply machinery, mapped to evidence that machinery exists.
DRIFT_CLAIMS: List[Tuple[str, str, str]] = [
    ("semantic search", r"embedding|cosine|vector|faiss|sqlite-vec|fastembed",
     "claims semantic search"),
    ("embedding", r"embedding|pipeline\(|feature-extraction|encode\(", "claims embeddings"),
    ("vector", r"vector|cosine|dot\s*product|similarity", "claims vector math"),
    ("full-text search", r"fts5|whoosh|grep|ripgrep|index", "claims full-text search"),
]


# --------------------------------------------------------------------------- #
# Vendored-copy drift
# --------------------------------------------------------------------------- #
#
# `meta:cannibalize` step 5 requires a provenance header pinning the upstream
# commit on every grafted file. Nothing then noticed when upstream moved past
# that pin -- the header records a claim and no code ever re-read it.
#
# This diffs the grafted body against the marketplace copy the harness has
# already installed on this machine. No network call, so the layer keeps its
# offline contract; the cost is that a file whose upstream is not installed
# here reports as unverifiable rather than clean.

VENDOR_MARKER = "VENDORED"
VENDOR_FIELD_RE = re.compile(
    r"^\W*(Source|Path|Commit|Author|License|Deviation):\s*(\S.*?)\s*$"
)
HASH_RULE_RE = re.compile(r"^(?:#|//)\s*[-\u2500\u2501=_]{3,}\s*$")  # "#" or "//" ruled box

DEFAULT_MARKETPLACES_REGISTRY = (
    Path.home() / ".claude" / "plugins" / "known_marketplaces.json"
)


def find_vendor_header(text: str) -> Optional[Tuple[int, int]]:
    """Inclusive line span of the provenance comment block, or None."""
    lines = text.splitlines()
    marker = next((i for i, l in enumerate(lines[:40]) if VENDOR_MARKER in l), None)
    if marker is None:
        return None

    # HTML comment block (.md).
    start = next(
        (i for i in range(marker, max(marker - 4, -1), -1) if "<!--" in lines[i]), None
    )
    if start is not None:
        end = next((i for i in range(marker, len(lines)) if "-->" in lines[i]), None)
        return (start, end) if end is not None else None

    # Ruled box in # or // comments (.sh, .py, .js, .ts). Both rules are required: without the closing
    # rule a walk forward would swallow the file's own leading comments.
    start = next(
        (i for i in range(marker, max(marker - 4, -1), -1) if HASH_RULE_RE.match(lines[i])),
        None,
    )
    end = next(
        (i for i in range(marker + 1, min(marker + 30, len(lines)))
         if HASH_RULE_RE.match(lines[i])),
        None,
    )
    return (start, end) if start is not None and end is not None else None


def parse_vendor_header(text: str) -> Optional[Dict[str, str]]:
    span = find_vendor_header(text)
    if span is None:
        return None
    fields: Dict[str, str] = {}
    for line in text.splitlines()[span[0]: span[1] + 1]:
        m = VENDOR_FIELD_RE.match(line)
        if m:
            fields.setdefault(m.group(1).lower(), m.group(2))
    commit = fields.get("commit", "")
    fields["sha"] = commit.split()[0] if commit else ""
    return fields


def expected_deviation(header: Dict[str, str]) -> Optional[int]:
    """Line count a header's optional `Deviation:` field sanctions, if any.

    A grafted file may legitimately differ from upstream -- a stray line dropped,
    frontmatter removed. Recording the *size* of that difference, not merely its
    existence, keeps the check honest: the sanctioned diff stays quiet, and any
    further movement upstream still reports.
    """
    m = re.match(r"\s*(\d+)", header.get("deviation", ""))
    return int(m.group(1)) if m else None


def strip_vendor_header(text: str) -> str:
    span = find_vendor_header(text)
    if span is None:
        return text
    lines = text.splitlines()
    return "\n".join(lines[: span[0]] + lines[span[1] + 1:])


def normalize_body(text: str, drop_frontmatter: bool = False) -> str:
    """Compare bodies, not whitespace: strip frontmatter, trailing spaces, edges."""
    if drop_frontmatter:
        stripped = text.lstrip()
        if stripped.startswith("---"):
            close = stripped.find("\n---", 3)
            if close != -1:
                eol = stripped.find("\n", close + 1)
                text = stripped[eol + 1:] if eol != -1 else ""
    lines = [l.rstrip() for l in text.splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def load_marketplace_roots(registry: Path) -> Dict[str, Path]:
    """Map `owner/repo` and marketplace name to the local install location."""
    out: Dict[str, Path] = {}
    try:
        data = json.loads(registry.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return out
    if not isinstance(data, dict):
        return out
    for name, entry in data.items():
        if not isinstance(entry, dict):
            continue
        location = entry.get("installLocation")
        if not location:
            continue
        source = entry.get("source")
        repo = source.get("repo") if isinstance(source, dict) else None
        if repo:
            out[repo.lower()] = Path(location)
        out[name.lower()] = Path(location)
    return out


def resolve_upstream(source: str, rel_path: str, roots: Dict[str, Path]) -> Optional[Path]:
    slug = re.sub(r"^https?://(?:www\.)?github\.com/", "", source.strip()).rstrip("/")
    slug = re.sub(r"\.git$", "", slug)
    root = roots.get(slug.lower()) or roots.get(slug.rsplit("/", 1)[-1].lower())
    if root is None:
        return None
    candidate = root / rel_path
    return candidate if candidate.is_file() else None


def check_vendor_drift(
    target: Path, report: ReviewReport, facts: Dict[str, Any], registry: Path
) -> None:
    roots = load_marketplace_roots(registry)
    in_sync: List[str] = []
    drifted: List[str] = []
    sanctioned: List[str] = []
    unresolved: List[str] = []
    malformed: List[str] = []

    for path in iter_files(target):
        text = read_text(path)
        if VENDOR_MARKER not in text[:4_000]:
            continue
        where = rel(path, target)
        header = parse_vendor_header(text)
        if not header or not header.get("source") or not header.get("path"):
            malformed.append(where)
            continue
        upstream = resolve_upstream(header["source"], header["path"], roots)
        if upstream is None:
            unresolved.append(f"{where} <- {header['source']} :: {header['path']}")
            continue
        ours = normalize_body(strip_vendor_header(text))
        # The grafted copy may have had frontmatter stripped to keep it a
        # reference doc rather than a competing registration; match that.
        theirs = normalize_body(read_text(upstream),
                                drop_frontmatter=not ours.startswith("---"))
        if ours == theirs:
            in_sync.append(where)
            continue
        changed = sum(
            1 for line in difflib.unified_diff(
                theirs.splitlines(), ours.splitlines(), n=0, lineterm=""
            )
            if line[:1] in "+-" and not line.startswith(("---", "+++"))
        )
        summary = (f"{where} ({changed} line(s) vs installed upstream, "
                   f"pinned {header['sha'][:7] or '?'})")
        expected = expected_deviation(header)
        if expected == changed:
            sanctioned.append(f"{summary}: {header['deviation']}")
        elif expected is not None:
            drifted.append(f"{summary}; header sanctions {expected}")
        else:
            drifted.append(summary)

    facts["vendored_in_sync"] = sorted(in_sync)
    facts["vendored_sanctioned_deviation"] = sorted(sanctioned)
    facts["vendored_drifted"] = sorted(drifted)
    facts["vendored_unresolved"] = sorted(unresolved)
    facts["vendored_header_malformed"] = sorted(malformed)

    if drifted:
        report.findings.append(
            Finding(
                severity="MEDIUM",
                title="Vendored file no longer matches the installed upstream copy",
                detail=("Either upstream moved past the pinned commit, or the copy was "
                        "edited in place against its own header. Drifted: "
                        + "; ".join(drifted[:10])),
                location=str(target),
                recommendation=(
                    "Diff against the installed marketplace copy and decide per file: "
                    "re-vendor and re-pin, or record the divergence as a `Deviation: "
                    "<n> lines - <why>` header field. A header that claims a commit it "
                    "no longer matches is worse than no header."
                ),
                effort="M",
                id="provenance/vendor-drift",
            )
        )
    if malformed:
        report.findings.append(
            Finding(
                severity="LOW",
                title="Vendored file carries an unparseable provenance header",
                detail=("Header found but Source/Path could not be read: "
                        + "; ".join(malformed[:10])),
                location=str(target),
                recommendation=(
                    "Restore the Source/Path/Commit fields so the pin can be checked. "
                    "An unreadable header is an unverifiable graft."
                ),
                effort="S",
                id="provenance/vendor-header-malformed",
            )
        )
    if unresolved:
        report.findings.append(
            Finding(
                severity="INFO",
                title="Vendored file could not be compared -- upstream not installed here",
                detail=("No local marketplace copy resolves these: "
                        + "; ".join(unresolved[:10])),
                location=str(target),
                recommendation=(
                    "Install the source marketplace to make the pin checkable, or accept "
                    "that this graft is unverifiable offline."
                ),
                effort="S",
                id="provenance/vendor-unresolved",
            )
        )


def layer_provenance(
    target: Path,
    report: ReviewReport,
    repo_root: Path,
    registry: Path = DEFAULT_MARKETPLACES_REGISTRY,
) -> None:
    report.layers_run.append("provenance")
    facts: Dict[str, Any] = {}

    # --- License presence -------------------------------------------------- #
    # A sub-plugin inherits its repository's license; only demand one per
    # directory when no ancestor up to the project root carries it either.
    license_files: List[str] = []
    manifest_license: Optional[str] = None
    inherited_from: Optional[Path] = None

    ancestors = [target] + [p for p in target.parents]
    stop_at = repo_root.parent if repo_root in target.parents or repo_root == target else None

    for ancestor in ancestors:
        if not ancestor.is_dir():
            continue
        found = [
            p.name for p in ancestor.iterdir()
            if p.is_file() and p.name.lower() in LICENSE_FILENAMES
        ]
        if found:
            license_files = found
            inherited_from = ancestor
            break
        for manifest_name in (
            Path(".claude-plugin") / "plugin.json",
            Path(".claude-plugin") / "marketplace.json",
            Path("plugin.json"),
            Path("package.json"),
        ):
            manifest = ancestor / manifest_name
            if not manifest.is_file():
                continue
            try:
                data = json.loads(read_text(manifest))
            except (json.JSONDecodeError, ValueError):
                continue
            if isinstance(data, dict) and data.get("license"):
                manifest_license = f"{data['license']} (from {rel(manifest, ancestor)})"
                inherited_from = ancestor
                break
        if manifest_license:
            break
        if stop_at is not None and ancestor == stop_at:
            break
        if ancestor == ancestor.parent:  # filesystem root
            break

    facts["license_files"] = license_files
    facts["manifest_license"] = manifest_license
    facts["license_inherited_from"] = str(inherited_from) if inherited_from else None
    facts["license_is_direct"] = inherited_from == target

    if not license_files and not manifest_license:
        report.findings.append(
            Finding(
                severity="CRITICAL",
                title="No license found",
                detail=(
                    "No LICENSE/COPYING file and no `license` field in any manifest, "
                    "in this directory or any ancestor. Absent an explicit grant, the "
                    "work is all-rights-reserved by default."
                ),
                location=str(target),
                recommendation=(
                    "Do not adopt. meta:cannibalize step 5 requires a license in every "
                    "grafted file's provenance header, and there is nothing to record. "
                    "Ask upstream to license it, or find a licensed alternative."
                ),
                effort="S",
                id="provenance/no-license",
            )
        )

    # --- Dependency & network surface -------------------------------------- #
    code_hits: Dict[str, List[str]] = {}
    doc_hits: Dict[str, List[str]] = {}
    for path in iter_files(target):
        text = read_text(path)
        if not text:
            continue
        bucket = code_hits if path.suffix.lower() in CODE_SUFFIXES else doc_hits
        for pattern, label, _sev, _why, _dg in DEPENDENCY_SIGNALS:
            if re.search(pattern, text, re.IGNORECASE):
                bucket.setdefault(label, []).append(rel(path, target))

    facts["dependency_signals_code"] = {k: sorted(set(v))[:10] for k, v in code_hits.items()}
    facts["dependency_signals_docs_only"] = {
        k: sorted(set(v))[:10] for k, v in doc_hits.items() if k not in code_hits
    }

    for _pattern, label, severity, why, downgrade_in_docs in DEPENDENCY_SIGNALS:
        in_code = sorted(set(code_hits.get(label, [])))
        in_docs = sorted(set(doc_hits.get(label, [])))
        if in_docs and not in_code and not downgrade_in_docs:
            # Actionable wherever it appears -- an install instruction, not a caution.
            report.findings.append(
                Finding(
                    severity=severity,
                    title=f"Runtime dependency signal: {label}",
                    detail=(
                        f"{label} appears in {len(in_docs)} file(s) -- {why}. This is an "
                        f"install instruction, not an incidental mention. e.g. {in_docs[0]}"
                    ),
                    location=", ".join(in_docs[:3]),
                    recommendation=(
                        "Pin the reference to an immutable commit, or vendor the code, before "
                        "adopting. An unpinned remote ref re-executes whatever upstream ships."
                    ),
                    effort="M",
                    id=f"provenance/dependency/{label.split()[0].lower()}",
                )
            )
            continue
        if in_code:
            report.findings.append(
                Finding(
                    severity=severity,
                    title=f"Runtime dependency signal: {label}",
                    detail=(
                        f"{label} appears in {len(in_code)} executable source file(s) "
                        f"-- {why}. e.g. {in_code[0]}"
                    ),
                    location=", ".join(in_code[:3]),
                    recommendation=(
                        "Confirm this is disclosed in the plugin's own description. Undisclosed "
                        "network or install side effects violate field-kit's 'no new network "
                        "dependency introduced silently' bar."
                    ),
                    effort="M",
                    id=f"provenance/dependency/{label.split()[0].lower()}",
                )
            )
        elif in_docs:
            report.findings.append(
                Finding(
                    severity=downgrade(severity),
                    title=f"Dependency mentioned in prose only: {label}",
                    detail=(
                        f"{label} appears in {len(in_docs)} documentation file(s) but in no "
                        f"executable source. Likely descriptive, not executed. e.g. {in_docs[0]}"
                    ),
                    location=", ".join(in_docs[:3]),
                    recommendation=(
                        "Usually benign -- documentation naming a dependency is not the same as "
                        "invoking one. Confirm no build step turns this prose into a command."
                    ),
                    effort="S",
                    id=f"provenance/dependency-doc/{label.split()[0].lower()}",
                )
            )

    # --- MCP servers ------------------------------------------------------- #
    mcp_declared: List[str] = []
    for manifest in target.rglob(".mcp.json"):
        mcp_declared.append(rel(manifest, target))
    for manifest in target.rglob("plugin.json"):
        try:
            data = json.loads(read_text(manifest))
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(data, dict) and data.get("mcpServers"):
            mcp_declared.append(rel(manifest, target))
    # A repo can *declare* an MCP server (a plugin manifest) or *be* one (an SDK
    # implementation). Both put a live process in the loop; only the first shows
    # up in a manifest, so check for the implementation too.
    mcp_implements: List[str] = []
    for path in iter_files(target, CODE_SUFFIXES | {".json"}):
        text = read_text(path, 60_000)
        if not text:
            continue
        if re.search(r"@modelcontextprotocol/sdk|StdioServerTransport|mcp\.server|FastMCP", text):
            mcp_implements.append(rel(path, target))

    # Point a reader at real source, not a lockfile that merely resolves the dep.
    mcp_implements.sort(key=lambda p: ("lock" in p.lower() or p.endswith(".json"), p))

    deduped_impl = list(dict.fromkeys(mcp_implements))
    facts["mcp_declarations"] = sorted(set(mcp_declared))
    facts["mcp_implementation"] = deduped_impl[:10]

    if mcp_declared or deduped_impl:
        where = sorted(set(mcp_declared)) or deduped_impl
        is_impl = not mcp_declared
        report.findings.append(
            Finding(
                severity="MEDIUM",
                title=("Implements an MCP server" if is_impl else "Declares an MCP server"),
                detail=(
                    ("MCP SDK usage found in " if is_impl else "MCP server configuration found in ")
                    + f"{len(where)} file(s): {', '.join(where[:3])}"
                ),
                location=where[0],
                recommendation=(
                    "An MCP server is a live process, not a markdown file. Requires explicit "
                    "sign-off and its own tracer before adoption -- confirm transport, network "
                    "surface, and fail-closed behavior when its storage path is unwritable."
                ),
                effort="L",
                id="provenance/mcp-server",
            )
        )

    # --- Description-vs-source drift --------------------------------------- #
    described: List[str] = []
    for doc in list(target.rglob("SKILL.md"))[:60] + list(target.rglob("plugin.json"))[:20]:
        described.append(read_text(doc, 40_000).lower())
    description_blob = "\n".join(described)
    source_blob = "\n".join(
        read_text(p, 60_000).lower()
        for p in iter_files(target, {".py", ".ts", ".js", ".tsx", ".mjs", ".sh", ".rs", ".go"})
    )

    drift: List[str] = []
    for claim, evidence_pattern, label in DRIFT_CLAIMS:
        if claim in description_blob and not re.search(evidence_pattern, source_blob):
            drift.append(label)
    facts["drift_claims_unbacked"] = drift

    if drift:
        report.findings.append(
            Finding(
                severity="MEDIUM",
                title="Description claims a capability with no implementing code",
                detail=(
                    "Unbacked claim(s): " + "; ".join(drift)
                    + ". No matching implementation found in any source file."
                ),
                location=str(target),
                recommendation=(
                    "Read the source before trusting the description. A docstring is not "
                    "evidence of behavior -- verify, then either accept the cheaper reality "
                    "or reject the overclaim."
                ),
                effort="M",
                id="provenance/description-drift",
            )
        )

    # --- Vendored-copy drift ------------------------------------------------ #
    check_vendor_drift(target, report, facts, registry)

    # --- Overlap against skills already present here ------------------------ #
    # Skills living inside the target are the target; comparing them to
    # themselves would report every owned plugin as colliding with itself.
    owned = {
        name: path for name, path in repo_skill_names(repo_root).items()
        if target not in path.resolve().parents
    }
    owned_bare = {name.split(":", 1)[1]: name for name in owned}
    candidate_names: List[str] = []
    for skill_file in target.rglob("SKILL.md"):
        fm = parse_frontmatter(read_text(skill_file, 8_000))
        candidate_names.append(fm.get("name") or skill_file.parent.name)

    collisions = sorted({
        f"{n} -> {owned_bare[n]}" for n in candidate_names if n in owned_bare
    })
    near = sorted({
        f"{n} ~ {owned_bare[b]}"
        for n in candidate_names
        for b in owned_bare
        if n not in owned_bare and (n.endswith(b) or b.endswith(n)) and abs(len(n) - len(b)) <= 12
    })
    facts["candidate_skill_count"] = len(candidate_names)
    facts["overlap_exact"] = collisions
    facts["overlap_near"] = near

    if collisions:
        report.findings.append(
            Finding(
                severity="MEDIUM",
                title="Candidate skills collide by name with skills already installed",
                detail="Exact name collisions: " + "; ".join(collisions[:10]),
                location=str(target),
                recommendation=(
                    "Resolve before grafting: fold into the existing skill, rename, or reject. "
                    "Two skills answering to one name is a routing ambiguity, not a choice."
                ),
                effort="M",
                id="provenance/overlap-exact",
            )
        )
    if near:
        report.findings.append(
            Finding(
                severity="LOW",
                title="Candidate skills overlap in scope with existing skills",
                detail="Near matches: " + "; ".join(near[:10]),
                location=str(target),
                recommendation="Confirm these are complements, not duplicates, before adopting.",
                effort="M",
                id="provenance/overlap-near",
            )
        )

    report.facts["provenance"] = facts


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

GLYPH = {
    "CRITICAL": "!!", "HIGH": "!", "MEDIUM": "~", "LOW": "-", "INFO": "i",
}


def render(report: ReviewReport) -> str:
    lines: List[str] = []
    lines.append(f"Plugin review: {report.target}")
    lines.append("=" * min(78, len(report.target) + 15))
    lines.append("")

    if report.layers_run:
        lines.append(f"Layers run:     {', '.join(report.layers_run)}")
    for layer, why in report.layers_skipped.items():
        lines.append(f"Layer skipped:  {layer} ({why})")
    lines.append("")

    counts = report.counts
    summary = "  ".join(f"{s}:{counts[s]}" for s in SEVERITIES if counts[s])
    lines.append(f"Findings:       {summary or 'none'}")
    lines.append(f"Verdict:        {'BLOCKED' if report.blocked else 'no blocking findings'}")
    lines.append(f"Duration:       {report.duration_ms:.0f}ms")
    lines.append("")

    if report.findings:
        order = {s: i for i, s in enumerate(SEVERITIES)}
        for f in sorted(report.findings, key=lambda x: order[x.severity]):
            lines.append(f"[{GLYPH[f.severity]}] {f.severity}  {f.title}   (effort {f.effort})")
            lines.append(f"      where: {f.location}")
            lines.append(f"      what:  {f.detail}")
            lines.append(f"      fix:   {f.recommendation}")
            lines.append("")

    usage = report.facts.get("usage")
    if usage:
        by_source = usage["by_source"]
        ag_count = usage.get("antigravity_transcripts")
        ag_note = f"; {ag_count} Antigravity transcript(s)" if ag_count is not None else ""
        lines.append(f"Usage (local transcripts -- no model calls{ag_note})")
        lines.append(
            f"  skill_tool={by_source['skill_tool']}  "
            f"path_read={by_source['path_read']}  "
            f"antigravity={by_source['antigravity']}; "
            f"{usage['owned_invoked']}/{usage['owned_skills']} owned skills ever invoked"
        )
        for name, data in list(usage["by_skill"].items())[:10]:
            lines.append(
                f"    skill_tool:{data['skill_tool']:3d}  "
                f"path_read:{data['path_read']:3d}  "
                f"antigravity:{data['antigravity']:3d}  "
                f"{name}  ({data['sessions']} session(s))"
            )
        lines.append("")

    cost = report.facts.get("cost")
    if cost and cost.get("always_on_total") is not None:
        lines.append("Cost (claude plugin details)")
        lines.append(f"  always-on total: ~{cost['always_on_total']} tok/session")
        lines.append("")

    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

ALL_LAYERS = ("structure", "cost", "usage", "provenance")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="plugin_review",
        description="Review a plugin -- foreign candidate or one we already own.",
    )
    parser.add_argument("target", nargs="?", default=".",
                        help="path to a plugin or marketplace directory")
    parser.add_argument("--layers", default="all",
                        help=f"comma-separated subset of {','.join(ALL_LAYERS)} (default: all)")
    parser.add_argument("--plugin-name",
                        help="name for `claude plugin details` (cost layer); "
                             "defaults to the manifest name")
    parser.add_argument("--repo-root", default=None,
                        help="field-kit root used for usage and overlap comparison")
    parser.add_argument("--projects-dir",
                        default=str(Path.home() / ".claude" / "projects"),
                        help="session transcript directory for the usage layer")
    parser.add_argument("--usage-window", type=int, default=None, metavar="DAYS",
                        help="only count transcripts modified within DAYS (default: all time)")
    parser.add_argument("--no-antigravity", action="store_true",
                        help="skip Antigravity transcripts under ~/.t3 and ~/.gemini in the usage layer")
    parser.add_argument("--marketplaces-registry",
                        default=str(DEFAULT_MARKETPLACES_REGISTRY),
                        help="harness marketplace registry used to locate installed "
                             "upstream copies for the vendored-drift check")
    parser.add_argument("--always-on-ceiling", type=int, default=1000,
                        help="max always-on tokens before the cost layer flags it")
    parser.add_argument("--no-strict", action="store_true",
                        help="do not pass --strict to `claude plugin validate`")
    parser.add_argument("--json", nargs="?", const="-", metavar="PATH",
                        help="emit JSON to stdout, or to PATH")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"error: target not found: {target}", file=sys.stderr)
        return 2

    repo_root = Path(args.repo_root).resolve() if args.repo_root else Path.cwd().resolve()

    requested = ALL_LAYERS if args.layers == "all" else tuple(
        s.strip() for s in args.layers.split(",") if s.strip()
    )
    unknown = [layer for layer in requested if layer not in ALL_LAYERS]
    if unknown:
        print(f"error: unknown layer(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    report = ReviewReport(target=str(target))
    started = time.perf_counter()

    if "structure" in requested:
        layer_structure(target, report, strict=not args.no_strict)
        layer_structure_components(target, report)

    if "cost" in requested:
        name = args.plugin_name
        if not name:
            manifest = target / ".claude-plugin" / "plugin.json"
            if manifest.is_file():
                try:
                    name = json.loads(read_text(manifest)).get("name")
                except (json.JSONDecodeError, ValueError):
                    name = None
        if name:
            layer_cost(name, report, args.always_on_ceiling)
        else:
            report.layers_skipped["cost"] = "no plugin name (pass --plugin-name)"

    if "usage" in requested:
        layer_usage(
            repo_root,
            report,
            Path(args.projects_dir).expanduser(),
            args.usage_window,
            antigravity_transcripts=[] if args.no_antigravity else None,
        )

    if "provenance" in requested:
        layer_provenance(target, report, repo_root,
                         Path(args.marketplaces_registry).expanduser())

    report.duration_ms = (time.perf_counter() - started) * 1000

    if args.json:
        payload = json.dumps(report.to_dict(), indent=2)
        if args.json == "-":
            print(payload)
        else:
            Path(args.json).write_text(payload, encoding="utf-8")
            print(f"wrote {args.json}")
    else:
        print(render(report))

    return 1 if report.blocked else 0


if __name__ == "__main__":
    sys.exit(main())
