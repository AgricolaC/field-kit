#!/usr/bin/env python3
"""
Tests for the deterministic half of the transcript ladder: parsing, deduplication,
block assembly, and note rendering. Network tiers are exercised through their pure
inputs — a recorded yt-dlp payload — so the suite runs offline in milliseconds.
"""

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import fetch_transcript as ft


# YouTube auto-caption VTT, verbatim in shape: karaoke tags, scrolling repetition,
# and cue-level duplication of the previous tail line.
AUTO_CAPTION_VTT = """WEBVTT
Kind: captions
Language: en

00:00:00.080 --> 00:00:02.560 align:start position:0%
the thing about distributed systems

00:00:02.560 --> 00:00:04.900 align:start position:0%
the thing about distributed systems
is that failure<00:00:03.120><c> is</c><00:00:03.480><c> the</c>

00:00:04.900 --> 00:00:07.240 align:start position:0%
is that failure is the
default state not the exception
"""

UPLOADED_VTT = """WEBVTT

1
00:00:01.000 --> 00:00:03.000
Welcome to the talk.

2
00:00:03.000 --> 00:00:06.000
Today we cover <i>consensus</i> protocols.
"""

SRT_SAMPLE = """1
00:00:02,000 --> 00:00:05,000
First line of the recording.

2
00:00:05,000 --> 00:00:08,000
Second line of the recording.
"""


class TestTimestampParsing(unittest.TestCase):
    def test_parses_full_vtt_timestamp(self):
        self.assertAlmostEqual(ft.parse_timestamp("01:02:03.500"), 3723.5)

    def test_parses_short_form_without_hours(self):
        self.assertAlmostEqual(ft.parse_timestamp("02:03.250"), 123.25)

    def test_parses_srt_comma_decimal(self):
        self.assertAlmostEqual(ft.parse_timestamp("00:00:05,000"), 5.0)

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            ft.parse_timestamp("not-a-timestamp")


class TestMarkupStripping(unittest.TestCase):
    def test_strips_karaoke_timing_and_color_tags(self):
        raw = "is that failure<00:00:03.120><c> is</c><00:00:03.480><c> the</c>"
        self.assertEqual(ft.strip_vtt_markup(raw), "is that failure is the")

    def test_strips_basic_formatting_tags(self):
        self.assertEqual(ft.strip_vtt_markup("Today we cover <i>consensus</i>"), "Today we cover consensus")

    def test_leaves_plain_text_untouched(self):
        self.assertEqual(ft.strip_vtt_markup("Welcome to the talk."), "Welcome to the talk.")


class TestVttParsing(unittest.TestCase):
    def test_deduplicates_scrolling_auto_captions(self):
        segments = ft.parse_vtt(AUTO_CAPTION_VTT)
        texts = [s.text for s in segments]
        self.assertEqual(texts, [
            "the thing about distributed systems",
            "is that failure is the",
            "default state not the exception",
        ])

    def test_repeated_line_is_emitted_once(self):
        segments = ft.parse_vtt(AUTO_CAPTION_VTT)
        self.assertEqual(sum(1 for s in segments if s.text == "the thing about distributed systems"), 1)

    def test_assigns_cue_start_times(self):
        segments = ft.parse_vtt(AUTO_CAPTION_VTT)
        self.assertAlmostEqual(segments[0].start, 0.08)
        self.assertAlmostEqual(segments[2].start, 4.9)

    def test_skips_headers_and_cue_indices(self):
        segments = ft.parse_vtt(UPLOADED_VTT)
        self.assertEqual([s.text for s in segments], [
            "Welcome to the talk.",
            "Today we cover consensus protocols.",
        ])

    def test_parses_srt_as_well_as_vtt(self):
        segments = ft.parse_vtt(SRT_SAMPLE)
        self.assertEqual(len(segments), 2)
        self.assertAlmostEqual(segments[0].start, 2.0)

    def test_empty_input_yields_no_segments(self):
        self.assertEqual(ft.parse_vtt("WEBVTT\n\n"), [])

    def test_text_before_any_cue_timing_is_ignored(self):
        self.assertEqual(ft.parse_vtt("WEBVTT\n\nstray text with no cue\n"), [])


class TestBlockAssembly(unittest.TestCase):
    def _segments(self, count, step=1.0, text="word"):
        return [ft.Segment(start=i * step, text=f"{text}{i}") for i in range(count)]

    def test_groups_segments_into_paragraph_blocks(self):
        blocks = ft.build_blocks(self._segments(10), max_chars=30, max_seconds=1000)
        self.assertGreater(len(blocks), 1)
        for block in blocks:
            self.assertLessEqual(len(block.text), 40)

    def test_splits_on_elapsed_time_even_when_short(self):
        segments = [ft.Segment(start=0.0, text="a"), ft.Segment(start=100.0, text="b")]
        blocks = ft.build_blocks(segments, max_chars=5000, max_seconds=45)
        self.assertEqual(len(blocks), 2)

    def test_anchors_are_sequential_from_one(self):
        blocks = ft.build_blocks(self._segments(10), max_chars=20, max_seconds=1000)
        self.assertEqual([b.anchor for b in blocks], [f"^block-{i + 1}" for i in range(len(blocks))])

    def test_block_start_is_first_segment_time(self):
        segments = [ft.Segment(start=12.5, text="hello"), ft.Segment(start=13.0, text="world")]
        blocks = ft.build_blocks(segments, max_chars=500, max_seconds=45)
        self.assertAlmostEqual(blocks[0].start, 12.5)

    def test_no_segment_text_is_lost(self):
        segments = self._segments(25)
        blocks = ft.build_blocks(segments, max_chars=25, max_seconds=1000)
        joined = " ".join(b.text for b in blocks)
        for segment in segments:
            self.assertIn(segment.text, joined)

    def test_empty_segments_yield_no_blocks(self):
        self.assertEqual(ft.build_blocks([]), [])


class TestFormatting(unittest.TestCase):
    def test_hms_omits_hours_when_short(self):
        self.assertEqual(ft.format_hms(75), "01:15")

    def test_hms_includes_hours_when_long(self):
        self.assertEqual(ft.format_hms(3725), "01:02:05")

    def test_slugify_strips_punctuation_and_accents(self):
        self.assertEqual(ft.slugify("Why Kafka? A Deep Dive!"), "Why-Kafka-A-Deep-Dive")

    def test_slugify_preserves_word_boundary_on_truncation(self):
        slug = ft.slugify("alpha beta gamma delta epsilon zeta", max_length=20)
        self.assertLessEqual(len(slug), 20)
        self.assertFalse(slug.endswith("-"))

    def test_yaml_quote_escapes_inner_quotes(self):
        self.assertEqual(ft.yaml_quote('He said "hi"'), '"He said \\"hi\\""')


class TestLanguageSelection(unittest.TestCase):
    def test_explicit_request_wins(self):
        self.assertEqual(ft.pick_language(["en", "de", "fr"], "de", "en"), "de")

    def test_prefix_match_selects_regional_variant(self):
        self.assertEqual(ft.pick_language(["en-US", "de"], "en", ""), "en-US")

    def test_falls_back_to_source_language(self):
        self.assertEqual(ft.pick_language(["de", "fr"], None, "fr"), "fr")

    def test_falls_back_to_english_then_first(self):
        self.assertEqual(ft.pick_language(["es", "en"], None, ""), "en")
        self.assertEqual(ft.pick_language(["es", "pt"], None, ""), "es")

    def test_unsatisfiable_explicit_request_returns_none(self):
        self.assertIsNone(ft.pick_language(["en"], "ja", ""))

    def test_no_tracks_returns_none(self):
        self.assertIsNone(ft.pick_language([], "en", "en"))


class TestCaptionTracks(unittest.TestCase):
    def test_reads_uploaded_and_automatic_separately(self):
        payload = {"subtitles": {"en": []}, "automatic_captions": {"en": [], "de": []}}
        self.assertEqual(ft.caption_tracks(payload, automatic=False), ["en"])
        self.assertEqual(ft.caption_tracks(payload, automatic=True), ["de", "en"])

    def test_drops_live_chat_pseudo_tracks(self):
        payload = {"subtitles": {"live_chat": [], "en": []}}
        self.assertEqual(ft.caption_tracks(payload, automatic=False), ["en"])

    def test_missing_keys_are_not_an_error(self):
        self.assertEqual(ft.caption_tracks({}, automatic=False), [])


class TestTranslatedTrackRejection(unittest.TestCase):
    """
    Observed on a real video: YouTube offered 157 automatic_captions languages, of which
    exactly one (plus its `-orig` alias) was the actual spoken language. The other 155
    were machine translations carrying `tlang=` on the fetch URL.
    """

    PAYLOAD = {
        "automatic_captions": {
            "en": [{"url": "https://youtube.com/api/timedtext?lang=en&fmt=vtt"}],
            "en-orig": [{"url": "https://youtube.com/api/timedtext?lang=en&kind=asr"}],
            "ja": [{"url": "https://youtube.com/api/timedtext?lang=en&tlang=ja&fmt=vtt"}],
            "de": [{"url": "https://youtube.com/api/timedtext?lang=en&tlang=de&fmt=vtt"}],
        }
    }

    def test_detects_translation_by_tlang_parameter(self):
        self.assertTrue(ft.is_translated_track([{"url": "http://x?lang=en&tlang=ja"}]))
        self.assertFalse(ft.is_translated_track([{"url": "http://x?lang=en"}]))

    def test_missing_or_empty_formats_are_not_translations(self):
        self.assertFalse(ft.is_translated_track([]))
        self.assertFalse(ft.is_translated_track(None))
        self.assertFalse(ft.is_translated_track([{}]))

    def test_translated_tracks_are_excluded_by_default(self):
        self.assertEqual(
            ft.caption_tracks(self.PAYLOAD, automatic=True),
            ["en", "en-orig"],
        )

    def test_translated_tracks_are_available_on_opt_in(self):
        self.assertEqual(
            ft.caption_tracks(self.PAYLOAD, automatic=True, include_translated=True),
            ["de", "en", "en-orig", "ja"],
        )

    def test_requesting_a_translation_only_language_finds_nothing_by_default(self):
        available = ft.caption_tracks(self.PAYLOAD, automatic=True)
        self.assertIsNone(ft.pick_language(available, "ja", "en"))

    def test_translated_note_declares_its_lossiness(self):
        meta = ft.SourceMeta(title="T", url="u", uploader="C", upload_date="20260101")
        extraction = ft.Extraction(tier=ft.TIER_AUTOMATIC, language="ja", segments=[], translated=True)
        note = ft.render_note(meta, extraction, [], "T-2026_T")
        self.assertIn("machine-translated", note)

    def test_untranslated_note_makes_no_such_claim(self):
        meta = ft.SourceMeta(title="T", url="u", uploader="C", upload_date="20260101")
        extraction = ft.Extraction(tier=ft.TIER_AUTOMATIC, language="en", segments=[])
        note = ft.render_note(meta, extraction, [], "T-2026_T")
        self.assertNotIn("machine-translated", note)


class TestTransientFailureDetection(unittest.TestCase):
    """
    Observed live: hammering YouTube earned an HTTP 429, and the run reported
    "No caption track available" while recommending a 3-minute ASR spend. The captions
    were there the whole time. Throttling must not be laundered into absence.
    """

    def test_detects_rate_limiting(self):
        self.assertTrue(ft.is_transient_failure(
            "ERROR: Unable to download video subtitles for 'ja': HTTP Error 429: Too Many Requests"
        ))

    def test_detects_gateway_and_network_wobbles(self):
        for stderr in (
            "HTTP Error 503: Service Unavailable",
            "urlopen error [Errno 60] Operation timed out",
            "ConnectionResetError: Connection reset by peer",
            "RemoteDisconnected: Remote end closed connection without response",
        ):
            self.assertTrue(ft.is_transient_failure(stderr), stderr)

    def test_genuine_absence_is_not_transient(self):
        for stderr in (
            "WARNING: There are no subtitles for the requested languages",
            "ERROR: Video unavailable. This video is private",
            "",
        ):
            self.assertFalse(ft.is_transient_failure(stderr), stderr)

    def test_detection_is_case_insensitive(self):
        self.assertTrue(ft.is_transient_failure("HTTP ERROR 429: TOO MANY REQUESTS"))


class TestNoteRendering(unittest.TestCase):
    def _meta(self):
        return ft.SourceMeta(
            title="How Consensus Actually Works",
            url="https://www.youtube.com/watch?v=abc123",
            uploader="Distributed Systems Lab",
            duration=1830.0,
            upload_date="20260114",
            video_id="abc123",
            language="en",
        )

    def _render(self):
        meta = self._meta()
        extraction = ft.Extraction(tier=ft.TIER_AUTOMATIC, language="en", segments=[])
        blocks = ft.build_blocks(ft.parse_vtt(AUTO_CAPTION_VTT), max_chars=40, max_seconds=1000)
        return meta, ft.render_note(meta, extraction, blocks, ft.build_note_title(meta)), blocks

    def test_note_title_follows_channel_year_slug_convention(self):
        self.assertEqual(
            ft.build_note_title(self._meta()),
            "Distributed-Systems-Lab-2026_How-Consensus-Actually-Works",
        )

    def test_frontmatter_opens_and_closes(self):
        _, note, _ = self._render()
        self.assertTrue(note.startswith("---\n"))
        self.assertEqual(note.count("\n---\n"), 1)

    def test_type_is_a_yaml_list_not_inline_array(self):
        _, note, _ = self._render()
        self.assertIn("type:\n  - source\n  - Transcript", note)
        self.assertNotIn("[source,", note)

    def test_judgment_fields_are_explicit_todos_not_guesses(self):
        _, note, _ = self._render()
        for marker in ("description:", "moc:", "related:"):
            self.assertIn(marker, note)
        self.assertIn("TODO", note)

    def test_every_block_is_anchored_and_timestamped(self):
        _, note, blocks = self._render()
        for block in blocks:
            self.assertIn(block.anchor, note)
            self.assertIn(f"[{ft.format_hms(block.start)}]", note)

    def test_provenance_names_the_tier_that_produced_the_text(self):
        _, note, _ = self._render()
        self.assertIn("platform automatic speech recognition", note)

    def test_timestamp_uses_upload_date(self):
        _, note, _ = self._render()
        self.assertIn('timestamp: "2026-01-14T00:00:00"', note)

    def test_resource_holds_the_canonical_url(self):
        _, note, _ = self._render()
        self.assertIn('resource: "https://www.youtube.com/watch?v=abc123"', note)

    def test_generated_note_contains_no_em_or_en_dashes(self):
        """Vault house style bans them, and the skill's own placeholders must obey it."""
        _, note, _ = self._render()
        self.assertNotIn("—", note)
        self.assertNotIn("–", note)


class TestSourceMeta(unittest.TestCase):
    def test_year_derives_from_upload_date(self):
        self.assertEqual(ft.SourceMeta(title="t", url="u", upload_date="20240301").year, "2024")

    def test_year_falls_back_to_now_when_absent(self):
        self.assertTrue(ft.SourceMeta(title="t", url="u").year.isdigit())

    def test_iso_timestamp_expands_compact_date(self):
        meta = ft.SourceMeta(title="t", url="u", upload_date="20240301")
        self.assertEqual(meta.iso_timestamp, "2024-03-01T00:00:00")


class TestVaultResolution(unittest.TestCase):
    def test_detects_vault_by_obsidian_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".obsidian").mkdir()
            self.assertEqual(ft.find_vault_root(str(root)), root.resolve())

    def test_explicit_vault_overrides_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ft.find_vault_root(tmp), Path(tmp).resolve())


class TestProbe(unittest.TestCase):
    def test_probe_reports_every_tier(self):
        result = ft.probe()
        self.assertEqual(
            set(result["tiers"]),
            {ft.TIER_UPLOADED, ft.TIER_AUTOMATIC, ft.TIER_ASR},
        )

    def test_probe_output_names_install_commands_for_missing_tiers(self):
        rendered = ft.format_probe({
            "yt_dlp": None, "ffmpeg": None, "whisper": None,
            "tiers": {ft.TIER_UPLOADED: False, ft.TIER_AUTOMATIC: False, ft.TIER_ASR: False},
        })
        self.assertIn("brew install yt-dlp", rendered)
        self.assertIn("brew install ffmpeg whisper-cpp", rendered)

    def test_asr_tier_requires_both_ffmpeg_and_whisper(self):
        rendered = ft.format_probe({
            "yt_dlp": "/x/yt-dlp", "ffmpeg": "/x/ffmpeg", "whisper": None, "mlx_whisper": False,
            "tiers": {ft.TIER_UPLOADED: True, ft.TIER_AUTOMATIC: True, ft.TIER_ASR: False},
        })
        self.assertIn("MISSING", rendered)

    def test_probe_marks_asr_ready_when_mlx_whisper_is_present(self):
        from unittest.mock import patch
        with patch.object(ft, "which", side_effect=lambda c: f"/usr/bin/{c}" if c in {"yt-dlp", "ffmpeg"} else None), \
             patch.object(ft, "find_whisper", return_value=None), \
             patch.object(ft, "find_mlx_whisper", return_value=True):
            result = ft.probe()
        self.assertTrue(result["tiers"][ft.TIER_ASR])
        self.assertIn("mlx-whisper", ft.format_probe(result))

    def test_transcribe_uses_mlx_whisper_when_whisper_cpp_absent(self):
        from unittest.mock import patch, MagicMock
        fake_mlx = MagicMock()
        fake_mlx.transcribe.return_value = {
            "segments": [
                {"start": 0.5, "text": "Hello from MLX."},
                {"start": 3.0, "text": "Apple Silicon ASR."},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "audio16k.wav"
            wav.write_bytes(b"RIFF")
            with patch.object(ft, "find_whisper", return_value=None), \
                 patch.object(ft, "find_mlx_whisper", return_value=True), \
                 patch.dict(sys.modules, {"mlx_whisper": fake_mlx}):
                segments = ft.transcribe(wav, None, "en", Path(tmp), model_name="base.en", allow_download=True)
        self.assertEqual([s.text for s in segments], ["Hello from MLX.", "Apple Silicon ASR."])
        self.assertAlmostEqual(segments[0].start, 0.5)


class TestCliContract(unittest.TestCase):
    def test_probe_exits_zero_without_a_source(self):
        self.assertEqual(ft.main(["--probe"]), ft.EXIT_OK)

    def test_missing_source_is_a_usage_error(self):
        self.assertEqual(ft.main([]), ft.EXIT_USAGE)

    def test_missing_local_file_reports_source_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = ft.main([str(Path(tmp) / "absent.mp4"), "--out", str(Path(tmp) / "n.md")])
            self.assertEqual(code, ft.EXIT_SOURCE_FAILED)

    def test_url_detection(self):
        self.assertTrue(ft.is_url("https://youtu.be/abc"))
        self.assertFalse(ft.is_url("/Users/x/video.mp4"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
