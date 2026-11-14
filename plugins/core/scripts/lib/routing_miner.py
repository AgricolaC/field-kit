#!/usr/bin/env python3
"""routing_miner -- harvests routing friction events from session transcripts to draft eval cases."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = Path(__file__).resolve().parents[4]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from marketplace import Marketplace

# Redaction patterns for secrets, keys, and personal identifiers
RE_EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
RE_PRIVATE_KEY = re.compile(r'-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+ PRIVATE KEY-----')
RE_ANTHROPIC_KEY = re.compile(r'\bsk-ant-[A-Za-z0-9_\-]{10,}\b')
RE_OPENAI_KEY = re.compile(r'\bsk-[A-Za-z0-9_\-]{20,}\b')
RE_GITHUB_TOKEN = re.compile(r'\b(?:gh[pousr][_-][A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{22,})\b')
RE_AWS_KEY = re.compile(r'\bAKIA[0-9A-Z]{16}\b')
RE_BEARER = re.compile(r'(?i)\bbearer\s+[A-Za-z0-9_\-\.]{16,}\b')
RE_GENERIC_SECRET = re.compile(r'(?i)\b(api[_-]?key|secret|token|password|auth|credential)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{8,}["\']?')

# Heuristic detection patterns
RE_SLASH_COMMAND = re.compile(r'(?:^|\s)/([a-zA-Z0-9_-]+:[a-zA-Z0-9_-]+|[a-zA-Z0-9_-]+)')
RE_VERB_SKILL = re.compile(r'(?i)\b(?:use|run|try|invoke|call|switch to|apply)\s+(?:skill\s+)?([a-zA-Z0-9_-]+:[a-zA-Z0-9_-]+|[a-zA-Z0-9_-]+)\b')
RE_CORRECTION = re.compile(
    r'(?i)(?:^(?:no|nope|wrong|stop|don\'t|dont|not that|cancel|wait)\b|'
    r'\b(?:wrong skill|incorrect skill|don\'t use|dont use|not the right skill|stop using|'
    r'didn\'t ask for|did not ask for|should not use|shouldn\'t use|that\'s wrong|thats wrong|'
    r'not what i asked|not what i wanted)\b)'
)
RE_REPHRASE_PREFIX = re.compile(r'(?i)^(?:i said|again|i meant|what i asked (?:was|for)|as i said|once again)\b')

STOP_WORDS = frozenset({
    "the", "a", "an", "is", "it", "to", "in", "for", "of", "and", "or", "on",
    "this", "that", "with", "my", "you", "we", "can", "please", "i", "do", "be",
    "me", "at", "by", "from", "as", "if"
})


def redact_secrets(text: str) -> str:
    """Redact obvious secrets (API keys, tokens, emails, private keys)."""
    if not text:
        return ""
    text = RE_PRIVATE_KEY.sub("[REDACTED_PRIVATE_KEY]", text)
    text = RE_EMAIL.sub("[REDACTED_EMAIL]", text)
    text = RE_ANTHROPIC_KEY.sub("[REDACTED_TOKEN]", text)
    text = RE_OPENAI_KEY.sub("[REDACTED_TOKEN]", text)
    text = RE_GITHUB_TOKEN.sub("[REDACTED_TOKEN]", text)
    text = RE_AWS_KEY.sub("[REDACTED_KEY]", text)
    text = RE_BEARER.sub("bearer [REDACTED_TOKEN]", text)
    text = RE_GENERIC_SECRET.sub(r"\1: [REDACTED_SECRET]", text)
    return text


def truncate_prompt(text: str, max_chars: int = 300) -> str:
    """Redact secrets and truncate prompt to ~300 chars."""
    redacted = redact_secrets(text).strip()
    if len(redacted) <= max_chars:
        return redacted
    return redacted[:max_chars].rstrip() + "..."


def get_routable_skills(root: Path = ROOT_DIR) -> Dict[str, bool]:
    """Map 'plugin:skill' -> True when automatic invocation is enabled."""
    marketplace = Marketplace.discover(root)
    return {f"{skill.plugin}:{skill.name}": not skill.deferred for skill in marketplace.skills()}


def normalize_skill_name(skill_str: str, routable_skills: Dict[str, bool]) -> Optional[str]:
    """Normalize a candidate skill string to canonical 'plugin:skill'."""
    if not skill_str or not isinstance(skill_str, str):
        return None
    cleaned = skill_str.strip().lstrip("/")
    if ":" in cleaned:
        if cleaned in routable_skills:
            return cleaned
        return None
    matches = [s for s in routable_skills if s.split(":", 1)[1] == cleaned]
    if len(matches) == 1:
        return matches[0]
    return None


def extract_named_skill(text: str, routable_skills: Dict[str, bool]) -> Optional[str]:
    """Extract a skill explicitly named via slash command or directive verb."""
    if not text:
        return None
    for match in RE_SLASH_COMMAND.finditer(text):
        cand = match.group(1)
        norm = normalize_skill_name(cand, routable_skills)
        if norm:
            return norm
    for match in RE_VERB_SKILL.finditer(text):
        cand = match.group(1)
        norm = normalize_skill_name(cand, routable_skills)
        if norm:
            return norm
    return None


def token_similarity(text1: str, text2: str) -> float:
    """Compute Jaccard word similarity between two texts, ignoring stop words."""
    tokens1 = {w for w in re.findall(r'\b[a-zA-Z0-9_-]+\b', text1.lower()) if w not in STOP_WORDS}
    tokens2 = {w for w in re.findall(r'\b[a-zA-Z0-9_-]+\b', text2.lower()) if w not in STOP_WORDS}
    if not tokens1 or not tokens2:
        return 0.0
    return len(tokens1 & tokens2) / len(tokens1 | tokens2)


@dataclass
class UserEvent:
    text: str
    line_number: int
    timestamp: Optional[str]


@dataclass
class Turn:
    user: UserEvent
    skills_invoked: List[str]


@dataclass
class DraftCase:
    transcript_file: str
    line_number: int
    heuristic: str
    trigger_prompt: str
    skill_chosen: str
    skill_wanted: str
    expect: str

    @property
    def deterministic_filename(self) -> str:
        h = hashlib.sha256(f"{self.transcript_file}:{self.line_number}".encode("utf-8")).hexdigest()[:12]
        return f"draft-{h}.md"

    def to_markdown(self) -> str:
        prompt = truncate_prompt(self.trigger_prompt, max_chars=300)
        return (
            f"---\n"
            f"expect: {self.expect}\n"
            f"transcript: {self.transcript_file}\n"
            f"line: {self.line_number}\n"
            f"heuristic: {self.heuristic}\n"
            f"skill_chosen: {self.skill_chosen}\n"
            f"skill_wanted: {self.skill_wanted}\n"
            f"---\n"
            f"{prompt}\n"
        )


def extract_user_text(message: Dict[str, Any]) -> str:
    """Extract plain text prompt from user message, ignoring tool returns."""
    content = message.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return ""
        texts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
        return "\n".join(t for t in texts if t).strip()
    return ""


def parse_transcript_turns(path: Path) -> List[Turn]:
    """Parse a Claude Code JSONL transcript into sequential turns."""
    turns: List[Turn] = []
    current_user: Optional[UserEvent] = None
    current_skills: List[str] = []

    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except Exception:
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("isSidechain") is True:
                    continue

                event_type = event.get("type")
                if event_type == "user":
                    msg = event.get("message")
                    if isinstance(msg, dict):
                        user_text = extract_user_text(msg)
                        if user_text:
                            if current_user is not None:
                                turns.append(Turn(user=current_user, skills_invoked=current_skills))
                            current_user = UserEvent(
                                text=user_text,
                                line_number=line_no,
                                timestamp=event.get("timestamp"),
                            )
                            current_skills = []

                elif event_type == "assistant":
                    msg = event.get("message")
                    if isinstance(msg, dict):
                        content = msg.get("content")
                        if isinstance(content, list):
                            for b in content:
                                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                                    inp = b.get("input")
                                    if isinstance(inp, dict):
                                        skill_val = inp.get("skill")
                                        if isinstance(skill_val, str) and skill_val.strip():
                                            current_skills.append(skill_val.strip())

        if current_user is not None:
            turns.append(Turn(user=current_user, skills_invoked=current_skills))
    except OSError:
        pass

    return turns


def mine_turns(
    turns: List[Turn],
    transcript_filename: str,
    routable_skills: Dict[str, bool],
    since_date: Optional[str] = None,
) -> List[DraftCase]:
    """Detect friction events across turns and generate candidate routing drafts."""
    drafts: List[DraftCase] = []
    seen_lines: Set[int] = set()

    for idx, turn in enumerate(turns):
        if since_date and turn.user.timestamp:
            if str(turn.user.timestamp)[:10] < since_date:
                continue

        if idx + 1 >= len(turns):
            continue

        next_turn = turns[idx + 1]
        t1_text = turn.user.text.strip()
        t2_text = next_turn.user.text.strip()
        t1_line = turn.user.line_number

        if len(t1_text) < 5 or t1_line in seen_lines:
            continue

        raw_chosen = turn.skills_invoked[0] if turn.skills_invoked else "none"
        chosen_skill = normalize_skill_name(raw_chosen, routable_skills) or raw_chosen

        # Heuristic (a): user-named-skill
        # User in the next turn explicitly names a skill via slash command or directive verb
        wanted = extract_named_skill(t2_text, routable_skills)
        if wanted and wanted != chosen_skill:
            expect_val = wanted if routable_skills.get(wanted) is True else "none"
            drafts.append(DraftCase(
                transcript_file=transcript_filename,
                line_number=t1_line,
                heuristic="user-named-skill",
                trigger_prompt=t1_text,
                skill_chosen=chosen_skill,
                skill_wanted=wanted,
                expect=expect_val,
            ))
            seen_lines.add(t1_line)
            continue

        # Heuristic (b): user-correction
        # Assistant invoked a skill, but user in the next turn rejects/corrects it
        if chosen_skill != "none" and RE_CORRECTION.search(t2_text):
            alt = extract_named_skill(t2_text, routable_skills)
            skill_wanted = alt if alt else "none"
            expect_val = alt if (alt and routable_skills.get(alt) is True) else "none"
            drafts.append(DraftCase(
                transcript_file=transcript_filename,
                line_number=t1_line,
                heuristic="user-correction",
                trigger_prompt=t1_text,
                skill_chosen=chosen_skill,
                skill_wanted=skill_wanted,
                expect=expect_val,
            ))
            seen_lines.add(t1_line)
            continue

        # Heuristic (c): request-rephrase
        # Assistant invoked a skill, but user rephrases or repeats request in next turn
        if chosen_skill != "none":
            is_rephrase = False
            if RE_REPHRASE_PREFIX.search(t2_text):
                is_rephrase = True
            else:
                sim = token_similarity(t1_text, t2_text)
                if 0.55 <= sim < 1.0:
                    is_rephrase = True
            if is_rephrase:
                drafts.append(DraftCase(
                    transcript_file=transcript_filename,
                    line_number=t1_line,
                    heuristic="request-rephrase",
                    trigger_prompt=t1_text,
                    skill_chosen=chosen_skill,
                    skill_wanted="none",
                    expect="none",
                ))
                seen_lines.add(t1_line)
                continue

    return drafts


def collect_transcripts(projects_dir: Path, since_date: Optional[str] = None) -> List[Path]:
    """Find JSONL transcript files sorted newest to oldest, filtered by mtime if since_date given."""
    if not projects_dir.is_dir():
        return []
    candidates = list(projects_dir.glob("*/*.jsonl"))
    if since_date:
        try:
            since_ts = datetime.strptime(since_date, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
            # 1 day safety margin for timezone differences
            cutoff = since_ts - 86400
            candidates = [p for p in candidates if p.stat().st_mtime >= cutoff]
        except Exception:
            pass
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates


def mine_drafts(
    projects_dir: Path,
    routable_skills: Dict[str, bool],
    since_date: Optional[str] = None,
    limit: int = 50,
) -> List[DraftCase]:
    """Mine candidate drafts across projects up to the specified limit."""
    files = collect_transcripts(projects_dir, since_date)
    all_drafts: List[DraftCase] = []

    for path in files:
        if len(all_drafts) >= limit:
            break
        turns = parse_transcript_turns(path)
        drafts = mine_turns(turns, path.name, routable_skills, since_date)
        for d in drafts:
            all_drafts.append(d)
            if len(all_drafts) >= limit:
                break

    return all_drafts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    default_projects = Path.home() / ".claude" / "projects"
    default_since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    default_drafts = ROOT_DIR / "evals" / "routing" / "drafts"

    parser.add_argument("--projects-dir", type=Path, default=default_projects, help="Claude projects directory")
    parser.add_argument("--since", type=str, default=default_since, help="Only inspect transcripts on/after YYYY-MM-DD")
    parser.add_argument("--limit", type=int, default=50, help="Maximum number of drafts to harvest (default 50)")
    parser.add_argument("--dry-run", action="store_true", help="Print heuristic counts and write nothing")
    parser.add_argument("--drafts-dir", type=Path, default=default_drafts, help="Destination directory for drafts")

    args = parser.parse_args(argv)

    routable_skills = get_routable_skills(ROOT_DIR)
    drafts = mine_drafts(
        projects_dir=args.projects_dir,
        routable_skills=routable_skills,
        since_date=args.since,
        limit=args.limit,
    )

    counts: Dict[str, int] = {
        "user-named-skill": 0,
        "user-correction": 0,
        "request-rephrase": 0,
    }
    for d in drafts:
        counts[d.heuristic] = counts.get(d.heuristic, 0) + 1

    if args.dry_run:
        print("Dry run heuristic counts:")
        for h in sorted(counts):
            print(f"  {h}: {counts[h]}")
        print(f"Total: {len(drafts)}")
        return 0

    args.drafts_dir.mkdir(parents=True, exist_ok=True)
    for d in drafts:
        target = args.drafts_dir / d.deterministic_filename
        target.write_text(d.to_markdown(), encoding="utf-8")

    print(f"Mined {len(drafts)} draft(s) into {args.drafts_dir.relative_to(ROOT_DIR) if args.drafts_dir.is_relative_to(ROOT_DIR) else args.drafts_dir}:")
    for h in sorted(counts):
        print(f"  {h}: {counts[h]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
