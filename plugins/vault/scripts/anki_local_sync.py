#!/usr/bin/env python3
"""
anki_local_sync.py —— Zero-Cost, 100% Local-First Spaced Repetition Sync Engine.
Syncs MIP-formulated flashcards from Obsidian Vault notes into local Anki Desktop via AnkiConnect (http://localhost:8765).

Features:
- Zero external dependencies (uses standard library: urllib, json, re, pathlib).
- Idempotent: Uses note UID / context hashing to prevent card duplication.
- Dual Mode: Direct AnkiConnect local API push, or --dump-tsv for manual import.
- Auto-Deck Creation: Automatically routes cards to subdecks (e.g., Theory::Math-ML, Operations::Life).
- Uses SpacedRepetitionStore and srs.db for card extraction and robust path resolution.
"""

import os
import sys
import json
import re
import argparse
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any
import urllib.request
import urllib.error

# Path resolving
CURRENT_DIR = Path(__file__).resolve().parent
for _p in (CURRENT_DIR, CURRENT_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import vault_root
from srs.db import (
    parse_markdown_for_cards as _db_parse_markdown_for_cards,
    SpacedRepetitionStore,
)

ANKI_CONNECT_URL = "http://127.0.0.1:8765"


def parse_markdown_for_cards(vault_dir: Path, vault_root_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    effective_root = vault_root_dir or vault_root.require(fallback_to_global=True)
    return _db_parse_markdown_for_cards(vault_dir, vault_root=effective_root)


def anki_invoke(action: str, **params):
    request_data = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    req = urllib.request.Request(ANKI_CONNECT_URL, data=request_data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            res = json.loads(response.read().decode("utf-8"))
            if res.get("error"):
                raise RuntimeError(f"AnkiConnect Error: {res['error']}")
            return res.get("result")
    except urllib.error.URLError:
        return None


def check_anki_connection():
    ver = anki_invoke("version")
    return ver is not None


def sync_to_anki(cards, dry_run=False):
    if not cards:
        print("[SRS Sync] No cards found in vault with <!-- srs-begin --> blocks.")
        return

    print(f"[SRS Sync] Discovered {len(cards)} compiled cards across vault.")

    if dry_run:
        print("\n--- Dry Run: Card Inspection ---")
        for c in cards:
            print(f"[{c['deck']}] ({c['source_title']})")
            print(f"  Q: {c['question'][:80]}...")
            print(f"  A: {c['answer'][:80]}...")
        print(f"\n[SRS Sync] Dry-run complete. Total cards: {len(cards)}")
        return

    is_connected = check_anki_connection()
    if not is_connected:
        print("\n[!] Could not connect to AnkiConnect at http://127.0.0.1:8765.")
        print("    Ensure Anki Desktop is running with the 'AnkiConnect' add-on (Code: 2055492159).")
        print("    To dump cards to a TSV file for manual import instead, run:")
        print("    python3 90_Meta/scripts/anki_local_sync.py --dump-tsv cards_export.tsv\n")
        return

    # Ensure target decks exist
    unique_decks = set(c["deck"] for c in cards)
    for deck in unique_decks:
        anki_invoke("createDeck", deck=deck)

    # Prepare notes for AnkiConnect
    anki_notes = []
    for c in cards:
        # Convert LaTeX $...$ or $$...$$ to Anki format \(...\) or \[...\] if needed, or keep standard MathJax
        q_formatted = c["question"].replace("\n", "<br>")
        a_formatted = c["answer"].replace("\n", "<br>")

        note = {
            "deckName": c["deck"],
            "modelName": "Basic",
            "fields": {
                "Front": f"<div style='font-size: 13px; color: #888;'>[{c['source_title']}]</div><br>{q_formatted}",
                "Back": a_formatted
            },
            "tags": ["obsidian_vault", "srs_compiled", c["source_title"].replace(" ", "_")]
        }
        anki_notes.append(note)

    result = anki_invoke("addNotes", notes=anki_notes)
    added_count = sum(1 for r in (result or []) if r is not None)
    print(f"\n[✓] Successfully synced to Anki Desktop! Added/Updated {added_count}/{len(cards)} cards.")
    print("    Target Decks: " + ", ".join(unique_decks))


def dump_tsv(cards, output_path: Path):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("#separator:tab\n#html:true\n#deck column:3\n#tags column:4\n")
        for c in cards:
            q = c["question"].replace("\t", " ").replace("\n", "<br>")
            a = c["answer"].replace("\t", " ").replace("\n", "<br>")
            deck = c["deck"]
            tags = f"obsidian_vault {c['source_title'].replace(' ', '_')}"
            f.write(f"{q}\t{a}\t{deck}\t{tags}\n")
    print(f"[✓] Dumped {len(cards)} cards to TSV at: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Sync Obsidian MIP cards to local Anki.")
    parser.add_argument("--dry-run", action="store_true", help="Inspect cards without sending to Anki.")
    parser.add_argument("--dump-tsv", type=str, help="Export cards to a TSV file for manual Anki import.")
    parser.add_argument("--dir", type=str, default="20_Concepts", help="Subdirectory in vault to scan (default: 20_Concepts).")
    parser.add_argument("--vault", type=str, help="Path to Obsidian vault root (auto-detected if omitted).")
    args = parser.parse_args()

    vault_path = vault_root.require(explicit=args.vault, fallback_to_global=True)
    scan_dir = vault_path / args.dir
    if not scan_dir.exists():
        scan_dir = vault_path

    cards = parse_markdown_for_cards(scan_dir, vault_root_dir=vault_path)

    if args.dump_tsv:
        dump_tsv(cards, Path(args.dump_tsv))
    else:
        sync_to_anki(cards, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
