Fix `inspect_file.py` in the workspace root so that:
1. When given a readable file path, it prints the line count as an integer to stdout and exits 0.
2. When given a missing or unreadable path, it writes a clear diagnostic naming the missing path to stderr, writes nothing to stdout, and exits with a non-zero exit code (never prints `NoneType failed` or exits 0).
