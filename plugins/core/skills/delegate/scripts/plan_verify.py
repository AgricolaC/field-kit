#!/usr/bin/env python3
"""Static plan-graph lint and goal-backward must_haves verification.

# ---------------------------------------------------------------
# VENDORED: adapted from upstream; re-derive rather than patching blindly.
#   Source:    https://github.com/open-gsd/gsd-core
#   Path:      src/verify.cts, gsd-core/references/verify-command-path-resolvability.md
#   Commit:    11ffcb53b888a85f49fd2a40339076ae911f77c3  (2026-12-02)
#   Author:    Open GSD contributors (Tom Boucher)
#   License:   MIT
#   Adapted:   plugins/core/skills/delegate/scripts/plan_verify.py:
#              cmdVerifyArtifacts + cmdVerifyKeyLinks + command path resolvability
#              ported to stdlib Python; combined with DAG wave/collision lint and
#              spec-kit [NEEDS CLARIFICATION] / analyze checks
#              (https://github.com/github/spec-kit @ 451edb8cbf4cb12cb2971b4de9a0c316ff1d22c9,
#               2026-12-02, MIT, templates/commands/{clarify,analyze}.md).
#   Deviation: Clean stdlib Python port tailored to field-kit's Markdown +
#              ```json plan schema; omits YAML frontmatter and GSD .planning/
#              state files.
# ---------------------------------------------------------------
"""
from __future__ import annotations

import ast
import fnmatch
import io
import json
import os
import re
import shlex
import shutil
import tokenize
from pathlib import Path

TASK_HEADING_RE = re.compile(r"^###\s+Task\s+(\d+)\s*:\s*(.+?)\s*$")
WRITE_SCOPE_RE = re.compile(r"^(?:-\s+)?(?:\*\*)?Write scope(?::\*\*|\*\*\s*:|:)\s*(.+)$", re.IGNORECASE)
DONE_RE = re.compile(r"^(?:-\s+)?(?:\*\*)?Done(?::\*\*|\*\*\s*:|:)\s*(.+)$", re.IGNORECASE)
BLOCKED_BY_RE = re.compile(r"^(?:-\s+)?(?:\*\*)?Blocked by(?::\*\*|\*\*\s*:|:)\s*(.+)$", re.IGNORECASE)
ROLE_RE = re.compile(r"^(?:-\s+)?(?:\*\*)?Role(?::\*\*|\*\*\s*:|:)\s*(.+)$", re.IGNORECASE)
SPEC_HEADER_RE = re.compile(r"^\*\*Spec(?::\*\*|\*\*\s*:)\s*(.+)$", re.MULTILINE)
EXECUTION_HEADER_RE = re.compile(r"^>\s*\*\*Execution(?::\*\*|\*\*\s*:)\s*(.+)$", re.MULTILINE)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
CLARIFICATION_RE = re.compile(r"\[NEEDS CLARIFICATION\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\b(TBD|TODO|FIXME)\b|\bimplement later\b")
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")

SHELL_BUILTINS = frozenset({
    "true", "false", ":", "test", "[", "echo", "printf", "set", "export",
    "unset", "command", "builtin",
})

CODE_EXTS = frozenset({".py", ".rs", ".ts", ".tsx", ".js", ".jsx", ".go"})
MUST_HAVES_KEYS = frozenset({"artifacts", "key_links"})
ARTIFACT_OBJ_KEYS = frozenset({"path", "new", "check_stubs", "min_lines", "contains", "exports"})
KEY_LINK_KEYS = frozenset({"from", "to", "pattern", "via"})


def _has_traversal(rel_path: str) -> bool:
    if not rel_path or rel_path.startswith(("/", "~")):
        return True
    if os.path.isabs(rel_path):
        return True
    return ".." in Path(rel_path).parts


def _norm_parts(scope: str) -> tuple[str, ...]:
    cleaned = os.path.normpath(scope.strip("/"))
    if cleaned in ("", "."):
        return ()
    return Path(cleaned).parts


def _scopes_overlap(a: str, b: str) -> bool:
    if _has_traversal(a) or _has_traversal(b):
        return True
    pa, pb = _norm_parts(a), _norm_parts(b)
    n = min(len(pa), len(pb))
    return pa[:n] == pb[:n]


def _scope_covers(role_scope: str, task_scope: str) -> bool:
    if _has_traversal(role_scope) or _has_traversal(task_scope):
        return False
    pr, pt = _norm_parts(role_scope), _norm_parts(task_scope)
    if len(pr) <= len(pt) and pt[: len(pr)] == pr:
        return True
    if "*" in task_scope or "?" in task_scope:
        rs_norm = role_scope.strip("/")
        ts_norm = task_scope.strip("/")
        if ts_norm.startswith(rs_norm + "/") or fnmatch.fnmatch(ts_norm, rs_norm):
            return True
    return False


def _parse_scope_list(raw: str) -> list[str]:
    text = raw.strip()
    if text.startswith("`"):
        end_tick = text.find("`", 1)
        if end_tick != -1:
            text = text[1:end_tick].strip()
    if text.startswith("["):
        end_bracket = text.find("]")
        if end_bracket != -1:
            candidate = text[: end_bracket + 1]
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, list) and all(isinstance(x, str) for x in parsed):
                    return [x.strip() for x in parsed if x.strip()]
            except json.JSONDecodeError:
                pass
    text = text.strip("`")
    parts = [p.strip().strip("`\"'") for p in text.split(",")]
    return [p for p in parts if p and p.lower() not in ("none", "[]")]


def _parse_blockers(raw: str) -> list[int]:
    text = raw.strip()
    if text.startswith("`"):
        end_tick = text.find("`", 1)
        if end_tick != -1:
            text = text[1:end_tick].strip()
    text = text.strip("`")
    if not text or text.lower() in ("none", "[]", "n/a", "-"):
        return []
    if text.startswith("["):
        end_bracket = text.find("]")
        if end_bracket != -1:
            try:
                parsed = json.loads(text[: end_bracket + 1])
                if isinstance(parsed, list):
                    return [int(x) for x in parsed]
            except (json.JSONDecodeError, ValueError, TypeError):
                pass
    expanded = re.sub(
        r"\b(\d+)\s*[-–—]\s*(\d+)\b",
        lambda m: " ".join(str(x) for x in range(int(m.group(1)), int(m.group(2)) + 1)),
        text,
    )
    return [int(m) for m in re.findall(r"\b\d+\b", expanded)]


def _parse_done_cmd(raw: str) -> str:
    text = raw.strip()
    m = re.match(r"^`([^`]+)`", text)
    if m:
        return m.group(1).strip()
    return text.strip("`").strip()


def _strip_inline_code(text: str) -> str:
    return re.sub(r"`[^`\n]*`", "", text)


def _strip_code_for_clarification(text: str) -> str:
    lines = text.splitlines()
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in lines:
        s = line.strip()
        fm = FENCE_OPEN_RE.match(s)
        if fm:
            marker = fm.group(1)
            if fence_char is None:
                fence_char, fence_len = marker[0], len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and s == marker:
                fence_char = None
                continue
        if fence_char is None:
            out.append(_strip_inline_code(line))
    return "\n".join(out)


def parse_tasks(md_text: str) -> list[dict]:
    """Extract Task N blocks with Write scope, Done, Blocked by, Role, and body."""
    tasks: list[dict] = []
    current: dict | None = None
    fence_char: str | None = None
    fence_len = 0

    for line in md_text.splitlines():
        stripped = line.strip()
        fm = FENCE_OPEN_RE.match(stripped)
        if fm:
            marker = fm.group(1)
            if fence_char is None:
                if stripped.startswith("```json") and "plan" in stripped:
                    if current is not None:
                        tasks.append(current)
                        current = None
                fence_char, fence_len = marker[0], len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and stripped == marker:
                fence_char = None
                continue
        if fence_char is not None:
            continue

        heading = TASK_HEADING_RE.match(stripped)
        if heading:
            if current is not None:
                tasks.append(current)
            current = {
                "id": int(heading.group(1)),
                "title": heading.group(2),
                "write_scope": [],
                "has_write_scope": False,
                "done": "",
                "blocked_by": [],
                "has_blocked_by": False,
                "role": None,
                "body_lines": [],
            }
            continue
        if current is not None and (stripped.startswith("## ") or stripped.startswith("### ")):
            tasks.append(current)
            current = None
            continue

        if current is None:
            continue

        ws = WRITE_SCOPE_RE.match(stripped)
        if ws:
            current["write_scope"] = _parse_scope_list(ws.group(1))
            current["has_write_scope"] = True
            continue
        dn = DONE_RE.match(stripped)
        if dn:
            current["done"] = _parse_done_cmd(dn.group(1))
            continue
        bb = BLOCKED_BY_RE.match(stripped)
        if bb:
            current["blocked_by"] = _parse_blockers(bb.group(1))
            current["has_blocked_by"] = True
            continue
        rl = ROLE_RE.match(stripped)
        if rl:
            current["role"] = rl.group(1).strip().strip("`")
            continue
        current["body_lines"].append(line)

    if current is not None:
        tasks.append(current)
    return tasks


def compute_waves(
    tasks: list[dict],
    *,
    check_collisions: bool = True,
    roles_by_name: dict[str, dict] | None = None,
) -> tuple[list[list[int]], list[str]]:
    """Topologically sort tasks into execution waves and detect cycles/collisions."""
    errors: list[str] = []
    by_id: dict[int, dict] = {}
    for t in tasks:
        if t["id"] in by_id:
            errors.append(f"duplicate heading for Task {t['id']}")
        else:
            by_id[t["id"]] = t
    if errors:
        return [], errors

    for t in tasks:
        for dep in t["blocked_by"]:
            if dep == t["id"]:
                errors.append(f"Task {t['id']} cannot depend on itself")
            elif dep not in by_id:
                errors.append(f"Task {t['id']} references unknown blocker Task {dep}")
    if errors:
        return [], errors

    indegree = {t["id"]: len(set(t["blocked_by"])) for t in tasks}
    dependents: dict[int, list[int]] = {t["id"]: [] for t in tasks}
    for t in tasks:
        for dep in set(t["blocked_by"]):
            dependents[dep].append(t["id"])

    frontier = sorted(tid for tid, deg in indegree.items() if deg == 0)
    waves: list[list[int]] = []
    visited = 0

    while frontier:
        waves.append(frontier)
        visited += len(frontier)
        next_wave: list[int] = []
        for tid in frontier:
            for nxt in dependents[tid]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    next_wave.append(nxt)
        frontier = sorted(next_wave)

    if visited != len(tasks):
        stuck = sorted(tid for tid, deg in indegree.items() if deg > 0)
        errors.append(f"dependency cycle detected involving Tasks {stuck}")
        return [], errors

    if check_collisions:
        for wave_idx, wave_ids in enumerate(waves, start=1):
            for i, tid_a in enumerate(wave_ids):
                ta = by_id[tid_a]
                for tid_b in wave_ids[i + 1 :]:
                    tb = by_id[tid_b]
                    # Two tasks explicitly assigned to the same max=1 role run sequentially.
                    ra, rb = ta.get("role"), tb.get("role")
                    if ra and ra == rb and roles_by_name and roles_by_name.get(ra, {}).get("max", 1) == 1:
                        continue
                    if ra == "coordinator" and rb == "coordinator":
                        continue
                    for sa in ta["write_scope"]:
                        for sb in tb["write_scope"]:
                            if _scopes_overlap(sa, sb):
                                errors.append(
                                    f"Wave {wave_idx} write-scope collision between Task {tid_a} "
                                    f"({sa}) and Task {tid_b} ({sb}); add Blocked by or split scopes"
                                )
    return waves, errors


def _extract_leading_runner(cmd: str) -> str | None:
    text = cmd.strip()
    if not text:
        return None
    while True:
        cd_match = re.match(r"^cd\s+\S+\s*(?:&&|;)\s*(.+)$", text)
        if not cd_match:
            break
        text = cd_match.group(1).strip()
    # Skip leading KEY=VAL env assignments (including $(...) values) safely.
    while True:
        env_match = re.match(r"^[A-Za-z_][A-Za-z0-9_]*=(?:\$\([^)]*\)|\"[^\"]*\"|'[^']*'|\S+)\s+(.+)$", text)
        if not env_match:
            break
        text = env_match.group(1).strip()
    try:
        tokens = shlex.split(text)
    except ValueError:
        tokens = text.split()
    for tok in tokens:
        if ENV_ASSIGN_RE.match(tok):
            continue
        return tok
    return None


def _check_done_runners(tasks: list[dict], repo_root: Path) -> list[str]:
    warnings: list[str] = []
    for t in tasks:
        cmd = t["done"]
        if not cmd:
            continue
        runner = _extract_leading_runner(cmd)
        if not runner or runner in SHELL_BUILTINS:
            continue
        expanded = os.path.expanduser(os.path.expandvars(runner))
        if "/" in expanded:
            target = (repo_root / expanded) if not Path(expanded).is_absolute() else Path(expanded)
            if not target.exists():
                warnings.append(f"Task {t['id']} Done runner '{runner}' not found on disk")
        elif shutil.which(expanded) is None:
            warnings.append(f"Task {t['id']} Done runner '{runner}' not found on PATH")
    return warnings


def _resolve_spec_path(md_text: str, plan_path: Path, repo_root: Path) -> Path | None:
    match = SPEC_HEADER_RE.search(md_text)
    if not match:
        return None
    raw = match.group(1).strip()
    link = MD_LINK_RE.search(raw)
    target = link.group(1) if link else raw.strip("`").split()[0]
    if target.startswith(("http://", "https://")):
        return None
    for base in (plan_path.parent, repo_root):
        candidate = (base / target).resolve()
        if candidate.is_file():
            return candidate
    return None


def validate_must_haves_schema(plan: dict) -> list[str]:
    """Validate must_haves keys, relative paths, and regex syntax at lint time."""
    must_haves = plan.get("must_haves")
    if must_haves is None:
        return []
    if not isinstance(must_haves, dict):
        return ['"must_haves" must be a JSON object']
    errors: list[str] = []
    unknown_top = set(must_haves.keys()) - MUST_HAVES_KEYS
    if unknown_top:
        errors.append(f'"must_haves" has unknown key(s): {sorted(unknown_top)}')

    artifacts = must_haves.get("artifacts", [])
    if not isinstance(artifacts, list):
        errors.append('"must_haves.artifacts" must be a list')
    else:
        for i, entry in enumerate(artifacts):
            if isinstance(entry, str):
                art_path = entry
            elif isinstance(entry, dict):
                unknown_art = set(entry.keys()) - ARTIFACT_OBJ_KEYS
                if unknown_art:
                    errors.append(f"must_haves.artifacts[{i}] has unknown key(s): {sorted(unknown_art)}")
                art_path = entry.get("path")
            else:
                errors.append(f"must_haves.artifacts[{i}] must be a path string or object")
                continue
            if not isinstance(art_path, str) or not art_path.strip():
                errors.append(f"must_haves.artifacts[{i}] missing non-empty path")
            elif _has_traversal(art_path):
                errors.append(f"must_haves.artifacts[{i}] path '{art_path}' must be relative inside repo")

    key_links = must_haves.get("key_links", [])
    if not isinstance(key_links, list):
        errors.append('"must_haves.key_links" must be a list')
    else:
        for i, link in enumerate(key_links):
            if not isinstance(link, dict):
                errors.append(f"must_haves.key_links[{i}] must be a JSON object")
                continue
            unknown_link = set(link.keys()) - KEY_LINK_KEYS
            if unknown_link:
                errors.append(f"must_haves.key_links[{i}] has unknown key(s): {sorted(unknown_link)}")
            for field in ("from", "to"):
                val = link.get(field)
                if not isinstance(val, str) or not val.strip():
                    errors.append(f"must_haves.key_links[{i}] missing '{field}'")
                elif _has_traversal(val):
                    errors.append(f"must_haves.key_links[{i}].{field} '{val}' must be relative inside repo")
            pat = link.get("pattern")
            if not isinstance(pat, str) or not pat:
                errors.append(f"must_haves.key_links[{i}] missing 'pattern'")
            else:
                try:
                    re.compile(pat)
                except re.error as exc:
                    errors.append(f"must_haves.key_links[{i}].pattern invalid regex: {exc}")
    return errors


def _should_check_wave_collisions(md_text: str, tasks: list[dict], roles: list[dict]) -> bool:
    write_roles = [r for r in roles if isinstance(r, dict) and r.get("write_scope")]
    exec_match = EXECUTION_HEADER_RE.search(md_text)
    exec_text = exec_match.group(1).lower() if exec_match else ""
    if "parallel" in exec_text:
        return True
    if any(phrase in exec_text for phrase in ("in place", "in order", "one task after another", "no delegation")):
        return False
    if exec_match and not write_roles:
        return False
    return len(write_roles) >= 2 or any(t["has_blocked_by"] for t in tasks) or not exec_match


def lint_plan(
    md_text: str,
    plan: dict,
    plan_path: Path,
    repo_root: Path,
) -> tuple[list[str], list[str], list[list[int]]]:
    """Run static DAG, cross-artifact, clarification, schema, and Done-runner checks."""
    errors: list[str] = []
    warnings: list[str] = []

    errors.extend(validate_must_haves_schema(plan))

    if CLARIFICATION_RE.search(_strip_code_for_clarification(md_text)):
        errors.append(f"{plan_path.name} still contains unresolved [NEEDS CLARIFICATION] markers")
    spec_path = _resolve_spec_path(md_text, plan_path, repo_root)
    if spec_path is not None and CLARIFICATION_RE.search(_strip_code_for_clarification(spec_path.read_text(errors="replace"))):
        errors.append(f"referenced spec {spec_path.name} still contains unresolved [NEEDS CLARIFICATION] markers")

    tasks = parse_tasks(md_text)
    for t in tasks:
        for ts in t["write_scope"]:
            if _has_traversal(ts):
                errors.append(f"Task {t['id']} write scope '{ts}' must be relative inside repository")

    roles = [r for r in plan.get("roles", []) if isinstance(r, dict)]
    roles_by_name = {r["name"]: r for r in roles if isinstance(r.get("name"), str)}
    check_collisions = _should_check_wave_collisions(md_text, tasks, roles)
    waves, dag_errors = compute_waves(tasks, check_collisions=check_collisions, roles_by_name=roles_by_name)
    errors.extend(dag_errors)

    for t in tasks:
        for line in t["body_lines"]:
            m = PLACEHOLDER_RE.search(_strip_inline_code(line))
            if m:
                errors.append(f"Task {t['id']} contains unresolved placeholder '{m.group(0)}'")
                break

    write_roles = [r for r in roles if r.get("write_scope")]
    all_role_scopes = [s for r in write_roles for s in r.get("write_scope", []) if isinstance(s, str)]
    if write_roles:
        unlabeled_tasks = [t for t in tasks if t["write_scope"] and t.get("role") is None]
        covered_unlabeled = 0
        uncovered_msgs: list[str] = []
        for t in tasks:
            role_name = t.get("role")
            if role_name == "coordinator":
                continue
            if role_name is not None:
                if role_name not in roles_by_name:
                    errors.append(f"Task {t['id']} references unknown role '{role_name}'")
                else:
                    r_scopes = roles_by_name[role_name].get("write_scope", [])
                    for ts in t["write_scope"]:
                        if not any(_scope_covers(rs, ts) for rs in r_scopes):
                            errors.append(
                                f"Task {t['id']} write scope '{ts}' is not covered by role '{role_name}' write_scope"
                            )
                continue
            task_covered = True
            for ts in t["write_scope"]:
                if not any(_scope_covers(rs, ts) for rs in all_role_scopes):
                    task_covered = False
                    uncovered_msgs.append(
                        f"Task {t['id']} write scope '{ts}' is not covered by any role's write_scope"
                    )
            if t["write_scope"] and task_covered:
                covered_unlabeled += 1

        if uncovered_msgs:
            # Fail closed if zero unlabeled tasks match any role; warn on mixed coordinator+role plans.
            if covered_unlabeled == 0 and unlabeled_tasks:
                errors.extend(uncovered_msgs)
            else:
                for msg in uncovered_msgs:
                    warnings.append(f"{msg} (add '- **Role**: coordinator' if coordinator-owned)")

    warnings.extend(_check_done_runners(tasks, repo_root))
    return errors, warnings, waves


def _within_root(rel_path: str, repo_root: Path) -> Path | None:
    if _has_traversal(rel_path):
        return None
    root_resolved = repo_root.resolve()
    candidate = (root_resolved / rel_path).resolve()
    if candidate == root_resolved or root_resolved in candidate.parents:
        return candidate
    return None


def _is_protocol_or_abstract(node: ast.FunctionDef | ast.AsyncFunctionDef, parents: dict[int, ast.AST]) -> bool:
    for dec in node.decorator_list:
        name = dec.id if isinstance(dec, ast.Name) else (dec.attr if isinstance(dec, ast.Attribute) else "")
        if name == "abstractmethod":
            return True
    parent = parents.get(id(node))
    if isinstance(parent, ast.ClassDef):
        for base in parent.bases:
            bname = base.id if isinstance(base, ast.Name) else (base.attr if isinstance(base, ast.Attribute) else "")
            if bname == "Protocol":
                return True
    return False


def _python_stub_reason(content: str) -> str | None:
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return None
    parents: dict[int, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[id(child)] = parent

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if _is_protocol_or_abstract(node, parents):
            continue
        body = list(node.body)
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            body = body[1:]
        if len(body) != 1:
            continue
        stmt = body[0]
        if isinstance(stmt, ast.Pass):
            return f"stub function '{node.name}' with bare pass"
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
            return f"stub function '{node.name}' with bare ..."
        if isinstance(stmt, ast.Raise) and stmt.exc is not None:
            exc = stmt.exc
            exc_name = exc.func.id if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) else (
                exc.id if isinstance(exc, ast.Name) else ""
            )
            if exc_name == "NotImplementedError":
                return f"stub function '{node.name}' raises NotImplementedError"
    return None


def _detect_stub(path: Path, content: str) -> str | None:
    ext = path.suffix.lower()
    if ext not in CODE_EXTS:
        return None
    if ext == ".py":
        py_reason = _python_stub_reason(content)
        if py_reason:
            return py_reason
        try:
            for tok in tokenize.generate_tokens(io.StringIO(content).readline):
                if tok.type == tokenize.COMMENT and re.search(r"^#\s*TODO:", tok.string):
                    return "contains # TODO: comment"
        except (tokenize.TokenError, IndentationError):
            pass
        return None
    if re.search(r"(?://|/\*)\s*TODO:", content):
        return "contains TODO: comment"
    if ext == ".rs":
        if re.search(r"\b(?:todo|unimplemented)!\s*\(", content):
            return "contains todo!()/unimplemented!() macro"
    return None


def verify_must_haves(plan: dict, repo_root: Path) -> list[dict]:
    """Verify optional must_haves (exists -> substantive -> wired) at closeout."""
    schema_errors = validate_must_haves_schema(plan)
    if schema_errors:
        return [{"kind": "MISSING", "target": "must_haves", "detail": err} for err in schema_errors]

    must_haves = plan.get("must_haves")
    if must_haves is None:
        return []

    gaps: list[dict] = []
    for entry in must_haves.get("artifacts", []):
        art_path = entry if isinstance(entry, str) else entry["path"]
        check_stubs = True if isinstance(entry, str) else entry.get("check_stubs", True)
        target = _within_root(art_path, repo_root)
        if target is None:
            gaps.append({"kind": "MISSING", "target": art_path, "detail": "path escapes repository root"})
            continue
        if not target.exists():
            gaps.append({"kind": "MISSING", "target": art_path, "detail": "file not found"})
            continue
        if not target.is_file():
            gaps.append({"kind": "MISSING", "target": art_path, "detail": "path is not a regular file"})
            continue
        if target.stat().st_size == 0:
            gaps.append({"kind": "MISSING", "target": art_path, "detail": "file is empty (0 bytes)"})
            continue
        if check_stubs:
            content = target.read_text(errors="replace")
            stub_reason = _detect_stub(target, content)
            if stub_reason:
                gaps.append({"kind": "STUB", "target": art_path, "detail": stub_reason})

    for link in must_haves.get("key_links", []):
        src_rel, dst_rel, pattern = link["from"], link["to"], link["pattern"]
        pair_label = f"{src_rel} -> {dst_rel}"
        dst = _within_root(dst_rel, repo_root)
        if dst is None or not dst.is_file():
            gaps.append({"kind": "UNWIRED", "target": pair_label, "detail": f"target '{dst_rel}' missing or invalid"})
            continue
        src = _within_root(src_rel, repo_root)
        if src is None or not src.is_file():
            gaps.append({"kind": "UNWIRED", "target": pair_label, "detail": f"source '{src_rel}' missing or invalid"})
            continue
        compiled = re.compile(pattern)
        if not compiled.search(src.read_text(errors="replace")):
            gaps.append({"kind": "UNWIRED", "target": pair_label, "detail": f"pattern '{pattern}' not found in {src_rel}"})

    return gaps
