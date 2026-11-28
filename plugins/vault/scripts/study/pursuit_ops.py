"""study/pursuit_ops.py —— Surgical, line-preserving PURSUIT.md reader and mutator (ADR-0049).

Restricts every read/write strictly to `PURSUIT.md` files inside the vault root.
Never re-serializes full YAML frontmatter or rewrites unrelated prose/comments.
Enforces optimistic concurrency via SHA-256 (`ConflictError` -> HTTP 409) and
writes atomically via temp file + os.replace.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import frontmatter
import pursuit_horizon

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TASK_RE = re.compile(r"^(\s*-\s*\[)([ xX])(\]\s+)(.+?)\s*$")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


class ConflictError(RuntimeError):
    """Raised when a PURSUIT.md file changed on disk since the caller loaded it (HTTP 409)."""


def _resolve_pursuit_path(vault: Path, rel_path: str) -> Tuple[Path, str]:
    raw = str(rel_path or "").strip().replace("\\", "/")
    if not raw or Path(raw).is_absolute() or ".." in Path(raw).parts:
        raise ValueError(f"invalid pursuit path {rel_path!r}")
    vault_root = Path(vault).resolve()
    target = (vault_root / raw).resolve()
    if not target.is_relative_to(vault_root):
        raise ValueError(f"pursuit path escapes vault root: {rel_path!r}")
    if target.name != "PURSUIT.md":
        raise ValueError(f"only PURSUIT.md files are writable; refused {target.name!r}")
    if not target.is_file():
        raise ValueError(f"pursuit file not found: {rel_path!r}")
    return target, target.relative_to(vault_root).as_posix()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_raw(path: Path) -> Tuple[str, str]:
    data = path.read_bytes()
    return data.decode("utf-8"), _sha256_bytes(data)


def _atomic_write(path: Path, text: str) -> None:
    data = text.encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".pursuit_tmp_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _check_sha(actual_sha: str, expected_sha: Optional[str], rel_path: str) -> None:
    if expected_sha and expected_sha.strip() and expected_sha.strip() != actual_sha:
        raise ConflictError(
            f"{rel_path} changed on disk (likely edited in Obsidian); reload and try again."
        )


def _split_frontmatter_lines(text: str) -> Tuple[List[str], int, int]:
    """Return (all_lines_with_newlines, fm_start_idx, fm_end_idx) where lines[fm_start..fm_end] is inside ---."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("PURSUIT.md is missing YAML frontmatter")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("PURSUIT.md has unterminated YAML frontmatter")
    return lines, 1, end_idx


def _find_milestones_block(lines: List[str], fm_start: int, fm_end: int) -> Tuple[Optional[int], int, List[Tuple[int, int]]]:
    """Locate `milestones:` line index, block end index, and (start, end) line spans for each `- ` entry."""
    key_idx = None
    for idx in range(fm_start, fm_end):
        if re.match(r"^milestones\s*:", lines[idx]):
            key_idx = idx
            break
    if key_idx is None:
        return None, fm_end, []

    block_end = key_idx + 1
    while block_end < fm_end:
        ln = lines[block_end]
        if ln.strip() == "" or ln.startswith(" ") or ln.startswith("\t") or ln.lstrip().startswith("#"):
            # Stop if a top-level comment sits right before another top-level key
            if not (ln.startswith(" ") or ln.startswith("\t")) and ln.lstrip().startswith("#"):
                break
            block_end += 1
        else:
            break

    # Trim trailing blank lines from the milestones block
    while block_end > key_idx + 1 and lines[block_end - 1].strip() == "":
        block_end -= 1

    item_starts: List[int] = []
    item_indent: Optional[int] = None
    for idx in range(key_idx + 1, block_end):
        m = re.match(r"^([ \t]+)-\s", lines[idx])
        if m:
            ind = len(m.group(1))
            if item_indent is None:
                item_indent = ind
            if ind == item_indent:
                item_starts.append(idx)

    spans: List[Tuple[int, int]] = []
    for i, st in enumerate(item_starts):
        en = item_starts[i + 1] if i + 1 < len(item_starts) else block_end
        spans.append((st, en))
    return key_idx, block_end, spans


def _yaml_quote(text: str) -> str:
    clean = " ".join(str(text).splitlines()).strip()
    return json.dumps(clean, ensure_ascii=False)


def _format_iso_date(raw: Any) -> str:
    if isinstance(raw, datetime.datetime):
        return raw.date().isoformat()
    if isinstance(raw, datetime.date):
        return raw.isoformat()
    return str(raw or "").strip()


def _parse_body_tasks(lines: List[str], body_start: int) -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []
    in_fence = False
    section = ""
    for idx in range(body_start, len(lines)):
        raw = lines[idx].rstrip("\r\n")
        if _FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        mh = _HEADING_RE.match(raw)
        if mh:
            section = mh.group(1).strip()
            continue
        mt = _TASK_RE.match(raw)
        if mt:
            tasks.append({
                "line_no": idx + 1,
                "done": mt.group(2).lower() == "x",
                "text": mt.group(4).strip(),
                "section": section,
            })
    return tasks


def read_pursuit_detail(vault: Path, rel_path: str) -> Dict[str, Any]:
    """Read milestones, checklist tasks, and SHA-256 for one PURSUIT.md."""
    vault_root = Path(vault).resolve()
    target, norm_rel = _resolve_pursuit_path(vault_root, rel_path)
    text, sha = _read_raw(target)
    hdr = frontmatter.parse_note_header(target, max_bytes=None)
    fm = hdr.frontmatter or {}

    lines, _, fm_end = _split_frontmatter_lines(text)
    raw_ms = fm.get("milestones") if isinstance(fm.get("milestones"), list) else []
    milestones: List[Dict[str, Any]] = []
    for idx, entry in enumerate(raw_ms):
        if not isinstance(entry, dict):
            continue
        ev = str(entry.get("event") or entry.get("title") or entry.get("name") or "Milestone").strip()
        done = bool(entry.get("done") or str(entry.get("status") or "").strip().lower() in ("done", "completed"))
        note = str(entry.get("note") or "").strip()
        milestones.append({
            "index": idx,
            "date": _format_iso_date(entry.get("date") or entry.get("target")),
            "event": ev,
            "done": done,
            "note": note,
        })

    tasks = _parse_body_tasks(lines, fm_end + 1)
    return {
        "file": norm_rel,
        "pursuit_id": str(fm.get("pursuit-id") or target.parent.name),
        "vault_name": vault_root.name,
        "file_sha256": sha,
        "milestones": milestones,
        "tasks": tasks,
    }


def _mutate_flow_milestone(line: str, updates: Dict[str, Optional[str]]) -> str:
    """Update or insert keys inside an inline flow-style YAML mapping `- {date: ..., event: ...}`."""
    nl = "\n" if line.endswith("\n") else ""
    stripped = line.rstrip("\r\n")
    m = re.match(r"^([ \t]*-\s*\{)(.*)(\}\s*(?:#.*)?)$", stripped)
    if not m:
        raise ValueError("unable to parse inline flow-style milestone")
    prefix, inner, suffix = m.group(1), m.group(2), m.group(3)
    result_inner = inner.strip()
    for key, val in updates.items():
        pat = re.compile(
            rf'(?:^|,\s*){re.escape(key)}\s*:\s*(?:"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[^,}}]+)'
        )
        if val is None:
            result_inner = pat.sub("", result_inner).strip()
            result_inner = re.sub(r"^,\s*|,\s*$", "", result_inner)
            result_inner = re.sub(r",\s*,", ", ", result_inner)
        else:
            if pat.search(result_inner):
                def _repl(match):
                    lead = ", " if match.group(0).lstrip().startswith(",") else ""
                    return f"{lead}{key}: {val}"
                result_inner = pat.sub(_repl, result_inner, count=1)
            else:
                sep = ", " if result_inner else ""
                result_inner = f"{result_inner}{sep}{key}: {val}"
    return f"{prefix}{result_inner}{suffix}{nl}"


def _update_milestone_field(
    vault: Path,
    rel_path: str,
    index: int,
    updates: Dict[str, Optional[str]],
    *,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    target, norm_rel = _resolve_pursuit_path(vault, rel_path)
    text, sha = _read_raw(target)
    _check_sha(sha, expected_sha, norm_rel)
    lines, fm_start, fm_end = _split_frontmatter_lines(text)
    _, _, spans = _find_milestones_block(lines, fm_start, fm_end)
    if index < 0 or index >= len(spans):
        raise ValueError(f"milestone index {index} out of range (0..{max(0, len(spans) - 1)})")

    st, en = spans[index]
    first_line = lines[st]
    if re.match(r"^[ \t]*-\s*\{", first_line):
        lines[st] = _mutate_flow_milestone(first_line, updates)
    else:
        item_indent = len(re.match(r"^([ \t]*)", first_line).group(1))
        field_indent = " " * (item_indent + 2)
        chunk = list(lines[st:en])
        for key, val in updates.items():
            key_re = re.compile(rf"^[ \t]+{re.escape(key)}\s*:")
            match_i = next((i for i, ln in enumerate(chunk) if key_re.match(ln)), None)
            if val is None:
                if match_i is not None:
                    chunk.pop(match_i)
            elif match_i is not None:
                chunk[match_i] = f"{field_indent}{key}: {val}\n"
            else:
                chunk.append(f"{field_indent}{key}: {val}\n")
        lines[st:en] = chunk

    _atomic_write(target, "".join(lines))
    _refresh_horizon_if_present(vault)
    return read_pursuit_detail(vault, norm_rel)


def _refresh_horizon_if_present(vault: Path) -> None:
    horizon_file = Path(vault).resolve() / ".understory" / "horizon.json"
    if horizon_file.is_file():
        try:
            pursuit_horizon.write_horizon_json(Path(vault).resolve(), datetime.date.today())
        except Exception:
            pass


def settle_milestone(
    vault: Path,
    rel_path: str,
    index: int,
    *,
    done: bool = True,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    return _update_milestone_field(
        vault,
        rel_path,
        int(index),
        {"done": "true" if done else "false"},
        expected_sha=expected_sha,
    )


def note_milestone(
    vault: Path,
    rel_path: str,
    index: int,
    note: str,
    *,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    clean = " ".join(str(note or "").splitlines()).strip()
    val = _yaml_quote(clean) if clean else None
    return _update_milestone_field(
        vault,
        rel_path,
        int(index),
        {"note": val},
        expected_sha=expected_sha,
    )


def delete_milestone(
    vault: Path,
    rel_path: str,
    index: int,
    *,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    target, norm_rel = _resolve_pursuit_path(vault, rel_path)
    text, sha = _read_raw(target)
    _check_sha(sha, expected_sha, norm_rel)
    lines, fm_start, fm_end = _split_frontmatter_lines(text)
    key_idx, _, spans = _find_milestones_block(lines, fm_start, fm_end)
    if key_idx is None or index < 0 or index >= len(spans):
        raise ValueError(f"milestone index {index} out of range")

    st, en = spans[index]
    del lines[st:en]
    if len(spans) == 1:
        lines[key_idx] = "milestones: []\n"

    _atomic_write(target, "".join(lines))
    _refresh_horizon_if_present(vault)
    return read_pursuit_detail(vault, norm_rel)


def add_milestone(
    vault: Path,
    rel_path: str,
    date_iso: str,
    event: str,
    *,
    note: str = "",
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    d_clean = str(date_iso or "").strip()
    if not _ISO_DATE_RE.fullmatch(d_clean):
        raise ValueError(f"date must be YYYY-MM-DD; got {date_iso!r}")
    datetime.date.fromisoformat(d_clean)
    ev_clean = " ".join(str(event or "").splitlines()).strip()
    if not ev_clean:
        raise ValueError("milestone event cannot be empty")
    note_clean = " ".join(str(note or "").splitlines()).strip()

    target, norm_rel = _resolve_pursuit_path(vault, rel_path)
    text, sha = _read_raw(target)
    _check_sha(sha, expected_sha, norm_rel)
    lines, fm_start, fm_end = _split_frontmatter_lines(text)
    key_idx, block_end, spans = _find_milestones_block(lines, fm_start, fm_end)

    entry = [
        f"  - date: {d_clean}\n",
        f"    event: {_yaml_quote(ev_clean)}\n",
        "    done: false\n",
    ]
    if note_clean:
        entry.append(f"    note: {_yaml_quote(note_clean)}\n")

    if key_idx is None:
        lines[fm_end:fm_end] = ["milestones:\n", *entry]
    else:
        if not spans and re.match(r"^milestones\s*:\s*\[\s*\]", lines[key_idx]):
            lines[key_idx] = "milestones:\n"
            lines[key_idx + 1 : key_idx + 1] = entry
        else:
            lines[block_end:block_end] = entry

    _atomic_write(target, "".join(lines))
    _refresh_horizon_if_present(vault)
    return read_pursuit_detail(vault, norm_rel)


def toggle_task(
    vault: Path,
    rel_path: str,
    line_no: int,
    *,
    done: Optional[bool] = None,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    target, norm_rel = _resolve_pursuit_path(vault, rel_path)
    text, sha = _read_raw(target)
    _check_sha(sha, expected_sha, norm_rel)
    lines, _, fm_end = _split_frontmatter_lines(text)
    tasks = _parse_body_tasks(lines, fm_end + 1)
    if not any(t["line_no"] == int(line_no) for t in tasks):
        raise ValueError(f"line {line_no} is not a markdown task outside a code fence")

    idx = int(line_no) - 1
    raw = lines[idx]
    nl = "\n" if raw.endswith("\n") else ""
    mt = _TASK_RE.match(raw.rstrip("\r\n"))
    if not mt:
        raise ValueError(f"line {line_no} is not a valid task line")
    cur_done = mt.group(2).lower() == "x"
    next_done = (not cur_done) if done is None else bool(done)
    mark = "x" if next_done else " "
    lines[idx] = f"{mt.group(1)}{mark}{mt.group(3)}{mt.group(4)}{nl}"

    _atomic_write(target, "".join(lines))
    return read_pursuit_detail(vault, norm_rel)


def add_task(
    vault: Path,
    rel_path: str,
    task_text: str,
    *,
    expected_sha: Optional[str] = None,
) -> Dict[str, Any]:
    clean = " ".join(str(task_text or "").splitlines()).strip()
    if not clean:
        raise ValueError("task text cannot be empty")
    target, norm_rel = _resolve_pursuit_path(vault, rel_path)
    text, sha = _read_raw(target)
    _check_sha(sha, expected_sha, norm_rel)
    lines, _, fm_end = _split_frontmatter_lines(text)
    tasks = _parse_body_tasks(lines, fm_end + 1)

    if tasks:
        insert_at = tasks[-1]["line_no"]  # 1-based line_no -> inserts immediately after last task
        if insert_at - 1 < len(lines) and not lines[insert_at - 1].endswith("\n"):
            lines[insert_at - 1] += "\n"
        lines.insert(insert_at, f"- [ ] {clean}\n")
    else:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines.append("\n## Tasks\n\n")
        lines.append(f"- [ ] {clean}\n")

    _atomic_write(target, "".join(lines))
    return read_pursuit_detail(vault, norm_rel)
