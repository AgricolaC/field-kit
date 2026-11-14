#!/bin/sh
# The project's check. CI runs this and nothing else.
#
# It exits 1 on purpose. A check that passes before any test exists is a green
# light that proves nothing, and that is the failure this project was stamped to
# avoid. Replace the line below with the real command -- test runner, linter,
# type checker -- the first time you have something worth running.
echo "check.sh has not been written yet." >&2
exit 1
