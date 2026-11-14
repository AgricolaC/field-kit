"""study/agenda.py —— Resolve intent, checkpoints, and weights from markdown."""

from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import frontmatter
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Agenda, Checkpoint, Item

__all__ = [
    "NoteIndex",
    "build_note_index",
    "find_pursuits",
    "checkpoint_horizon",
    "load_checkpoints",
    "load_weekly_weights",
    "load_tilt",
    "load_agenda",
    "effective_weight",
    "item_in_scope",
    "find_interests",
    "load_interest_checkpoints",
    "load_daily_intent",
]


class NoteIndex:
    """Index of markdown files and directories in the vault for resolving covers."""

    def __init__(self, file_paths: Set[str], dir_paths: Set[str]) -> None:
        self.file_paths = file_paths
        self.dir_paths = dir_paths

    def resolve(self, entry: str) -> Optional[str]:
        """Resolve a wikilink or path to a vault-relative path."""
        s = entry.strip()
        if s.startswith("[[") and s.endswith("]]"):
            s = s[2:-2].strip()
        if "|" in s:
            s = s.split("|", 1)[0].strip()
        if "#" in s:
            s = s.split("#", 1)[0].strip()

        # 1. Exact file path (with or without .md)
        if s in self.file_paths:
            return s
        if (s + ".md") in self.file_paths:
            return s + ".md"

        # 2. Exact folder path (trailing / stripped)
        folder = s.rstrip("/")
        if folder in self.dir_paths:
            return folder

        # 3. Case-insensitive stem match (lexicographically smallest path on ties)
        target_stem = folder[:-3] if folder.lower().endswith(".md") else folder
        target_lower = target_stem.lower()
        matches = [p for p in self.file_paths if Path(p).stem.lower() == target_lower]
        if matches:
            return sorted(matches)[0]

        return None


def build_note_index(vault_root: Path) -> NoteIndex:
    """Walk the vault skipping dot-directories and index files and dirs."""
    file_paths: Set[str] = set()
    dir_paths: Set[str] = set()

    for root, dirnames, filenames in os.walk(vault_root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for d in dirnames:
            rel_dir = Path(root, d).relative_to(vault_root).as_posix()
            dir_paths.add(rel_dir)
        for f in filenames:
            if f.startswith("."):
                continue
            if f.endswith(".md"):
                rel_file = Path(root, f).relative_to(vault_root).as_posix()
                file_paths.add(rel_file)

    return NoteIndex(file_paths, dir_paths)


def _parse_date(val: Any) -> Optional[datetime.date]:
    """Parse a date from date, datetime, or string."""
    if isinstance(val, datetime.date):
        if isinstance(val, datetime.datetime):
            return val.date()
        return val
    if isinstance(val, str):
        s = val.strip().strip('"').strip("'")
        try:
            return datetime.date.fromisoformat(s[:10])
        except (ValueError, TypeError):
            pass
    return None


def find_pursuits(vault_root: Path) -> List[Dict[str, Any]]:
    """Find active PURSUIT.md files, returning sorted metadata dicts."""
    pursuits: List[Dict[str, Any]] = []

    for root, dirnames, filenames in os.walk(vault_root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        if "PURSUIT.md" in filenames:
            path = Path(root, "PURSUIT.md")
            hdr = frontmatter.parse_note_header(path, max_bytes=None)
            fm = hdr.frontmatter or {}
            if fm.get("type") != "pursuit":
                continue
            status = str(fm.get("status", "")).strip().lower()
            if status in {"archived", "done", "completed", "retired", "stable"}:
                continue

            folder_rel = path.parent.relative_to(vault_root).as_posix()
            folder_name = path.parent.name
            pursuit_id = str(fm.get("pursuit-id") or folder_name)

            aliases = fm.get("aliases", [])
            if isinstance(aliases, str):
                aliases = [aliases]

            keys = {pursuit_id.lower(), folder_name.lower()}
            if isinstance(aliases, (list, tuple)):
                for a in aliases:
                    keys.add(str(a).strip().lower())

            pursuits.append({
                "pursuit_id": pursuit_id,
                "path": path.relative_to(vault_root).as_posix(),
                "folder": folder_rel,
                "frontmatter": fm,
                "keys": keys,
            })

    pursuits.sort(key=lambda p: p["path"])
    return pursuits


INTERESTS_DIR = Path("50_Personal") / "Interests"
INACTIVE = {"archived", "done", "completed", "retired", "stable", "dormant"}


def find_interests(vault_root: Path) -> List[Dict[str, Any]]:
    """Interest hubs (`type: interest`) under 50_Personal/Interests, sorted by path."""
    base = Path(vault_root) / INTERESTS_DIR
    hubs: List[Dict[str, Any]] = []
    if not base.is_dir():
        return hubs
    for path in sorted(base.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(vault_root).parts):
            continue
        fm = frontmatter.parse_note_header(path, max_bytes=None).frontmatter or {}
        if fm.get("type") != "interest":
            continue
        if str(fm.get("status", "active")).strip().lower() in INACTIVE:
            continue
        interest_id = str(fm.get("interest-id") or path.stem)
        aliases = fm.get("aliases", [])
        if isinstance(aliases, str):
            aliases = [aliases]
        keys = {interest_id.lower(), path.stem.lower()}
        keys.update(str(a).strip().lower() for a in aliases if isinstance(aliases, (list, tuple)))
        hubs.append({
            "pursuit_id": interest_id,
            "path": path.relative_to(vault_root).as_posix(),
            "folder": path.parent.relative_to(vault_root).as_posix(),
            "frontmatter": fm,
            "keys": keys,
            "sector": "love",
        })
    return hubs


def load_interest_checkpoints(
    vault_root: Path,
    ref_date: datetime.date,
    index: NoteIndex,
    params: StudyParams = DEFAULT_PARAMS,
) -> Tuple[Tuple[Checkpoint, ...], Tuple[str, ...]]:
    """One rolling checkpoint per interest hub: no deadline, so its horizon is
    always the evergreen horizon from today. Hubs with empty covers add nothing."""
    checkpoints: List[Checkpoint] = []
    warnings: List[str] = []
    horizon = ref_date + datetime.timedelta(days=int(params.evergreen_horizon_days))
    for hub in find_interests(vault_root):
        raw = hub["frontmatter"].get("covers", [])
        if isinstance(raw, str):
            raw = [raw]
        covers: List[str] = []
        for entry in raw if isinstance(raw, (list, tuple)) else []:
            resolved = index.resolve(str(entry))
            if resolved is None:
                warnings.append(f"{hub['path']}: cannot resolve covers entry {entry!r}")
            else:
                covers.append(resolved)
        if not covers:
            continue
        checkpoints.append(Checkpoint(
            pursuit_id=hub["pursuit_id"],
            pursuit_path=hub["path"],
            event=f"{hub['pursuit_id']} interest",
            start=horizon,
            end=None,
            covers=tuple(covers),
            weight=float(hub["frontmatter"].get("study-weight", 1.0)),
            implicit=True,
            sector="love",
        ))
    return tuple(checkpoints), tuple(warnings)


def load_daily_intent(vault_root: Path, ref_date: datetime.date) -> Dict[str, Any]:
    """`study-budget` (minutes) and `study-output` from today's daily note."""
    path = Path(vault_root) / "40_Journal" / f"{ref_date.isoformat()}.md"
    if not path.is_file():
        return {"budget": None, "output": None}
    fm = frontmatter.parse_note_header(path, max_bytes=None).frontmatter or {}
    budget = fm.get("study-budget")
    try:
        budget = float(budget) if budget not in (None, "") else None
    except (TypeError, ValueError):
        budget = None
    if budget is not None and budget <= 0:
        budget = None
    output = fm.get("study-output")
    output = str(output).strip() if output not in (None, "") else None
    return {"budget": budget, "output": output}


def checkpoint_horizon(cp: Checkpoint, today: datetime.date) -> Optional[datetime.date]:
    """Return the active horizon date for today, or None if passed."""
    if today <= cp.start:
        return cp.start
    if cp.end is not None and today <= cp.end:
        return cp.end
    return None


def load_checkpoints(
    vault_root: Path,
    ref_date: datetime.date,
    index: Optional[NoteIndex] = None,
) -> Tuple[Tuple[Checkpoint, ...], Tuple[str, ...]]:
    """Load and resolve active checkpoints for all pursuits."""
    if index is None:
        index = build_note_index(vault_root)

    pursuits = find_pursuits(vault_root)
    checkpoints: List[Checkpoint] = []
    warnings: List[str] = []
    folders = [p["folder"] for p in pursuits]

    for p in pursuits:
        path = p["path"]
        folder = p["folder"]
        fm = p["frontmatter"]
        pid = p["pursuit_id"]
        study_weight = float(fm.get("study-weight", 1.0))
        # A parent pursuit (PoliTO over its courses) would count every child
        # item twice through its folder; it studies only what it declares.
        has_child = any(f.startswith(folder + "/") for f in folders)
        default_scope = () if has_child else (folder,)

        # Implicit checkpoint from target-date
        target_raw = fm.get("target-date")
        target_date = _parse_date(target_raw)
        if target_date is not None:
            p_covers_raw = fm.get("covers", [])
            if isinstance(p_covers_raw, str):
                p_covers_raw = [p_covers_raw]
            resolved_p_covers: List[str] = []
            if isinstance(p_covers_raw, (list, tuple)):
                for c in p_covers_raw:
                    r = index.resolve(str(c))
                    if r is not None:
                        resolved_p_covers.append(r)
                    else:
                        warnings.append(f"{path}: cannot resolve covers entry {c!r}")
            cp = Checkpoint(
                pursuit_id=pid,
                pursuit_path=path,
                event=f"{pid} target",
                start=target_date,
                end=None,
                covers=default_scope + tuple(resolved_p_covers),
                weight=study_weight,
                implicit=True,
            )
            if checkpoint_horizon(cp, ref_date) is None:
                warnings.append(f"{path}: checkpoint {cp.event!r} has passed")
            else:
                checkpoints.append(cp)

        # Milestones
        milestones = fm.get("milestones", [])
        if isinstance(milestones, list):
            for m in milestones:
                if not isinstance(m, dict):
                    continue
                if m.get("done") or str(m.get("status", "")).strip().lower() in {"done", "completed"}:
                    continue
                if "covers" not in m:
                    continue
                m_covers_raw = m["covers"]
                if isinstance(m_covers_raw, str):
                    m_covers_raw = [m_covers_raw]
                elif not isinstance(m_covers_raw, (list, tuple)):
                    continue

                m_start = _parse_date(m.get("date"))
                if m_start is None:
                    continue
                m_end = _parse_date(m.get("until"))
                event = str(m.get("event", m.get("name", "milestone")))
                m_weight = float(m.get("weight", 1.0)) * study_weight

                resolved_m: List[str] = []
                for c in m_covers_raw:
                    r = index.resolve(str(c))
                    if r is not None:
                        resolved_m.append(r)
                    else:
                        warnings.append(f"{path}: cannot resolve covers entry {c!r}")

                cp = Checkpoint(
                    pursuit_id=pid,
                    pursuit_path=path,
                    event=event,
                    start=m_start,
                    end=m_end,
                    covers=tuple(resolved_m),
                    weight=m_weight,
                    implicit=False,
                )
                if checkpoint_horizon(cp, ref_date) is None:
                    warnings.append(f"{path}: checkpoint {event!r} has passed")
                else:
                    checkpoints.append(cp)

    checkpoints.sort(key=lambda cp: (cp.start, cp.pursuit_id, cp.event))
    return tuple(checkpoints), tuple(warnings)


def load_weekly_weights(
    vault_root: Path,
    ref_date: datetime.date,
    pursuits: Sequence[Dict[str, Any]],
) -> Tuple[Dict[str, float], Tuple[str, ...]]:
    """Load pursuit multipliers from the weekly cockpit note."""
    journal_dir = vault_root / "40_Journal"
    if not journal_dir.is_dir():
        return {}, ()

    candidates: List[Tuple[datetime.date, str, Dict[str, Any]]] = []

    for root, dirnames, filenames in os.walk(journal_dir):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for f in filenames:
            if f.startswith(".") or not f.endswith(".md"):
                continue
            fpath = Path(root, f)
            hdr = frontmatter.parse_note_header(fpath, max_bytes=None)
            fm = hdr.frontmatter or {}
            if fm.get("type") == "weekly-cockpit":
                d_start = _parse_date(fm.get("date-start"))
                d_end = _parse_date(fm.get("date-end"))
                if d_start and d_end and d_start <= ref_date <= d_end:
                    rel = fpath.relative_to(vault_root).as_posix()
                    candidates.append((d_start, rel, fm))

    if not candidates:
        return {}, ()

    # Latest date-start, then smallest path
    candidates.sort(key=lambda x: (-x[0].toordinal(), x[1]))
    _, note_rel, chosen_fm = candidates[0]

    raw_weights = chosen_fm.get("study-weights", {})
    if not isinstance(raw_weights, dict):
        return {}, ()

    key_to_pid: Dict[str, str] = {}
    for p in pursuits:
        pid = p["pursuit_id"]
        for k in p["keys"]:
            key_to_pid[k.lower()] = pid

    weights: Dict[str, float] = {}
    warnings: List[str] = []

    for raw_k, w in raw_weights.items():
        k_lower = str(raw_k).strip().lower()
        if k_lower in key_to_pid:
            weights[key_to_pid[k_lower]] = float(w)
        else:
            warnings.append(f"{note_rel}: unknown pursuit in study-weights: {raw_k!r}")

    return weights, tuple(warnings)


def load_tilt(
    vault_root: Path,
    ref_date: datetime.date,
    pursuits: Sequence[Dict[str, Any]],
    params: StudyParams = DEFAULT_PARAMS,
) -> Tuple[Dict[str, float], Tuple[str, ...]]:
    """Load pursuit multipliers from the daily note frontmatter study-tilt."""
    daily_path = vault_root / "40_Journal" / f"{ref_date.isoformat()}.md"
    if not daily_path.is_file():
        return {}, ()

    hdr = frontmatter.parse_note_header(daily_path, max_bytes=None)
    fm = hdr.frontmatter or {}
    tilt_val = fm.get("study-tilt")
    if tilt_val is None:
        return {}, ()

    rel_path = f"40_Journal/{ref_date.isoformat()}.md"

    key_to_pid: Dict[str, str] = {}
    for p in pursuits:
        pid = p["pursuit_id"]
        for k in p["keys"]:
            key_to_pid[k.lower()] = pid

    tilt: Dict[str, float] = {}
    warnings: List[str] = []

    if isinstance(tilt_val, str):
        targets = [tilt_val]
    elif isinstance(tilt_val, list):
        targets = tilt_val
    else:
        targets = None

    if targets is not None:
        for t in targets:
            k_lower = str(t).strip().lower()
            if k_lower in key_to_pid:
                tilt[key_to_pid[k_lower]] = params.tilt_factor
            else:
                warnings.append(f"{rel_path}: unknown pursuit in study-tilt: {t!r}")
    elif isinstance(tilt_val, dict):
        for k, mult in tilt_val.items():
            k_lower = str(k).strip().lower()
            if k_lower in key_to_pid:
                tilt[key_to_pid[k_lower]] = float(mult)
            else:
                warnings.append(f"{rel_path}: unknown pursuit in study-tilt: {k!r}")

    return tilt, tuple(warnings)


def load_agenda(
    vault_root: Path,
    ref_date: datetime.date,
    params: StudyParams = DEFAULT_PARAMS,
) -> Agenda:
    """Assemble the full agenda with checkpoints, weekly weights, and tilt."""
    index = build_note_index(vault_root)
    pursuits = find_pursuits(vault_root) + find_interests(vault_root)
    checkpoints, cp_warnings = load_checkpoints(vault_root, ref_date, index=index)
    interest_cps, in_warnings = load_interest_checkpoints(vault_root, ref_date, index, params)
    weekly_weights, ww_warnings = load_weekly_weights(vault_root, ref_date, pursuits)
    tilt, tilt_warnings = load_tilt(vault_root, ref_date, pursuits, params=params)

    all_warnings = cp_warnings + in_warnings + ww_warnings + tilt_warnings
    return Agenda(
        ref_date=ref_date,
        checkpoints=checkpoints + interest_cps,
        weekly_weights=weekly_weights,
        tilt=tilt,
        warnings=all_warnings,
    )


def effective_weight(agenda: Agenda, cp: Checkpoint) -> float:
    """Calculate effective weight of a checkpoint under current agenda."""
    pid = cp.pursuit_id
    weekly = agenda.weekly_weights.get(pid, 1.0)
    tilt = agenda.tilt.get(pid, 1.0)
    return cp.weight * weekly * tilt


def item_in_scope(item: Item, covers: Sequence[str]) -> bool:
    """True when any cover equals item.doc_path, prefixes it with /, or is in item.concepts."""
    for c in covers:
        if c == item.doc_path or item.doc_path.startswith(c + "/") or c in item.concepts:
            return True
    return False
