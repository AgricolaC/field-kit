"""The provenance header meta:cannibalize teaches must be the one
meta:plugin-review's drift check parses."""
import re
import sys
import unittest
from pathlib import Path

PLUGINS = Path(__file__).parents[3]
sys.path.insert(0, str(PLUGINS / "meta" / "skills" / "plugin-review" / "scripts"))
import plugin_review as pr  # noqa: E402


def taught_header() -> str:
    text = (PLUGINS / "meta" / "skills" / "cannibalize" / "SKILL.md").read_text()
    block = re.search(r"```text\n(.*?)```", text, re.S).group(1)
    return "\n".join(line.strip() for line in block.splitlines())


class VendorHeaderTest(unittest.TestCase):
    def test_cannibalize_header_parses_in_hash_and_slash_comments(self):
        header = taught_header().replace("<repo_url>", "https://github.com/x/y") \
            .replace("<path/in/upstream/repo>", "src/a.ts").replace("<full sha>", "abc123") \
            .replace("<N lines>", "4 lines")
        for variant in (header, header.replace("# ", "// ").replace("#   ", "//   ").replace("# -", "// -")):
            parsed = pr.parse_vendor_header(variant + "\ncode = 1\n")
            self.assertIsNotNone(parsed, variant)
            self.assertEqual((parsed["source"], parsed["path"], parsed["sha"]), ("https://github.com/x/y", "src/a.ts", "abc123"))
            self.assertEqual(pr.expected_deviation(parsed), 4)


if __name__ == "__main__":
    unittest.main()
