#!/usr/bin/env python3
"""
lint —— L3 Conflict Detection & Linting Engine.

Deep module consolidating knowledge conflict detection, ledger reconciliation,
escalation, retention pruning, auto-fix repairs, and markdown dashboard rendering.

Detects 5 classes of offline issues and persists to .understory/conflicts.json:
  1. expired_claim       (temporal milestones vs current date)
  2. orphan_page         (valuable note with principles but no links)
  3. dead_link           (wikilinks to non-existent notes, auto-fixable)
  4. duplicate_principle (near-duplicate principles across documents)
  5. inconsistent_term   (inconsistent casing/naming heuristics)

Public seam:
  Issue, LintSummary, LintReport, lint_vault(vault_path, auto_fix, single_doc)
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import logging
import re
import sqlite3
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable, Optional, Sequence, Union

import graphify_common as gc
import pursuit_horizon
import vault_root

# ───────────────────────────────────────────
# Constants & Enums
# ───────────────────────────────────────────

INCREMENTAL_TYPES = ("expired_claim",)

SEV_ORDER = ["low", "medium", "high"]
ESCALATE_AFTER_DETECTIONS = 3
ESCALATE_AFTER_DAYS = 7
RESOLVED_RETENTION_DAYS = 30

REASON_DOC_GONE = "Auto-resolved: Source document no longer exists"
REASON_PRINCIPLE_GONE = "Auto-resolved: Source principle deleted"
REASON_NOT_REDETECTED = "Auto-resolved: No longer detected in latest scan"

HISTORY_HINTS = (
    "history", "archive", "archived", "retrospective", "review", "past", "deprecated"
)

COMMITMENT_KEYWORDS = (
    "plan", "target", "goal", "deadline", "milestone", "due",
    "release", "deliver", "launch", "expected", "complete", "schedule",
)

RECORD_HINTS = (
    "generated at", "created at", "updated at", "exported at", "data coverage",
    "sampled period", "recorded on", "compiled on",
)

RELATED_HEADER = "## Related Files"
LEGACY_RELATED_HEADER = "## Related Files (Legacy)"

WIKILINK_RE = re.compile(r"(?<!!)\[\[([^\]\|]+)(?:\|[^\]]*)?\]\]")

ATTACHMENT_EXTENSIONS = frozenset({
    ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp",
    ".canvas", ".mp3", ".wav", ".m4a", ".mp4", ".mov",
    ".zip", ".tar", ".gz", ".csv", ".tsv", ".html", ".ipynb",
})

TYPE_LABEL = {
    "expired_claim": "Expired Plan / Claim",
    "orphan_page": "Orphan Page",
    "dead_link": "Broken Link",
    "duplicate_principle": "Duplicate Principle",
    "inconsistent_term": "Inconsistent Terminology",
    "pursuit_metadata": "Pursuit Metadata",
    "er_entity_missing_in_db": "ER Entity Missing",
    "er_entity_out_of_sync": "ER Entity Out of Sync",
    "er_entity_schema_violation": "ER Entity Schema Violation",
    "er_relation_schema_violation": "ER Relation Schema Violation",
}


# ───────────────────────────────────────────
# Public Interface & Data Models
# ───────────────────────────────────────────

@dataclass(frozen=True)
class Issue:
    id: str
    type: str  # "expired_claim" | "orphan_page" | "dead_link" | "duplicate_principle" | "inconsistent_term"
    severity: str  # "low" | "medium" | "high"
    status: str = "open"  # "open" | "resolved" | "ignored"
    doc: Optional[str] = None
    doc_a: Optional[str] = None
    doc_b: Optional[str] = None
    description: str = ""
    suggestion: str = ""
    auto_fixed: bool = False
    detected_count: int = 1
    first_detected: Optional[str] = None
    last_detected: Optional[str] = None
    resolved_at: Optional[str] = None
    resolution: Optional[str] = None

    # Auxiliary domain metadata preserved across serialization
    subtype: Optional[str] = None
    content: Optional[str] = None
    principle_id: Optional[int] = None
    principle_a_id: Optional[int] = None
    principle_b_id: Optional[int] = None
    link_text: Optional[str] = None
    target_exists: Optional[bool] = None
    term: Optional[str] = None
    variants: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, d: dict) -> "Issue":
        variants = d.get("variants")
        if isinstance(variants, (list, tuple)):
            variants_tuple = tuple(variants)
        else:
            variants_tuple = ()

        return cls(
            id=d["id"],
            type=d.get("type", "unknown"),
            severity=d.get("severity", "low"),
            status=d.get("status", "open"),
            doc=d.get("doc"),
            doc_a=d.get("doc_a"),
            doc_b=d.get("doc_b"),
            description=d.get("description", ""),
            suggestion=d.get("suggestion", ""),
            auto_fixed=bool(d.get("auto_fixed", False)),
            detected_count=int(d.get("detected_count", 1)),
            first_detected=d.get("first_detected"),
            last_detected=d.get("last_detected"),
            resolved_at=d.get("resolved_at"),
            resolution=d.get("resolution"),
            subtype=d.get("subtype"),
            content=d.get("content"),
            principle_id=d.get("principle_id"),
            principle_a_id=d.get("principle_a_id"),
            principle_b_id=d.get("principle_b_id"),
            link_text=d.get("link_text"),
            target_exists=d.get("target_exists"),
            term=d.get("term"),
            variants=variants_tuple,
        )

    def to_dict(self) -> dict:
        d = asdict(self)
        if self.variants:
            d["variants"] = list(self.variants)
        else:
            d.pop("variants", None)
        return {k: v for k, v in d.items() if v is not None}

    def __getitem__(self, key: str):
        return getattr(self, key)

    def get(self, key: str, default=None):
        return getattr(self, key, default)


@dataclass(frozen=True)
class LintSummary:
    high: int
    medium: int
    low: int
    resolved: int
    ignored: int
    auto_fixed: int
    open_total: int
    total: int

    def to_dict(self) -> dict:
        return asdict(self)

    def __getitem__(self, key: str):
        return getattr(self, key)

    def get(self, key: str, default=None):
        return getattr(self, key, default)


@dataclass(frozen=True)
class LintReport:
    scan_id: str
    scan_time: str
    vault_path: str
    total_docs_scanned: int
    total_principles_scanned: int
    summary: LintSummary
    issues: list[Issue]
    dashboard_path: Optional[Path] = None
    status: str = "ok"

    def to_dict(self) -> dict:
        d = {
            "status": self.status,
            "scan_id": self.scan_id,
            "scan_time": self.scan_time,
            "vault_path": self.vault_path,
            "total_docs_scanned": self.total_docs_scanned,
            "total_principles_scanned": self.total_principles_scanned,
            "summary": self.summary.to_dict(),
            "issues": [i.to_dict() for i in self.issues],
        }
        if self.dashboard_path is not None:
            d["dashboard_path"] = str(self.dashboard_path)
        return d

    def __getitem__(self, key: str):
        return self.to_dict()[key]

    def __contains__(self, key: object) -> bool:
        return key in self.to_dict()

    def get(self, key: str, default=None):
        return self.to_dict().get(key, default)


# ───────────────────────────────────────────
# Scope & Vault State Values
# ───────────────────────────────────────────

@dataclass(frozen=True)
class ScanScope:
    """What a scan actually inspected. None indicates unconstrained (full) scope."""
    docs: Optional[frozenset[str]] = None
    types: Optional[frozenset[str]] = None

    @classmethod
    def full(cls) -> "ScanScope":
        return cls(None, None)

    @classmethod
    def incremental(cls, doc: str, types: Iterable[str]) -> "ScanScope":
        return cls(frozenset({doc}), frozenset(types))

    def with_types(self, extra: Iterable[str]) -> "ScanScope":
        if self.types is None:
            return self
        return ScanScope(self.docs, self.types | frozenset(extra))

    def covers(self, issue: Issue | dict) -> bool:
        itype = issue.get("type") if isinstance(issue, dict) else issue.type
        if self.types is not None and itype not in self.types:
            return False
        if self.docs is not None and not (_issue_docs(issue) & self.docs):
            return False
        return True


@dataclass(frozen=True)
class VaultState:
    """What exists in the vault at scan time. Used to retire issues for deleted entities."""
    docs: Optional[frozenset[str]] = None
    principle_ids: frozenset[int] = frozenset()

    def lost_document(self, issue: Issue | dict) -> bool:
        if self.docs is None:
            return False
        docs = _issue_docs(issue)
        return bool(docs) and any(d not in self.docs for d in docs)

    def lost_principle(self, issue: Issue | dict) -> bool:
        pids = _issue_principle_ids(issue)
        return bool(pids) and not pids.issubset(self.principle_ids)


def _issue_docs(issue: Issue | dict) -> set[str]:
    if isinstance(issue, dict):
        return {d for d in (issue.get("doc_a"), issue.get("doc_b"), issue.get("doc")) if d}
    return {d for d in (issue.doc_a, issue.doc_b, issue.doc) if d}


def _issue_principle_ids(issue: Issue | dict) -> set[int]:
    if isinstance(issue, dict):
        ids = {issue.get("principle_id"), issue.get("principle_a_id"), issue.get("principle_b_id")}
    else:
        ids = {issue.principle_id, issue.principle_a_id, issue.principle_b_id}
    return {pid for pid in ids if pid is not None}


# ───────────────────────────────────────────
# Internal Helpers
# ───────────────────────────────────────────

def _today() -> date:
    return datetime.now().date()


def _sig(*parts) -> str:
    return hashlib.sha256("||".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:12]


def _escalated(severity: str) -> str:
    index = SEV_ORDER.index(severity) if severity in SEV_ORDER else 0
    return SEV_ORDER[min(index + 1, len(SEV_ORDER) - 1)]


def _is_commitment(content: str) -> bool:
    if any(r in content for r in RECORD_HINTS):
        return False
    return any(kw in content for kw in COMMITMENT_KEYWORDS)


def _expired_subtype(content: str) -> str:
    low = content.lower()
    if "deadline" in low or "due" in low:
        return "deadline"
    if "plan" in low or "target" in low or "milestone" in low:
        return "plan"
    return "plan"


def _expired_suggestion(subtype: str, months: int) -> str:
    if subtype == "deadline":
        return f"Deadline passed ~{months} month(s) ago; please verify completion or reschedule."
    if subtype == "data":
        return f"Data validity window expired ~{months} month(s) ago; please check if refresh is needed."
    return f"Plan target date passed ~{months} month(s) ago; please update progress or target."


def _link_target(raw: str) -> str:
    t = raw.strip().rstrip("\\")
    t = t.split("#", 1)[0].split("^", 1)[0].strip().rstrip("\\")
    if "/" in t:
        t = t.rsplit("/", 1)[-1].strip()
    if t.lower().endswith(".md"):
        t = t[:-3]
    return t.rstrip("\\")


def _scan_vault_links(vault_path: Path):
    all_stems = {f.stem for f in vault_path.rglob("*.md") if f.is_file()}
    ignored = {".understory", ".obsidian", ".trash", ".git", "node_modules", ".superpowers", ".claude", ".sdd"}
    for f in vault_path.rglob("*"):
        if f.is_file() and not any(part in ignored or part.startswith(".") for part in f.parts):
            if f.suffix != ".md":
                all_stems.add(f.name)
                all_stems.add(f.stem)
                all_stems.add(str(f.relative_to(vault_path)).replace("\\", "/"))
    referenced = set()
    file_info = []
    for f in gc.list_vault_markdown(vault_path):
        rel = str(f.relative_to(vault_path)).replace("\\", "/")
        try:
            text = f.read_text(encoding="utf-8")
        except Exception:
            text = ""
        # Ignore fenced code blocks so code snippets/templates are not parsed as wikilinks
        clean_text = re.sub(r"```[\s\S]*?```", "", text)
        raw_links = WIKILINK_RE.findall(clean_text)
        links = [_link_target(lk) for lk in raw_links]
        for lk in links:
            if lk:
                referenced.add(lk)
        file_info.append({"rel": rel, "stem": f.stem, "path": f,
                          "text": text, "links": links})
    return file_info, all_stems, referenced


def _repair_broken_links(text: str, dead_titles: set[str], all_stems: set[str]) -> str:
    """Removes broken wikilinks from text or repairs casing."""
    lower_map = {s.lower(): s for s in all_stems}

    def repl(m):
        raw_target = m.group(1).strip()
        title = _link_target(raw_target)
        ext = Path(title).suffix.lower()
        if ext in ATTACHMENT_EXTENSIONS or title in all_stems or raw_target in all_stems:
            return m.group(0)
        if title in dead_titles:
            fix = lower_map.get(title.lower())
            if fix:
                return f"[[{fix}]]"
            return ""
        return m.group(0)

    out = WIKILINK_RE.sub(repl, text)
    out = re.sub(r"(\|\s*){2,}", "| ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out


# ───────────────────────────────────────────
# Internal Detectors
# ───────────────────────────────────────────

def _detect_expired_claims(principles: list[dict], today: Optional[date] = None) -> list[Issue]:
    today = today or _today()
    issues: list[Issue] = []
    for p in principles:
        if p.get("type") not in ("claim", "decision"):
            continue
        doc_path = p.get("doc_path", "")
        doc_title = p.get("doc_title") or ""
        if any(h in doc_path.lower() or h in doc_title.lower() for h in HISTORY_HINTS):
            continue
        content = p.get("content", "")
        if not _is_commitment(content):
            continue
        markers = gc.extract_time_markers(content)
        for mk in markers:
            dl = gc.marker_deadline(mk)
            if dl and dl < today:
                months = (today.year - dl.year) * 12 + (today.month - dl.month)
                if months < 1:
                    continue
                subtype = _expired_subtype(content)
                issues.append(Issue(
                    id="C-" + _sig("expired", p["id"], mk["raw"]),
                    type="expired_claim",
                    subtype=subtype,
                    severity="high" if subtype in ("plan", "deadline") else "low",
                    status="open",
                    doc=doc_path,
                    principle_id=p["id"],
                    content=content,
                    description=f"Time marker \"{mk['raw']}\" expired ~{months} month(s) ago",
                    suggestion=_expired_suggestion(subtype, months),
                ))
                break
    return issues


def _detect_orphans_and_deadlinks(
    vault_path: Path,
    principle_docs: set[str],
    auto_fix: bool,
    logger: logging.Logger,
) -> tuple[list[Issue], list[Issue], int]:
    file_info, all_stems, referenced = _scan_vault_links(vault_path)
    orphans: list[Issue] = []
    dead: list[Issue] = []
    fixed = 0

    for fi in file_info:
        rel, stem, text, links = fi["rel"], fi["stem"], fi["text"], fi["links"]
        has_related = RELATED_HEADER in text
        has_out = len(links) > 0
        is_referenced = stem in referenced
        has_principle = rel in principle_docs

        try:
            age_h = (datetime.now().timestamp() - fi["path"].stat().st_mtime) / 3600
        except OSError:
            age_h = 999

        if has_principle and not has_out and not has_related and not is_referenced and age_h > 24:
            orphans.append(Issue(
                id="C-" + _sig("orphan", rel),
                type="orphan_page",
                subtype="valuable",
                severity="medium",
                status="open",
                doc=rel,
                description="Note has extracted principles but zero incoming or outgoing links (isolated).",
                suggestion="Consider linking relevant concept notes or running vault:ops graph analysis.",
            ))

        dead_in_doc = [lk for lk in links if lk and lk not in all_stems]
        if dead_in_doc:
            doc_was_fixed = False
            if auto_fix:
                new_text = _repair_broken_links(text, set(dead_in_doc), all_stems)
                if new_text != text:
                    try:
                        gc.atomic_write_text(fi["path"], new_text)
                        fixed += 1
                        doc_was_fixed = True
                    except OSError:
                        pass

            for lk in sorted(set(dead_in_doc)):
                dead.append(Issue(
                    id="C-" + _sig("dead", rel, lk),
                    type="dead_link",
                    subtype="internal",
                    severity="medium",
                    status="open",
                    doc=rel,
                    link_text=f"[[{lk}]]",
                    target_exists=False,
                    description=f"Note contains broken wikilink pointing to non-existent document [[{lk}]].",
                    suggestion="Create the missing note or remove broken wikilink.",
                    auto_fixed=doc_was_fixed,
                ))

    logger.info(f"orphans={len(orphans)} dead_links={len(dead)} fixed={fixed}")
    return orphans, dead, fixed


def _detect_duplicate_principles(principles: list[dict]) -> list[Issue]:
    issues: list[Issue] = []
    ps = [p for p in principles if p.get("type") in ("principle", "claim")]
    pairwise_cap = 1500
    if len(ps) > pairwise_cap:
        ps = sorted(ps, key=lambda p: p.get("confidence", 0), reverse=True)[:pairwise_cap]
    n = len(ps)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = ps[i], ps[j]
            if a.get("doc_path") == b.get("doc_path"):
                continue
            ratio = difflib.SequenceMatcher(None, a.get("content", ""), b.get("content", "")).ratio()
            if ratio >= 0.88:
                subtype = "exact" if ratio >= 0.98 else "partial"
                issues.append(Issue(
                    id="C-" + _sig("dup", min(a["id"], b["id"]), max(a["id"], b["id"])),
                    type="duplicate_principle",
                    subtype=subtype,
                    severity="low",
                    status="open",
                    doc_a=a.get("doc_path"),
                    doc_b=b.get("doc_path"),
                    principle_a_id=a["id"],
                    principle_b_id=b["id"],
                    description=f"Principle duplicated across multiple notes (similarity {ratio:.2f}).",
                    suggestion="Consider consolidating into a single authoritative note.",
                ))
    return issues[:40]


def _detect_inconsistent_terms(principles: list[dict]) -> list[Issue]:
    issues: list[Issue] = []
    term_variants: dict[str, dict[str, list[str]]] = {}
    for p in principles:
        content = p.get("content", "")
        doc_path = p.get("doc_path", "")
        for term in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", content):
            key = term.lower()
            term_variants.setdefault(key, {}).setdefault(term, []).append(doc_path)
    for key, variants in sorted(term_variants.items()):
        if len(variants) >= 2 and sum(len(v) for v in variants.values()) >= 3:
            forms = sorted(variants.keys())
            issues.append(Issue(
                id="C-" + _sig("term", key),
                type="inconsistent_term",
                subtype="case",
                severity="low",
                status="open",
                term=key,
                variants=tuple(forms),
                description=f"Inconsistent term usage for \"{key}\": {', '.join(forms)}",
                suggestion="Standardize naming and casing.",
            ))
    return issues[:20]


# ───────────────────────────────────────────
# Ledger Reconciliation & Lifecycle
# ───────────────────────────────────────────

def _detect_pursuit_metadata(vault_path: Path) -> list[Issue]:
    """Unknown/legacy status, non-ISO or missing dates, and milestones filed twice.

    Reads the one horizon collector, so lint and the horizon cannot disagree.
    """
    collected = pursuit_horizon.collect(vault_path, date.today())
    issues: list[Issue] = []
    for problem in collected["problems"]:
        kind = problem["kind"]
        issues.append(Issue(
            id="C-" + _sig("pursuit", kind, problem["file"], problem["field"], problem["value"]),
            type="pursuit_metadata",
            subtype=kind,
            severity="low" if kind in ("legacy-status", "missing-status") else "medium",
            status="open",
            doc=problem["file"],
            content=f"{problem['field']}: {problem['value']}"[:200],
            description=problem["message"],
            suggestion="Fix the frontmatter; the horizon does not guess.",
        ))
    return issues


def _first_seen(issue: Issue, now: str) -> Issue:
    return replace(
        issue,
        status="open",
        first_detected=now,
        last_detected=now,
        detected_count=1,
        resolved_at=None,
        resolution=None,
    )


def _carry_forward(new: Issue, old: Issue, now: str, today: date) -> Issue:
    old_status = old.status
    status = "ignored" if old_status == "ignored" else "open"
    first_detected = old.first_detected or now
    detected_count = old.detected_count + 1
    last_detected = now

    if old_status == "resolved":
        resolved_at = None
        resolution = None
    else:
        resolved_at = old.resolved_at
        resolution = old.resolution

    severity = new.severity
    if status == "ignored":
        severity = old.severity
    else:
        try:
            first = datetime.fromisoformat(first_detected).date()
            days = (today - first).days
        except (ValueError, TypeError):
            days = 0
        if detected_count >= ESCALATE_AFTER_DETECTIONS and days > ESCALATE_AFTER_DAYS:
            severity = _escalated(new.severity)

    return replace(
        new,
        status=status,
        severity=severity,
        first_detected=first_detected,
        last_detected=last_detected,
        detected_count=detected_count,
        resolved_at=resolved_at,
        resolution=resolution,
    )


def _resolve(issue: Issue, now: str, reason: str) -> Issue:
    return replace(
        issue,
        status="resolved",
        resolved_at=issue.resolved_at or now,
        resolution=issue.resolution or reason,
    )


def _record(
    existing: Iterable[Issue | dict],
    detected: Iterable[Issue | dict],
    scope: ScanScope,
    state: VaultState,
    now: str,
    today: Optional[date] = None,
) -> list[Issue]:
    """Reconcile detected issues against standing ledger history."""
    today = today or _today()
    old_issues = [Issue.from_dict(i) if isinstance(i, dict) else i for i in existing]
    new_issues = [Issue.from_dict(i) if isinstance(i, dict) else i for i in detected]

    old_by_id = {i.id: i for i in old_issues}
    detected_by_id = {i.id: i for i in new_issues}
    merged: dict[str, Issue] = {}

    for iid, issue in detected_by_id.items():
        old = old_by_id.get(iid)
        merged[iid] = _carry_forward(issue, old, now, today) if old else _first_seen(issue, now)

    for iid, old in old_by_id.items():
        if iid in merged:
            continue

        if old.status in ("ignored", "resolved"):
            if old.status == "resolved" and not old.resolution:
                if state.lost_document(old):
                    old = replace(old, resolution=REASON_DOC_GONE)
                elif state.lost_principle(old):
                    old = replace(old, resolution=REASON_PRINCIPLE_GONE)
            merged[iid] = old
            continue

        if state.lost_document(old):
            merged[iid] = _resolve(old, now, REASON_DOC_GONE)
        elif state.lost_principle(old):
            merged[iid] = _resolve(old, now, REASON_PRINCIPLE_GONE)
        elif not scope.covers(old):
            merged[iid] = old
        else:
            merged[iid] = _resolve(old, now, REASON_NOT_REDETECTED)

    return list(merged.values())


def _prune_issues(
    issues: list[Issue],
    today: Optional[date] = None,
    max_age_days: int = RESOLVED_RETENTION_DAYS,
) -> list[Issue]:
    anchor = datetime.now().astimezone().replace(microsecond=0)
    if today is not None:
        anchor = datetime(today.year, today.month, today.day).astimezone()
    cutoff = (anchor - timedelta(days=max_age_days)).isoformat()
    return [
        i for i in issues
        if i.status != "resolved" or (i.resolved_at or "") >= cutoff
    ]


def _build_summary(issues: list[Issue]) -> LintSummary:
    open_issues = [i for i in issues if i.status == "open"]
    return LintSummary(
        high=sum(1 for i in open_issues if i.severity == "high"),
        medium=sum(1 for i in open_issues if i.severity == "medium"),
        low=sum(1 for i in open_issues if i.severity == "low"),
        resolved=sum(1 for i in issues if i.status == "resolved"),
        ignored=sum(1 for i in issues if i.status == "ignored"),
        auto_fixed=sum(1 for i in issues if i.auto_fixed),
        total=len(issues),
        open_total=len(open_issues),
    )


# ───────────────────────────────────────────
# Markdown Board Rendering
# ───────────────────────────────────────────

def _board_doc(d: Optional[str]) -> str:
    return d.split("/")[-1].replace(".md", "") if d else "-"


def _render_conflict_board(report: LintReport | dict, vault_path: Path) -> Path:
    gdir = gc.get_graphify_dir(vault_path)
    if isinstance(report, LintReport):
        issues = [i for i in report.issues if i.status == "open"]
        summary = report.summary
        resolved_count = summary.resolved
        auto_fixed_count = summary.auto_fixed
    else:
        raw_issues = report.get("issues", [])
        issues = [Issue.from_dict(i) if isinstance(i, dict) else i for i in raw_issues if i.get("status") == "open"]
        s = report.get("summary", {})
        resolved_count = s.get("resolved", 0)
        auto_fixed_count = s.get("auto_fixed", 0)

    high = [i for i in issues if i.severity == "high"]
    medium = [i for i in issues if i.severity == "medium"]
    low = [i for i in issues if i.severity == "low"]

    lines = [
        "# Understory Conflict Dashboard",
        "",
        f"> Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
        f"Active Conflicts ({len(issues)} total): 🔴 {len(high)} · 🟡 {len(medium)} · 🟢 {len(low)} | "
        f"Auto-resolved: {resolved_count} | Dead links fixed: {auto_fixed_count}",
        "",
        "---",
        "",
    ]

    def render_group(title: str, group: list[Issue]):
        lines.append(f"## {title} ({len(group)} issues)")
        lines.append("")
        if not group:
            lines.append("*(None)*")
            lines.append("")
            return
        bytype: dict[str, list[Issue]] = {}
        for i in group:
            bytype.setdefault(i.type, []).append(i)
        for t, items in sorted(bytype.items()):
            lines.append(f"### {TYPE_LABEL.get(t, t)} ({len(items)})")
            lines.append("")
            for i in items:
                if t == "duplicate_principle":
                    head = f"`{_board_doc(i.doc_a)}` ↔ `{_board_doc(i.doc_b)}`"
                elif t == "inconsistent_term":
                    head = f"Term \"{i.term or ''}\": {', '.join(i.variants)}"
                else:
                    head = f"`{_board_doc(i.doc)}`"
                    if i.link_text:
                        head += f" → {i.link_text}"
                fixed = " (Auto-Fixed)" if i.auto_fixed else ""
                lines.append(f"- [ ] **[{i.id}]** {head}{fixed}")
                if i.content:
                    lines.append(f"  - Content: {i.content[:80]}")
                if i.description:
                    lines.append(f"  - Detail: {i.description}")
                if i.suggestion:
                    lines.append(f"  - Suggestion: {i.suggestion}")
            lines.append("")

    render_group("🔴 High", high)
    render_group("🟡 Medium", medium)
    render_group("🟢 Low", low)
    lines.append("---")
    lines.append("*This dashboard is automatically generated by Understory. Manual edits will be overwritten.*")

    board_path = gdir / "conflicts.md"
    gc.atomic_write_text(board_path, "\n".join(lines) + "\n")
    return board_path


# Backward compatibility seam
generate_conflict_board = _render_conflict_board
record = _record


# ───────────────────────────────────────────
# Store Reads
# ───────────────────────────────────────────

def _load_principles(db_path: Path) -> list[dict]:
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, doc_path, doc_title, type, content, confidence, scope, updated_at "
            "FROM principles WHERE deleted_at IS NULL"
        )
        return [{"id": r[0], "doc_path": r[1], "doc_title": r[2], "type": r[3],
                 "content": r[4], "confidence": r[5] or 0, "scope": r[6] or "local",
                 "updated_at": r[7]} for r in cur.fetchall()]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def _vault_doc_paths(vault_path: Path) -> set[str]:
    return {str(p.relative_to(vault_path)).replace("\\", "/")
            for p in gc.list_vault_markdown(vault_path)}


def _load_existing(conflicts_path: Path) -> list[Issue]:
    if not conflicts_path.exists():
        return []
    try:
        raw = json.loads(conflicts_path.read_text(encoding="utf-8")).get("issues", [])
        return [Issue.from_dict(i) for i in raw]
    except (json.JSONDecodeError, OSError, KeyError):
        return []


# ───────────────────────────────────────────
# Main Seam
# ───────────────────────────────────────────

def lint_vault(
    vault_path: Union[str, Path],
    auto_fix: bool = False,
    single_doc: Optional[str] = None,
) -> LintReport:
    """Execute complete conflict linting pipeline and persist report and dashboard."""
    vault_path = Path(vault_path).resolve()
    logger = gc.setup_logger("lint", vault_path)
    gdir = gc.get_graphify_dir(vault_path)
    db_path = gc.get_principles_db(vault_path)
    now = gc.now_iso()

    all_principles = _load_principles(db_path)
    vault_docs = _vault_doc_paths(vault_path)
    stale = sorted({p["doc_path"] for p in all_principles} - vault_docs)
    principles = [p for p in all_principles if p["doc_path"] in vault_docs]
    if stale:
        logger.info("ignored stale principles from missing docs: count=%s examples=%s",
                    len(stale), stale[:5])

    state = VaultState(docs=frozenset(vault_docs),
                       principle_ids=frozenset(p["id"] for p in principles))
    principle_docs = {p["doc_path"] for p in principles}
    fixed = 0

    if single_doc:
        rel = str(single_doc).replace("\\", "/")
        scoped = [p for p in principles if p["doc_path"] == rel]
        detected = _detect_expired_claims(scoped)
        scope = ScanScope.incremental(rel, INCREMENTAL_TYPES)
        logger.info(f"incremental lint for {rel}: {len(detected)} issues")
    else:
        orphans, dead, fixed = _detect_orphans_and_deadlinks(
            vault_path, principle_docs, auto_fix, logger)
        detected = (
            _detect_expired_claims(principles)
            + orphans
            + dead
            + _detect_duplicate_principles(principles)
            + _detect_inconsistent_terms(principles)
            + _detect_pursuit_metadata(vault_path)
        )
        scope = ScanScope.full()

    existing = _load_existing(gdir / "conflicts.json")
    reconciled = _record(existing, detected, scope, state, now)
    pruned = _prune_issues(reconciled)
    summary = _build_summary(pruned)

    scan_id = "lint-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    report = LintReport(
        scan_id=scan_id,
        scan_time=now,
        vault_path=str(vault_path).replace("\\", "/"),
        total_docs_scanned=len(vault_docs) if not single_doc else 1,
        total_principles_scanned=len(principles),
        summary=summary,
        issues=pruned,
    )

    out_dict = report.to_dict()
    gc.atomic_write_text(gdir / "conflicts.json",
                         json.dumps(out_dict, ensure_ascii=False, indent=2))
    try:
        dashboard_path = _render_conflict_board(report, vault_path)
        report = replace(report, dashboard_path=dashboard_path)
    except Exception as e:
        logger.error(f"conflict board failed: {e}")

    gc.rotate_logs(vault_path)
    logger.info(f"lint done: {summary} (auto_fixed={fixed})")
    return report


def main():
    parser = argparse.ArgumentParser(description="Lint vault for knowledge conflicts")
    parser.add_argument("--vault", help="Vault root path")
    parser.add_argument("--fix", action="store_true", help="Auto-clean broken wikilinks")
    parser.add_argument("--doc", help="Incremental lint for a single document")
    args = parser.parse_args()
    vault = vault_root.require(args.vault)
    report = lint_vault(vault, auto_fix=args.fix, single_doc=args.doc)
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
