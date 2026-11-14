#!/bin/sh
# stamp.sh <directory> -- stamp a project from field-kit, then exit.
#
# Runs standalone:
#   Local:  bin/stamp.sh [new] <directory>
#   Remote: curl -fsSL https://raw.githubusercontent.com/AgricolaC/field-kit/main/bin/stamp.sh | sh -s -- [new] <directory>
#
# Delegates to plugins/factory/stamp (the canonical stamp engine).
# It copies. It does not compose, and it does not remember. Nothing is written
# back here afterwards: no list of what was stamped, no version, no sync.
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd -P || true)
if [ -n "$here" ] && [ -f "$here/../plugins/factory/stamp" ]; then
	exec "$here/../plugins/factory/stamp" "$@"
elif [ -n "$here" ] && [ -f "$here/plugins/factory/stamp" ]; then
	exec "$here/plugins/factory/stamp" "$@"
fi

# Remote mode: stream and unpack archive without cloning the full repo
tmp=$(mktemp -d 2>/dev/null || mktemp -d -t "field-kit-stamp")
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT HUP INT TERM

curl -fsSL "${FIELD_KIT_ARCHIVE_URL:-https://github.com/AgricolaC/field-kit/archive/refs/heads/main.tar.gz}" | tar -xz -C "$tmp"
engine=$(find "$tmp" -type f -path "*/plugins/factory/stamp" | head -n 1)
if [ -z "$engine" ] || [ ! -f "$engine" ]; then
	echo "field-kit: failed to extract stamp engine from remote archive" >&2
	exit 1
fi
chmod +x "$engine"
"$engine" "$@"
