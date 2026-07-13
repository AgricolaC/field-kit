#!/usr/bin/env bash
# check-plugins.sh — does plugin REALITY match plugin INTENT?
#
# Plugin state has two sources of truth and they diverge silently in BOTH directions:
#
#   INTENT   ~/.claude/settings.json         enabledPlugins / extraKnownMarketplaces
#   REALITY  ~/.claude/plugins/installed_plugins.json + known_marketplaces.json
#
# settings.json only DECLARES. Nothing materializes it. So you get two failure shapes:
#   - enabled-but-not-installed  -> the flag points at a plugin the runtime never heard of,
#                                   and not one skill loads. No restart fixes it. (2026-07-13)
#   - flipped-underneath-you     -> a plugin silently goes false and you never notice.
#
# Both cost a debugging session. This costs five seconds. Run it whenever something feels off.
set -uo pipefail
# Lives at repo root (scripts/), NOT inside a plugin. It reads settings.snapshot.json, which is a
# repo artifact — a plugin copied into the cache has no snapshot above it, and this used to climb
# ../.. out of forge/scripts/ into the cache and die on a file that was never the installer's.
cd "$(dirname "$0")/.." || exit 1

python3 - "$PWD/settings.snapshot.json" <<'PY'
import json, os, sys

home = os.path.expanduser("~")
def load(p, default=None):
    try:
        with open(p) as f: return json.load(f)
    except Exception:
        if default is None: print(f"  !! cannot read {p}"); sys.exit(2)
        return default

snapshot  = load(sys.argv[1])
settings  = load(f"{home}/.claude/settings.json")
installed = load(f"{home}/.claude/plugins/installed_plugins.json", {}).get("plugins", {})
markets   = load(f"{home}/.claude/plugins/known_marketplaces.json", {})

intent   = settings.get("enabledPlugins", {})
declared = snapshot.get("enabledPlugins", {})
problems = 0

# 1. Has INTENT drifted from the plan? (the "flipped underneath you" case)
for name, want in declared.items():
    got = intent.get(name)
    if got is None:
        print(f"  DRIFT  {name}: absent from settings.json (plan says {want})"); problems += 1
    elif got != want:
        print(f"  DRIFT  {name}: settings.json says {got}, plan says {want}"); problems += 1

# 2. Has REALITY drifted from intent? (the "enabled but never installed" case — the big one)
for name, on in intent.items():
    if on and name not in installed:
        print(f"  BROKEN {name}: enabled but NOT INSTALLED — zero skills will load.")
        mk = name.split("@")[-1]
        print(f"         fix: claude plugin install {name}"
              + ("" if mk in markets else f"   (and first: claude plugin marketplace add <path-to-{mk}>)"))
        problems += 1

# 3. Are the marketplaces we depend on actually registered?
for mk in snapshot.get("extraKnownMarketplaces", {}):
    if mk not in markets:
        print(f"  BROKEN marketplace '{mk}' declared but not registered with the runtime.")
        problems += 1

print("  OK — runtime reality matches declared intent." if not problems
      else f"\n  {problems} problem(s). Intent and reality have diverged.")
sys.exit(1 if problems else 0)
PY
