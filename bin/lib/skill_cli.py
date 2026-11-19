"""Static checker comparing documented skill CLI commands with script argparse ASTs."""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path
import re
import shlex


PYTHON_TOKEN_RE = re.compile(r"^(?:.*/)?python3?$")
SCRIPT_TOKEN_RE = re.compile(r"^(?:.+/)?scripts/.+\.py$")
FENCE_OPEN_RE = re.compile(r"^\s*(```+|~~~+)(.*)$")
CODE_SPAN_RE = re.compile(r"(`+)([^`\n]+?)\1")
NUMBER_RE = re.compile(r"^-\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$")

SHELL_STOP_TOKENS = {"|", "||", "&&", ";", ">", ">>", "<", "&", "2>&1", "1>&2", "&>"}
ZERO_ARG_ACTIONS = {"store_true", "store_false", "store_const", "count", "help", "version"}


@dataclass(frozen=True)
class Command:
    file: Path
    line: int
    script_rel: str
    argv: list[str]


@dataclass(frozen=True)
class OptionSpec:
    flags: tuple[str, ...]
    required: bool = False
    min_args: int = 1
    max_args: int | None = 1


@dataclass(frozen=True)
class PositionalSpec:
    name: str
    min_args: int = 1
    max_args: int | None = 1


@dataclass(frozen=True)
class MutexGroupSpec:
    options: tuple[OptionSpec, ...]
    required: bool = False


@dataclass
class ParserSpec:
    options: list[OptionSpec] = field(default_factory=list)
    positionals: list[PositionalSpec] = field(default_factory=list)
    mutex_groups: list[MutexGroupSpec] = field(default_factory=list)
    add_help: bool = True

    def option_map(self) -> dict[str, OptionSpec]:
        mapping: dict[str, OptionSpec] = {}
        if self.add_help:
            help_opt = OptionSpec(flags=("-h", "--help"), required=False, min_args=0, max_args=0)
            mapping["-h"] = help_opt
            mapping["--help"] = help_opt
        for opt in self.options:
            for flag in opt.flags:
                mapping[flag] = opt
        return mapping


@dataclass(frozen=True)
class Finding:
    file: Path
    line: int
    script_rel: str
    kind: str  # "error" or "unparsed"
    message: str

    def format(self, root: Path | None = None) -> str:
        display = self.file
        if root is not None:
            try:
                display = self.file.resolve().relative_to(root.resolve())
            except ValueError:
                display = self.file
        return f"{display}:{self.line}: {self.script_rel}: {self.kind}: {self.message}"


def _is_shell_stop(token: str) -> bool:
    return (
        token in SHELL_STOP_TOKENS
        or token.startswith(">>")
        or (token.startswith(">") and not token.startswith("><"))
        or token.startswith("2>")
        or token.startswith("1>")
        or token.startswith("&>")
    )


def _is_skipped_script_path(script_rel: str) -> bool:
    return "$" in script_rel or script_rel.startswith(".understory/")


def _extract_commands_from_snippet(
    md_path: Path, line_no: int, text: str
) -> list[Command]:
    stripped = text.strip()
    if not stripped or stripped.startswith("#"):
        return []
    if stripped.startswith("$ "):
        stripped = stripped[2:].lstrip()
    if "scripts/" not in stripped or "python" not in stripped:
        return []

    try:
        tokens = shlex.split(stripped, comments=True)
    except ValueError:
        return []

    commands: list[Command] = []
    i = 0
    while i < len(tokens) - 1:
        if PYTHON_TOKEN_RE.match(tokens[i]) and SCRIPT_TOKEN_RE.match(tokens[i + 1]):
            script_rel = tokens[i + 1]
            j = i + 2
            argv: list[str] = []
            while j < len(tokens) and not _is_shell_stop(tokens[j]):
                argv.append(tokens[j])
                j += 1
            if not _is_skipped_script_path(script_rel):
                commands.append(Command(file=md_path, line=line_no, script_rel=script_rel, argv=argv))
            i = j + 1
            continue
        i += 1
    return commands


def _ends_with_continuation(line: str) -> bool:
    stripped = line.rstrip()
    if not stripped.endswith("\\"):
        return False
    backslashes = len(stripped) - len(stripped.rstrip("\\"))
    return backslashes % 2 == 1


def doc_commands(md_path: Path) -> list[Command]:
    """Extract documented python scripts/... commands from code spans and fenced blocks."""
    md_path = Path(md_path)
    lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    commands: list[Command] = []

    in_fence_char = ""
    in_fence_len = 0
    fence_lang = ""
    buf_lines: list[str] = []
    buf_start_line = 0

    def flush_buf() -> None:
        nonlocal buf_lines, buf_start_line
        if buf_lines:
            joined = " ".join(buf_lines)
            commands.extend(_extract_commands_from_snippet(md_path, buf_start_line, joined))
            buf_lines = []
            buf_start_line = 0

    for line_no, line in enumerate(lines, 1):
        if in_fence_char:
            close_match = re.match(rf"^\s*{re.escape(in_fence_char)}{{{in_fence_len},}}\s*$", line)
            if close_match:
                flush_buf()
                in_fence_char = ""
                in_fence_len = 0
                fence_lang = ""
                continue

            if fence_lang == "mermaid":
                continue

            if not buf_lines:
                stripped = line.lstrip()
                if not stripped or stripped.startswith("#"):
                    continue
                buf_start_line = line_no

            if _ends_with_continuation(line):
                buf_lines.append(line.rstrip()[:-1])
            else:
                buf_lines.append(line)
                flush_buf()
            continue

        open_match = FENCE_OPEN_RE.match(line)
        if open_match:
            marker = open_match.group(1)
            in_fence_char = marker[0]
            in_fence_len = len(marker)
            fence_lang = open_match.group(2).strip().lower()
            continue

        for span_match in CODE_SPAN_RE.finditer(line):
            commands.extend(_extract_commands_from_snippet(md_path, line_no, span_match.group(2)))

    flush_buf()
    return commands


def _nargs_bounds(nargs_val: object, action: str) -> tuple[int, int | None] | None:
    if action in ZERO_ARG_ACTIONS:
        return (0, 0)
    if nargs_val is None:
        return (1, 1)
    if nargs_val == "?":
        return (0, 1)
    if nargs_val == "*":
        return (0, None)
    if nargs_val == "+":
        return (1, None)
    if isinstance(nargs_val, int) and not isinstance(nargs_val, bool):
        return (nargs_val, nargs_val)
    return None


def _positional_bounds(nargs_val: object) -> tuple[int, int | None] | None:
    if nargs_val is None:
        return (1, 1)
    if nargs_val == "?":
        return (0, 1)
    if nargs_val == "*":
        return (0, None)
    if nargs_val == "+":
        return (1, None)
    if isinstance(nargs_val, int) and not isinstance(nargs_val, bool):
        return (nargs_val, nargs_val)
    return None


def _is_attr_call(node: ast.AST, attr_name: str) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr_name
    )


def _uses_manual_cli(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "sys"
            and node.attr == "argv"
        ):
            return True
        if isinstance(node, ast.Import):
            if any(alias.name in {"getopt", "click", "typer", "docopt"} for alias in node.names):
                return True
        if isinstance(node, ast.ImportFrom) and node.module in {"getopt", "click", "typer", "docopt"}:
            return True
    return False


def parser_spec(py_path: Path) -> ParserSpec | None:
    """Parse argparse add_argument calls from a Python script AST without executing it."""
    py_path = Path(py_path)
    try:
        source = py_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(py_path))
    except (OSError, SyntaxError):
        return None

    add_help = True
    mutex_vars: dict[str, tuple[bool, list[OptionSpec]]] = {}
    add_arg_calls: list[ast.Call] = []

    for node in ast.walk(tree):
        if _is_attr_call(node, "add_subparsers"):
            return None
        if _is_attr_call(node, "parse_known_args") or _is_attr_call(
            node, "parse_known_intermixed_args"
        ):
            return None
        if isinstance(node, ast.Call):
            is_ap = (
                isinstance(node.func, ast.Attribute) and node.func.attr == "ArgumentParser"
            ) or (isinstance(node.func, ast.Name) and node.func.id == "ArgumentParser")
            if is_ap:
                for kw in node.keywords:
                    if kw.arg == "add_help" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                        add_help = False
            if _is_attr_call(node, "add_argument"):
                add_arg_calls.append(node)

        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if _is_attr_call(node.value, "add_mutually_exclusive_group"):
                req = False
                for kw in node.value.keywords:
                    if kw.arg == "required" and isinstance(kw.value, ast.Constant):
                        req = bool(kw.value.value)
                mutex_vars[node.targets[0].id] = (req, [])

    if not add_arg_calls:
        if _uses_manual_cli(tree):
            return None
        return ParserSpec(options=[], positionals=[], mutex_groups=[], add_help=add_help)

    add_arg_calls.sort(key=lambda n: (n.lineno, n.col_offset))
    options: list[OptionSpec] = []
    positionals: list[PositionalSpec] = []

    for call in add_arg_calls:
        if not call.args:
            return None
        names: list[str] = []
        for arg in call.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                names.append(arg.value)
            else:
                return None

        kw_map: dict[str, ast.AST] = {}
        for kw in call.keywords:
            if kw.arg is not None:
                kw_map[kw.arg] = kw.value

        nargs_val: object = None
        if "nargs" in kw_map:
            n_node = kw_map["nargs"]
            if not isinstance(n_node, ast.Constant):
                return None
            nargs_val = n_node.value

        if any(name.startswith("-") for name in names):
            action = "store"
            if "action" in kw_map and isinstance(kw_map["action"], ast.Constant):
                if isinstance(kw_map["action"].value, str):
                    action = kw_map["action"].value
            required = False
            if "required" in kw_map:
                r_node = kw_map["required"]
                if not isinstance(r_node, ast.Constant):
                    return None
                required = bool(r_node.value)
            bounds = _nargs_bounds(nargs_val, action)
            if bounds is None:
                return None
            opt = OptionSpec(
                flags=tuple(names),
                required=required,
                min_args=bounds[0],
                max_args=bounds[1],
            )
            options.append(opt)
            if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
                recv = call.func.value.id
                if recv in mutex_vars:
                    mutex_vars[recv][1].append(opt)
        else:
            bounds = _positional_bounds(nargs_val)
            if bounds is None:
                return None
            positionals.append(
                PositionalSpec(
                    name=names[0],
                    min_args=bounds[0],
                    max_args=bounds[1],
                )
            )

    mutex_groups = [
        MutexGroupSpec(options=tuple(opts), required=req)
        for req, opts in mutex_vars.values()
        if opts
    ]
    return ParserSpec(
        options=options,
        positionals=positionals,
        mutex_groups=mutex_groups,
        add_help=add_help,
    )


def _is_option_like(token: str, flag_map: dict[str, OptionSpec]) -> bool:
    if token == "-" or NUMBER_RE.match(token):
        return False
    if token in flag_map:
        return True
    return token.startswith("-") and len(token) >= 2


def check(
    cmd: Command,
    spec: ParserSpec | None,
    *,
    skill_dir: Path | None = None,
) -> list[Finding]:
    """Compare a documented command against its parsed argparse spec."""
    if skill_dir is not None:
        resolved = (skill_dir / cmd.script_rel).resolve()
        try:
            within_skill = resolved.is_relative_to(skill_dir.resolve())
        except ValueError:
            within_skill = False
        if not within_skill or not resolved.is_file():
            return [
                Finding(
                    file=cmd.file,
                    line=cmd.line,
                    script_rel=cmd.script_rel,
                    kind="error",
                    message=f"script path does not resolve from skill directory: {cmd.script_rel}",
                )
            ]

    if spec is None:
        return [
            Finding(
                file=cmd.file,
                line=cmd.line,
                script_rel=cmd.script_rel,
                kind="unparsed",
                message="script parser could not be statically extracted (manual check required)",
            )
        ]

    findings: list[Finding] = []
    flag_map = spec.option_map()
    seen_options: set[OptionSpec] = set()
    positionals: list[str] = []
    after_double_dash = False

    i = 0
    argv = cmd.argv
    while i < len(argv):
        tok = argv[i]
        if not after_double_dash and tok == "--":
            after_double_dash = True
            i += 1
            continue

        if not after_double_dash and _is_option_like(tok, flag_map):
            if "=" in tok and (tok.startswith("--") or (len(tok) > 2 and tok[2] == "=")):
                flag_name, _, _ = tok.partition("=")
                opt = flag_map.get(flag_name)
                if opt is None:
                    findings.append(
                        Finding(cmd.file, cmd.line, cmd.script_rel, "error", f"unknown option {flag_name}")
                    )
                    i += 1
                    continue
                seen_options.add(opt)
                if opt.max_args == 0:
                    findings.append(
                        Finding(
                            cmd.file,
                            cmd.line,
                            cmd.script_rel,
                            "error",
                            f"option {flag_name} does not take a value",
                        )
                    )
                    i += 1
                    continue
                needed_more = max(0, opt.min_args - 1)
                i += 1
                consumed = 0
                while consumed < needed_more and i < len(argv) and not _is_option_like(argv[i], flag_map):
                    consumed += 1
                    i += 1
                if consumed < needed_more:
                    findings.append(
                        Finding(
                            cmd.file,
                            cmd.line,
                            cmd.script_rel,
                            "error",
                            f"option {flag_name} requires {opt.min_args} value(s)",
                        )
                    )
                continue

            opt = flag_map.get(tok)
            if opt is None and tok.startswith("-") and not tok.startswith("--") and len(tok) > 2:
                head = tok[:2]
                head_opt = flag_map.get(head)
                if head_opt is not None and (head_opt.max_args is None or head_opt.max_args >= 1):
                    seen_options.add(head_opt)
                    needed_more = max(0, head_opt.min_args - 1)
                    i += 1
                    consumed = 0
                    while consumed < needed_more and i < len(argv) and not _is_option_like(argv[i], flag_map):
                        consumed += 1
                        i += 1
                    if consumed < needed_more:
                        findings.append(
                            Finding(
                                cmd.file,
                                cmd.line,
                                cmd.script_rel,
                                "error",
                                f"option {head} requires {head_opt.min_args} value(s)",
                            )
                        )
                    continue
                bundle_opts = [flag_map.get(f"-{ch}") for ch in tok[1:]]
                if all(o is not None and o.max_args == 0 for o in bundle_opts):
                    for o in bundle_opts:
                        assert o is not None
                        seen_options.add(o)
                    i += 1
                    continue

            if opt is None:
                findings.append(
                    Finding(cmd.file, cmd.line, cmd.script_rel, "error", f"unknown option {tok}")
                )
                i += 1
                continue

            seen_options.add(opt)
            i += 1
            if opt.max_args == 0:
                continue

            consumed = 0
            while i < len(argv):
                if opt.max_args is not None and consumed >= opt.max_args:
                    break
                if _is_option_like(argv[i], flag_map):
                    break
                consumed += 1
                i += 1
            if consumed < opt.min_args:
                findings.append(
                    Finding(
                        cmd.file,
                        cmd.line,
                        cmd.script_rel,
                        "error",
                        f"option {tok} requires {opt.min_args} value(s)",
                    )
                )
            continue

        positionals.append(tok)
        i += 1

    for opt in spec.options:
        if opt.required and opt not in seen_options:
            flags_label = "/".join(opt.flags)
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"missing required option {flags_label}",
                )
            )

    for group in spec.mutex_groups:
        matched = [opt for opt in group.options if opt in seen_options]
        if group.required and not matched:
            choices = ", ".join(opt.flags[0] for opt in group.options)
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"missing required mutually exclusive option (one of {choices})",
                )
            )
        elif len(matched) > 1:
            used = ", ".join(opt.flags[0] for opt in matched)
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"mutually exclusive options used together: {used}",
                )
            )

    min_pos = sum(p.min_args for p in spec.positionals)
    if len(positionals) < min_pos:
        remaining = len(positionals)
        missing_names: list[str] = []
        for pos in spec.positionals:
            if remaining >= pos.min_args:
                remaining -= pos.min_args
            else:
                missing_names.append(pos.name)
                remaining = 0
        findings.append(
            Finding(
                cmd.file,
                cmd.line,
                cmd.script_rel,
                "error",
                f"missing required positional argument(s): {', '.join(missing_names)}",
            )
        )
    elif all(p.max_args is not None for p in spec.positionals):
        max_pos = sum(p.max_args for p in spec.positionals if p.max_args is not None)
        if len(positionals) > max_pos:
            extra = positionals[max_pos:]
            findings.append(
                Finding(
                    cmd.file,
                    cmd.line,
                    cmd.script_rel,
                    "error",
                    f"unexpected positional argument(s): {' '.join(extra)}",
                )
            )

    return findings


def skill_markdown_files(skill_dir: Path) -> list[Path]:
    """Return SKILL.md and references/**/*.md inside a skill directory."""
    files: list[Path] = []
    skill_md = skill_dir / "SKILL.md"
    if skill_md.is_file():
        files.append(skill_md)
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        files.extend(sorted(p for p in refs_dir.rglob("*.md") if p.is_file()))
    return files


def check_skill(
    skill_dir: Path,
    *,
    spec_cache: dict[Path, ParserSpec | None] | None = None,
) -> list[Finding]:
    """Check all documented commands in a skill directory."""
    skill_dir = Path(skill_dir)
    cache = spec_cache if spec_cache is not None else {}
    findings: list[Finding] = []
    for md_path in skill_markdown_files(skill_dir):
        for cmd in doc_commands(md_path):
            py_path = (skill_dir / cmd.script_rel).resolve()
            spec: ParserSpec | None = None
            if py_path.is_file():
                if py_path not in cache:
                    cache[py_path] = parser_spec(py_path)
                spec = cache[py_path]
            findings.extend(check(cmd, spec, skill_dir=skill_dir))
    return findings
