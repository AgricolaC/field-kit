"""Benchmark fetcher: parsing only. Network calls are never made in tests."""
import io
import json
import unittest
import zipfile

import benchmarks as bm


class CanonicalTest(unittest.TestCase):
    def test_source_spellings(self):
        cases = {
            "claude-opus-5-5_medium": ("claude-opus-5-5", "medium", ""),
            "claude-fable-5-2-high": ("claude-fable-5-2", "high", ""),
            "Claude Fable 5.2 (xhigh)": ("claude-fable-5-2", "xhigh", ""),
            "claude-sonnet-5-5-xhigh-effort": ("claude-sonnet-5-5", "xhigh", ""),
            "claude-fable-5-2-fallback_max": ("claude-fable-5-2", "max", "fallback"),
            "gemini-4-hydrogen": ("gemini-4-hydrogen", "unspecified", ""),
            "claude-haiku-5-5_unknown": ("claude-haiku-5-5", "unspecified", "unknown"),
        }
        for raw, want in cases.items():
            self.assertEqual(bm.canonical(raw), want, raw)

    def test_other_models_and_versions_are_ignored(self):
        for raw in ("claude-fable-5_max", "claude-opus-4-8-xhigh-effort", "gemini-3.5-flash-high", "claude-sonnet-5-50"):
            self.assertIsNone(bm.canonical(raw), raw)

    def test_effort_column_wins_over_name(self):
        self.assertEqual(bm.canonical("claude-opus-5-5", "High"), ("claude-opus-5-5", "high", ""))


class SourceParsingTest(unittest.TestCase):
    def test_epoch_uses_each_files_score_column(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("benchmark_metadata.csv",
                       "benchmark,in_eci,source_file,score_column,scale\n"
                       "FrontierCode,True,frontiercode_external.csv,Main score,1.0\n"
                       "Gone,True,missing.csv,Score,1.0\n")
            z.writestr("frontiercode_external.csv",
                       "Model version,Main score,Reasoning effort\n"
                       "claude-opus-5-5_medium,0.5464,medium\n"
                       "gpt-6_high,0.6,high\n"
                       "gemini-4-argon_high,,high\n")
        rows = bm.epoch_rows(buf.getvalue())
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["benchmark"], rows[0]["model"], rows[0]["effort"], rows[0]["score"]),
                         ("FrontierCode", "claude-opus-5-5", "medium", "0.5464"))

    def test_epoch_files_missing_from_metadata(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("benchmark_metadata.csv", "benchmark,in_eci,source_file,score_column,scale\n")
            z.writestr("critpt_external.csv", "Model version,Accuracy\nclaude-fable-5-2_max,0.765\n")
            z.writestr("cursorbench_external.csv", "Model version,Score,Reasoning level\nclaude-haiku-5-5,0.4,high\n")
            z.writestr("odd_external.csv", "Model version,Weird metric\nclaude-opus-5-5_max,3\n")
            z.writestr("model_metadata.csv", "Model version,Score\nclaude-opus-5-5_max,1\n")
        unread = []
        rows = bm.epoch_rows(buf.getvalue(), unread)
        self.assertEqual(sorted((r["benchmark"], r["effort"], r["score"]) for r in rows),
                         [("critpt", "max", "0.765"), ("cursorbench", "high", "0.4")])
        self.assertEqual(unread, ["odd_external.csv"])

    def test_benchlm_flattens_categories(self):
        data = {"items": [
            {"slug": "gemini-4-hydrogen", "benchmarks": {"agentic": {"aaTerminalBench4": 53.5, "x": None}, "coding": {}}},
            {"slug": "gpt-6", "benchmarks": {"agentic": {"aaTerminalBench4": 70}}}]}
        rows = bm.benchlm_rows(json.dumps(data).encode())
        self.assertEqual([(r["benchmark"], r["model"], r["effort"], r["score"]) for r in rows],
                         [("agentic/aaTerminalBench4", "gemini-4-hydrogen", "unspecified", 53.5)])

    def test_livebench_rows_per_task(self):
        text = "model,python,zebra_puzzle\nclaude-sonnet-5-5-xhigh-effort,71.2,\nclaude-sonnet-5-xhigh-effort,60,50\n"
        rows = bm.livebench_rows(text, "2026-10-14")
        self.assertEqual([(r["benchmark"], r["effort"], r["score"]) for r in rows], [("2026-10-14/python", "xhigh", "71.2")])

    def test_coverage_names_missing_models(self):
        rows = [dict(source="epoch", benchmark="b", model=m) for m in bm.MODELS if m != "gemini-4-hydrogen"]
        report = bm.coverage(rows)
        self.assertIn("epoch: 6 rows, 1 benchmarks; missing: gemini-4-hydrogen", report)
        self.assertTrue(any(line.startswith("livebench: 0 rows") for line in report))


if __name__ == "__main__":
    unittest.main()
