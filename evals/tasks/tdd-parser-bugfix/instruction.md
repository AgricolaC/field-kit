Fix `kv_parser.py` in the workspace root so `parse_kv(text: str) -> dict[str, str]`:
1. Ignores blank lines and lines starting with `#` (after leading whitespace).
2. Splits each entry on the first `=` only (preserving `=` inside values, e.g. base64 tokens or query strings).
3. Strips matching surrounding single or double quotes around values.
4. Raises `ValueError` on lines without `=` or with an empty key.
Add unit tests in `test_kv_parser.py` covering these edge cases.
