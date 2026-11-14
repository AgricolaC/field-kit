#!/bin/sh
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
STAMP="$HERE/../stamp"

TMPDIR=$(mktemp -d 2>/dev/null || mktemp -d -t "diff-stamp-test")
cleanup() {
	[ -n "${TMPDIR:-}" ] && rm -rf "$TMPDIR"
}
trap cleanup EXIT HUP INT TERM

echo "Testing diff-stamp invalid usage..."
# 1. diff without directory should exit 2
set +e
"$STAMP" diff >/dev/null 2>&1
rc=$?
set -e
if [ "$rc" -ne 2 ]; then
	echo "Expected exit 2 for 'stamp diff' without args, got $rc" >&2
	exit 1
fi

set +e
"$STAMP" diff-stamp >/dev/null 2>&1
rc=$?
set -e
if [ "$rc" -ne 2 ]; then
	echo "Expected exit 2 for 'stamp diff-stamp' without args, got $rc" >&2
	exit 1
fi

# 2. diff with nonexistent directory should exit 2
set +e
"$STAMP" diff-stamp "$TMPDIR/nonexistent" >/dev/null 2>&1
rc=$?
set -e
if [ "$rc" -ne 2 ]; then
	echo "Expected exit 2 for nonexistent directory, got $rc" >&2
	exit 1
fi

# 3. diff with target as regular file should exit 2
REGULAR_FILE="$TMPDIR/regular-file.txt"
touch "$REGULAR_FILE"
set +e
"$STAMP" diff-stamp "$REGULAR_FILE" >/dev/null 2>&1
rc=$?
set -e
if [ "$rc" -ne 2 ]; then
	echo "Expected exit 2 for regular file target, got $rc" >&2
	exit 1
fi

echo "Testing fresh stamp 0 drift..."
# 4. Fresh stamp should report 0 drift (exit 0)
PROJ="$TMPDIR/my-project"
"$STAMP" new "$PROJ" >/dev/null

# Add custom project files that should be ignored
echo "console.log('hello');" > "$PROJ/index.js"
echo "# Custom Readme" > "$PROJ/README.md"
mkdir -p "$PROJ/src"
echo "export const a = 1;" > "$PROJ/src/app.ts"

set +e
diff_out=$("$STAMP" diff-stamp "$PROJ" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 0 ]; then
	echo "Expected exit 0 for fresh stamp diff-stamp, got $rc. Output:" >&2
	echo "$diff_out" >&2
	exit 1
fi

# Test alias 'diff'
set +e
diff_out=$("$STAMP" diff "$PROJ" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 0 ]; then
	echo "Expected exit 0 for fresh stamp diff, got $rc. Output:" >&2
	echo "$diff_out" >&2
	exit 1
fi

# Test bin/stamp.sh delegation
STAMP_SH="$HERE/../../../bin/stamp.sh"
if [ -x "$STAMP_SH" ]; then
	set +e
	diff_out=$("$STAMP_SH" diff-stamp "$PROJ" 2>&1)
	rc=$?
	set -e
	if [ "$rc" -ne 0 ]; then
		echo "Expected exit 0 for bin/stamp.sh diff-stamp, got $rc. Output:" >&2
		echo "$diff_out" >&2
		exit 1
	fi
fi

# Test bin/field-kit delegation
FK_BIN="$HERE/../../../bin/field-kit"
if [ -x "$FK_BIN" ]; then
	set +e
	diff_out=$("$FK_BIN" diff-stamp "$PROJ" 2>&1)
	rc=$?
	set -e
	if [ "$rc" -ne 0 ]; then
		echo "Expected exit 0 for bin/field-kit diff-stamp, got $rc. Output:" >&2
		echo "$diff_out" >&2
		exit 1
	fi
fi

echo "Testing paths and filenames with whitespace..."
PROJ_SPACES="$TMPDIR/project with spaces"
"$STAMP" new "$PROJ_SPACES" >/dev/null
echo "custom file" > "$PROJ_SPACES/extra file with spaces.txt"
set +e
diff_out=$("$STAMP" diff-stamp "$PROJ_SPACES" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 0 ]; then
	echo "Expected exit 0 for project path and files with whitespace, got $rc. Output:" >&2
	echo "$diff_out" >&2
	exit 1
fi

echo "Testing modified template file detection..."
# 5. Modified template file reports drift and exits 1
echo "# Drift modification" >> "$PROJ/check.sh"
set +e
drift_out=$("$STAMP" diff-stamp "$PROJ" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 1 ]; then
	echo "Expected exit 1 for modified file, got $rc. Output:" >&2
	echo "$drift_out" >&2
	exit 1
fi

echo "Testing executable permission bit drift detection..."
# 6. Missing executable permission reports drift and exits 1
git -C "$PROJ" checkout check.sh 2>/dev/null || true
chmod -x "$PROJ/check.sh"
set +e
perm_out=$("$STAMP" diff-stamp "$PROJ" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 1 ]; then
	echo "Expected exit 1 for missing executable bit, got $rc. Output:" >&2
	echo "$perm_out" >&2
	exit 1
fi
case "$perm_out" in
	*"Missing executable permission: check.sh"*) ;;
	*)
		echo "Expected output to contain 'Missing executable permission: check.sh', got:" >&2
		echo "$perm_out" >&2
		exit 1
		;;
esac
chmod +x "$PROJ/check.sh"

echo "Testing missing template file detection..."
# 7. Missing template file reports drift and exits 1
rm -f "$PROJ/CLAUDE.md"
set +e
missing_out=$("$STAMP" diff-stamp "$PROJ" 2>&1)
rc=$?
set -e
if [ "$rc" -ne 1 ]; then
	echo "Expected exit 1 for missing template file, got $rc. Output:" >&2
	echo "$missing_out" >&2
	exit 1
fi

echo "All diff-stamp tests passed successfully."
