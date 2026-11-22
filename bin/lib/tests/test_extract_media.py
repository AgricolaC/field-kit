#!/usr/bin/env python3
"""test_extract_media.py — Unit tests for extract_media.py multi-modal extraction, sanitization, transcripts, and dual-pass PDF."""
import inspect
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.lib.extract_media import (
    ExtractedPage,
    ExtractionResult,
    detect_chapter_markers,
    estimate_tokens,
    extract_media,
    extract_pdf,
    sanitize_text,
)


class TestExtractMediaSanitization(unittest.TestCase):
    def test_sanitize_bidi_and_invisible(self):
        corrupted = "Chapter 1\u202eRTL\u202c\ufeff Text with soft\u00adhyphen."
        clean = sanitize_text(corrupted)
        self.assertEqual(clean, "Chapter 1RTL Text with softhyphen.")

    def test_detect_chapter_markers(self):
        doc = "Intro\n\nChapter 1: The Core\nContent\n\nChapter 2: Advanced Design\nMore content"
        markers = detect_chapter_markers(doc)
        self.assertEqual(len(markers), 2)
        self.assertEqual(markers[0]["title"], "Chapter 1: The Core")
        self.assertEqual(markers[0]["line"], 3)
        self.assertEqual(markers[1]["title"], "Chapter 2: Advanced Design")
        self.assertEqual(markers[1]["line"], 6)

    def test_estimate_tokens(self):
        self.assertEqual(estimate_tokens(100), 130)


class TestPdfModeSelection(unittest.TestCase):
    def test_extract_pdf_signature(self):
        sig = inspect.signature(extract_pdf)
        self.assertIn("mode", sig.parameters)


class TestExtractMediaExecution(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.out_dir = Path(self.temp_dir) / "out"

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_extract_media_text_file(self):
        sample = Path(self.temp_dir) / "sample_book.md"
        sample.write_text(
            "# Sample Technical Book\n\n"
            "Chapter 1: Foundations\n\nFirst chapter content.\n\n"
            "Chapter 2: Scaling Patterns\n\nSecond chapter content.\n",
            encoding="utf-8",
        )
        result = extract_media(str(sample), self.out_dir, mode="text")
        self.assertIsInstance(result, ExtractionResult)
        self.assertTrue(result.staged_markdown_path.exists())
        self.assertTrue(result.metadata_path.exists())
        self.assertEqual(result.total_pages, 1)
        self.assertEqual(result.digital_pages, 1)
        self.assertEqual(result.scanned_pages, 0)
        self.assertEqual(result.attachments, [])

        # Test tuple unpacking backwards compatibility
        staged, meta = extract_media(str(sample), self.out_dir, mode="text")
        self.assertEqual(staged, result.staged_markdown_path)
        self.assertEqual(meta, result.metadata_path)

        with open(result.metadata_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["stem"], "sample_book")
        self.assertEqual(data["format"], "text/markdown")
        self.assertEqual(data["mode"], "text")
        self.assertEqual(len(data["chapter_markers"]), 2)
        self.assertEqual(data["chapter_markers"][0]["title"], "Chapter 1: Foundations")
        self.assertGreater(data["word_count"], 0)
        self.assertGreater(data["estimated_tokens"], 0)

    def test_extract_media_transcript_json(self):
        sample = Path(self.temp_dir) / "lecture.json"
        data = {
            "segments": [
                {"start": 0.0, "end": 12.5, "text": "Welcome to neural networks."},
                {"start": 12.5, "end": 45.0, "text": "We optimize weights via backpropagation."}
            ]
        }
        sample.write_text(json.dumps(data), encoding="utf-8")

        result = extract_media(sample, self.out_dir)
        self.assertTrue(result.staged_markdown_path.exists())
        self.assertEqual(result.total_pages, 1)
        self.assertEqual(result.digital_pages, 1)
        self.assertEqual(result.scanned_pages, 0)

        content = result.staged_markdown_path.read_text(encoding="utf-8")
        self.assertIn("**[00:00]** Welcome to neural networks.", content)
        self.assertIn("**[00:12]** We optimize weights via backpropagation.", content)

    def test_extract_media_transcript_vtt(self):
        sample = Path(self.temp_dir) / "captions.vtt"
        vtt_content = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:05.000\n"
            "Gradient descent calculates parameter updates.\n\n"
            "00:00:05.000 --> 00:00:10.000\n"
            "Loss surfaces determine stability.\n"
        )
        sample.write_text(vtt_content, encoding="utf-8")

        result = extract_media(sample, self.out_dir)
        self.assertTrue(result.staged_markdown_path.exists())
        self.assertEqual(result.total_pages, 1)
        self.assertEqual(result.digital_pages, 1)

        content = result.staged_markdown_path.read_text(encoding="utf-8")
        self.assertIn("Gradient descent calculates parameter updates.", content)
        self.assertIn("Loss surfaces determine stability.", content)

    @patch("bin.lib.extract_media.rasterize_page")
    @patch("bin.lib.extract_media.extract_page_text")
    @patch("bin.lib.extract_media.get_pdf_metadata")
    def test_extract_media_pdf_dual_pass(self, mock_meta, mock_text, mock_raster):
        mock_meta.return_value = {"Pages": "2"}
        # Page 1: 250 characters (digital, >= threshold 200)
        # Page 2: 40 characters (scanned / visual, < threshold 200)
        mock_text.side_effect = [
            ("Digital content for page one with sufficient characters " * 5, 275),
            ("Short caption", 13),
        ]

        def fake_raster(pdf_path, page_num, output_dir, stem, dpi=200):
            output_dir.mkdir(parents=True, exist_ok=True)
            img = output_dir / f"{stem}_page_{page_num}.png"
            img.write_text("fake png bytes", encoding="utf-8")
            return img

        mock_raster.side_effect = fake_raster

        sample_pdf = Path(self.temp_dir) / "multimodal.pdf"
        sample_pdf.write_text("%PDF-1.4 dummy", encoding="utf-8")

        result = extract_media(sample_pdf, self.out_dir, char_threshold=200)
        self.assertEqual(result.total_pages, 2)
        self.assertEqual(result.digital_pages, 1)
        self.assertEqual(result.scanned_pages, 1)
        self.assertEqual(len(result.attachments), 1)
        self.assertTrue(result.attachments[0].exists())

        content = result.staged_markdown_path.read_text(encoding="utf-8")
        self.assertIn("## Page 1 [Digital — 275 chars]", content)
        self.assertIn("## Page 2 [Scanned / Visual — 13 chars]", content)
        self.assertIn("![Page 2](images/multimodal_page_2.png)", content)

    def test_extract_media_nonexistent_fails(self):
        with self.assertRaises(FileNotFoundError):
            extract_media(Path(self.temp_dir) / "nonexistent.pdf", self.out_dir)

    @patch("bin.lib.extract_media.ocr_image", return_value="Diagram label: Attention Head")
    @patch("bin.lib.extract_media.rasterize_page")
    @patch("bin.lib.extract_media.extract_page_text")
    @patch("bin.lib.extract_media.get_pdf_metadata")
    def test_extract_media_pdf_scanned_page_runs_local_ocr(self, mock_meta, mock_text, mock_raster, mock_ocr):
        mock_meta.return_value = {"Pages": "1"}
        mock_text.return_value = ("", 0)

        def fake_raster(pdf_path, page_num, output_dir, stem, dpi=200):
            output_dir.mkdir(parents=True, exist_ok=True)
            img = output_dir / f"{stem}_page_{page_num}.png"
            img.write_text("fake png bytes", encoding="utf-8")
            return img

        mock_raster.side_effect = fake_raster
        sample_pdf = Path(self.temp_dir) / "scanned.pdf"
        sample_pdf.write_text("%PDF-1.4 dummy", encoding="utf-8")

        result = extract_media(sample_pdf, self.out_dir, char_threshold=200)
        self.assertEqual(result.scanned_pages, 1)
        mock_ocr.assert_called_once()
        self.assertIn("Diagram label: Attention Head", result.pages[0].text)
        content = result.staged_markdown_path.read_text(encoding="utf-8")
        self.assertIn("Diagram label: Attention Head", content)

    def test_ocr_image_returns_empty_for_invalid_file(self):
        from bin.lib.extract_media import ocr_image
        bad = Path(self.temp_dir) / "not_an_image.png"
        bad.write_text("not really a png", encoding="utf-8")
        self.assertEqual(ocr_image(bad), "")

    def test_docling_multipage_split(self):
        from bin.lib.extract_media import _split_docling_pages
        fake_doc = MagicMock()
        fake_doc.pages = {1: MagicMock(), 2: MagicMock()}
        fake_doc.export_to_markdown.side_effect = lambda page_no=None: (
            f"Page {page_no} content" if page_no is not None else "All content"
        )
        pages = _split_docling_pages(fake_doc)
        self.assertEqual(len(pages), 2)
        self.assertEqual(pages[0].page_number, 1)
        self.assertEqual(pages[0].text, "Page 1 content")
        self.assertEqual(pages[1].page_number, 2)
        self.assertEqual(pages[1].text, "Page 2 content")


if __name__ == "__main__":
    unittest.main()
