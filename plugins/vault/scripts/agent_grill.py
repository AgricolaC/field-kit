"""
agent_grill.py —— SOTA Interactive CLI Socratic Drill & Inoculation Engine.
Powered by cannibalized FSRS-5 and .understory/srs.sqlite.

Modes:
- Default: Reviews due cards according to FSRS-5 scheduling.
- --sync: Syncs markdown notes from vault into .understory/srs.sqlite.
- --stats: Displays memory health, due cards, leeches, and average stability.
- --random / --quick: Practice drill across cards regardless of due date.
- --deck DECK: Filter by specific subdeck (e.g., Math-ML, Neuro-Bio).
- --leeches [MIN_LAPSES]: Review cards with repeated lapses (leeches) from .understory/srs.sqlite.
"""

import os
import sys

if __name__ == "__main__":
    import modern_python
    modern_python.ensure(__file__)

import time
import random
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Any

# Path resolving
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import vault_root
from srs.db import SpacedRepetitionStore, State

VAULT_ROOT = vault_root.require(fallback_to_global=True)


def save_triage_flag(
    card: Dict[str, Any],
    notes: str = "",
    vault_path: Optional[Path] = None,
    lapses: Optional[int] = None,
):
    root = vault_path or VAULT_ROOT
    queue_file = root / ".understory" / "leech_triage_queue.json"
    queue_file.parent.mkdir(parents=True, exist_ok=True)
    import json
    import tempfile

    data = []
    if queue_file.exists():
        now_ts = int(time.time())
        try:
            raw_content = queue_file.read_text(encoding="utf-8")
            parsed = json.loads(raw_content)
            if isinstance(parsed, list):
                data = parsed
            else:
                corrupt_backup = queue_file.parent / f"leech_triage_queue.json.corrupt.{now_ts}"
                os.replace(queue_file, corrupt_backup)
                data = []
        except Exception:
            corrupt_backup = queue_file.parent / f"leech_triage_queue.json.corrupt.{now_ts}"
            os.replace(queue_file, corrupt_backup)
            data = []

    card_id = card.get("card_id")
    data = [item for item in data if isinstance(item, dict) and item.get("card_id") != card_id]
    if lapses is not None:
        lapse_count = lapses
    else:
        card_lapses = card.get("lapses", 0)
        lapse_count = card_lapses if card_lapses >= 3 else card_lapses + 1

    data.append({
        "card_id": card_id,
        "doc_path": card.get("doc_path"),
        "question": card.get("question"),
        "answer": card.get("answer"),
        "lapses": lapse_count,
        "flagged_at": int(time.time()),
        "user_notes": notes,
    })

    json_bytes = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
    temp_dir = queue_file.parent
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile("wb", dir=temp_dir, delete=False, prefix="leech_triage_", suffix=".tmp") as tmp:
            tmp.write(json_bytes)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp_path = Path(tmp.name)
        os.replace(tmp_path, queue_file)
    except Exception:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()
        raise

    print(f"📥 [✓] Queued for Antigravity Socratic triage: .understory/leech_triage_queue.json")


def run_fsrs_review(
    cards: List[Dict[str, Any]],
    store: SpacedRepetitionStore,
    max_count: int = 10,
    is_practice: bool = False,
    vault_path: Optional[Path] = None
):
    if not cards:
        print("\n🎉 Zero cards due today! Your memory stability is solid.")
        print("To do a random practice drill anyway, run: python3 90_Meta/scripts/agent_grill.py --random\n")
        return

    sample_size = min(max_count, len(cards))
    review_queue = cards[:sample_size]

    mode_str = "PRACTICE DRILL" if is_practice else "FSRS SCHEDULED REVIEW"
    print("\n" + "="*65)
    print(f"🔥 AGENT GRILL: {mode_str} ({sample_size} Cards)")
    print("="*65)
    print("Rule: Recall the invariant from memory in <5s before revealing.\n")

    passed = 0
    start_total_time = time.time()

    for i, c in enumerate(review_queue, 1):
        source_title = Path(c["doc_path"]).stem if "doc_path" in c else c.get("source_title", "Vault")
        status_suffix = " [SUSPENDED]" if (c.get("state") == State.SUSPENDED.value or c.get("state") == -1) else ""
        print(f"\n[{i}/{sample_size}] Deck: {c['deck']} | Concept: {source_title}{status_suffix}")
        print(f"❓ {c['question']}")

        q_start = time.time()
        input("\n[Press Enter to reveal answer] ")
        latency = time.time() - q_start
        latency_ms = int(latency * 1000)

        print(f"💡 {c['answer']}")
        print(f"⏱️  Recall Latency: {latency:.2f}s (Target: <5.0s)")

        while True:
            choice = input("\nGrade [1=Again (Fail), 2=Good (Pass), q=Quit]: ").strip().lower()
            if choice in ("1", "a", "again", "fail"):
                rating_val = 1
                break
            elif choice in ("2", "g", "good", "pass"):
                rating_val = 3  # Rating.GOOD in FSRS
                passed += 1
                break
            elif choice in ("q", "quit"):
                print("\n[Review session ended early.]")
                return

        # Record review in .understory/srs.sqlite
        if not is_practice and "card_id" in c:
            update_res = store.record_review(c["card_id"], rating_val, latency_ms)
            s_days = update_res["new_stability"]
            d_val = update_res["new_difficulty"]
            interval = update_res["scheduled_days"]
            lapses = update_res.get("lapses", 0)
            print(f"📊 [FSRS-5 Update] S: {s_days:.1f}d | D: {d_val:.1f} | Next Due: in {interval} day(s)")

            # In-line Leech Detection & Socratic Triage Trigger
            if rating_val == 1 and lapses >= 3:
                store.suspend_card(c["card_id"])
                save_triage_flag(c, notes="Auto-suspended: 3+ lapses", vault_path=vault_path, lapses=lapses)
                print("⚠️  [Leech Auto-Suspended] Concept lapsed 3+ times. Queued for asynchronous triage.")

    total_duration = time.time() - start_total_time
    score_pct = (passed / sample_size) * 100

    print("\n" + "="*65)
    print(f"🏁 Session Complete in {total_duration:.1f}s")
    print(f"Score: {passed}/{sample_size} ({score_pct:.0f}%)")
    if score_pct == 100:
        print("⚡ Inoculated! All reviewed memory traces active.")
    elif score_pct >= 80:
        print("✓ Solid retention. Lapsed cards scheduled for rapid re-testing.")
    else:
        print("⚠️ Significant retrieval decay detected. Re-test soon.")
    print("="*65 + "\n")


def run_leeches_drill(store: SpacedRepetitionStore, min_lapses: int = 2, deck: Optional[str] = None, count: int = 10):
    leeches = store.get_leeches(min_lapses=min_lapses, deck=deck, limit=count)
    if not leeches:
        print(f"\n🎉 Zero leeches detected in .understory/srs.sqlite (Tier 1 threshold: lapses >= {min_lapses})!")
        print("Your mental representations have low failure rates.\n")
        return

    print("\n" + "="*65)
    print(f"🛡️  TIER 1 LEECH INSPECTION: {len(leeches)} Concept(s) (Lapses >= {min_lapses})")
    print("="*65)
    print("Early inspection threshold (Tier 1: lapses >= 2; Tier 2: lapses >= 3 triggers critical Socratic triage).")
    print("These cards have repeated memory lapses. Focus on breaking them into atomic invariants.\n")

    for i, c in enumerate(leeches, 1):
        source_title = Path(c["doc_path"]).stem if "doc_path" in c else "Vault"
        status_suffix = " [SUSPENDED]" if (c.get("state") == State.SUSPENDED.value or c.get("state") == -1) else ""
        print(f"[{i}/{len(leeches)}] Lapses: {c['lapses']} | S: {c['stability']:.1f}d | D: {c['difficulty']:.1f} | Concept: {source_title}{status_suffix}")
        print(f"❓ {c['question']}")
        input("\n[Press Enter to reveal answer] ")
        print(f"💡 {c['answer']}\n")
        if c.get("state") == State.SUSPENDED.value or c.get("state") == -1:
            choice = input("Card is suspended. Unsuspend now? [y/N]: ").strip().lower()
            if choice in ("y", "yes", "u"):
                store.unsuspend_card(c["card_id"])
                print(f"✓ Card {c['card_id']} unsuspended.")
        print("-" * 65)

    print(f"\n[✓] Leech inspection complete ({len(leeches)} reviewed).")
    print("Tip: If a card repeatedly fails, split it into two simpler atomic cards.\n")


def print_stats(store: SpacedRepetitionStore):
    stats = store.get_memory_stats()
    print("\n" + "="*60)
    print("📊 VAULT SPACED REPETITION ENGINE STATS (.understory/srs.sqlite)")
    print("="*60)
    print(f"• Total Active Cards:                  {stats['total_cards']}")
    print(f"• Cards Due Today:                     {stats['due_today']}")
    print(f"• Total Logged Reviews:                {stats['total_reviews']}")
    print(f"• Tier 1 Leeches (Lapses>=2, Inspect): {stats['leeches']}")
    print(f"• Mean Stability (Days):               {stats['avg_stability_days']}d")
    print(f"• Mean Difficulty (1-10):              {stats['avg_difficulty']}")
    print("\nDecks:")
    for d in stats["decks"]:
        print(f"  - {d['deck']:<25} Total: {d['total']:<4} Due: {d['due']}")
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="FSRS-5 Socratic CLI Drill & Operational Engine.")
    parser.add_argument("--sync", action="store_true", help="Sync markdown notes into .understory/srs.sqlite.")
    parser.add_argument("--stats", action="store_true", help="Display memory health and deck stats.")
    parser.add_argument("--random", action="store_true", help="Run random practice drill without due updates.")
    parser.add_argument("--count", type=int, default=10, help="Number of cards to review (default: 10).")
    parser.add_argument("--deck", type=str, help="Filter by subdeck substring (e.g., Math-ML, Neuro-Bio).")
    parser.add_argument("--leeches", action="store_true", help="Review high-lapse cards (leeches) from .understory/srs.sqlite.")
    parser.add_argument("--min-lapses", type=int, default=2, help="Minimum lapses to consider a card a leech (default: 2).")
    parser.add_argument("--unsuspend", type=str, help="Unsuspend a specific card ID.")
    parser.add_argument("--unsuspend-all", action="store_true", help="Unsuspend all suspended cards.")
    parser.add_argument("--dashboard", action="store_true", help="Launch interactive Rich terminal dashboard with LaTeX scratchpad.")
    parser.add_argument("--vault", type=str, help="Path to Obsidian vault root (auto-detected if omitted).")
    args = parser.parse_args()

    vault_path = vault_root.require(explicit=args.vault, fallback_to_global=True)
    store = SpacedRepetitionStore(vault_root=vault_path)
    store.init_db()

    if args.dashboard:
        from dashboard import main as run_dashboard
        run_dashboard()
        return

    if args.unsuspend:
        if store.unsuspend_card(args.unsuspend):
            print(f"✓ Card {args.unsuspend} unsuspended.")
        else:
            print(f"✗ Card {args.unsuspend} not found.")
        return

    if args.unsuspend_all:
        suspended = store.get_suspended_cards()
        for sc in suspended:
            store.unsuspend_card(sc["card_id"])
        print(f"✓ Unsuspended {len(suspended)} card(s).")
        return

    if args.sync:
        store.sync_all_vault()
        return

    if args.stats:
        print_stats(store=store)
        return

    if args.leeches:
        run_leeches_drill(min_lapses=args.min_lapses, deck=args.deck, count=args.count, store=store)
        return

    # Check for due cards in .understory/srs.sqlite
    if args.random:
        all_cards = store.get_random_cards(limit=args.count, deck=args.deck)
        if not all_cards:
            store.sync_all_vault()
            all_cards = store.get_random_cards(limit=args.count, deck=args.deck)
        run_fsrs_review(all_cards, max_count=args.count, is_practice=True, store=store, vault_path=vault_path)
    else:
        due_cards = store.get_due_cards(deck=args.deck, limit=args.count)
        if not due_cards:
            # Sync check first in case new cards were added
            store.sync_all_vault()
            due_cards = store.get_due_cards(deck=args.deck, limit=args.count)
        run_fsrs_review(due_cards, max_count=args.count, is_practice=False, store=store, vault_path=vault_path)


if __name__ == "__main__":
    main()
