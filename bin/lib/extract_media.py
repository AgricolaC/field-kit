#!/usr/bin/env python3
"""Modular Media Extractor Ladder for field-kit.

Converts raw documents, PDFs, EPUBs, audio, transcripts, and video into normalized
Staged Ingest Markdown with semantic block and page anchors.
Uses zero-token local system tools (pandoc, pdftotext, pdftoppm, yt-dlp, ffmpeg)
with progressive enhancement for docling on technical PDFs when available.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUT_DIR = ROOT / ".scratch" / "ingest"

BIDI_AND_INVISIBLE_CHARS = re.compile(
    r"[\u202a-\u202e\u2066-\u2069\u200e\u200f\u200b\u200c\u200d\ufeff\u00ad]"
)


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    char_count: int
    text: str
    image_rel_path: Optional[str] = None


@dataclass(frozen=True)
class ExtractionResult:
    source_path: Path
    staged_markdown_path: Path
    total_pages: int
    digital_pages: int
    scanned_pages: int
    attachments: list[Path]
    pages: list[ExtractedPage] = field(default_factory=list)
    metadata_path: Optional[Path] = None

    def __iter__(self):
        yield self.staged_markdown_path
        yield self.metadata_path or self.staged_markdown_path


def check_tool(name: str) -> bool:
    return shutil.which(name) is not None


def check_python_package(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def has_apple_vision_ocr() -> bool:
    return sys.platform == "darwin" and check_tool("swift")


def ocr_image(image_path: Union[str, Path]) -> str:
    """Run zero-API local OCR on a rasterized page image (tesseract, or macOS Apple Vision)."""
    img_path = Path(image_path)
    if not img_path.is_file():
        return ""

    if check_tool("tesseract"):
        try:
            res = subprocess.run(
                ["tesseract", str(img_path), "stdout", "--psm", "6"],
                capture_output=True, text=True, timeout=30,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass

    if has_apple_vision_ocr():
        swift_script = (
            "import Foundation\n"
            "import Vision\n"
            "import AppKit\n"
            "let path = CommandLine.arguments[1]\n"
            "guard let img = NSImage(contentsOfFile: path),\n"
            "      let cgImg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {\n"
            "    exit(0)\n"
            "}\n"
            "let req = VNRecognizeTextRequest()\n"
            "req.recognitionLevel = .accurate\n"
            "req.usesLanguageCorrection = true\n"
            "let handler = VNImageRequestHandler(cgImage: cgImg, options: [:])\n"
            "try handler.perform([req])\n"
            "let lines = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }\n"
            "if !lines.isEmpty { print(lines.joined(separator: \"\\n\")) }\n"
        )
        try:
            res = subprocess.run(
                ["swift", "-", str(img_path)],
                input=swift_script, capture_output=True, text=True, timeout=30,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass

    return ""


def _split_docling_pages(doc: Any) -> list[ExtractedPage]:
    """Export per-page markdown from a DoclingDocument when page metadata exists."""
    doc_pages = getattr(doc, "pages", None)
    if isinstance(doc_pages, dict) and doc_pages:
        extracted: list[ExtractedPage] = []
        for page_no in sorted(doc_pages.keys()):
            try:
                page_md = doc.export_to_markdown(page_no=page_no) or ""
            except TypeError:
                page_md = ""
            clean = page_md.strip()
            if clean:
                extracted.append(
                    ExtractedPage(
                        page_number=int(page_no),
                        char_count=len(clean),
                        text=clean,
                        image_rel_path=None,
                    )
                )
        if extracted:
            return extracted

    full_md = (doc.export_to_markdown() or "").strip()
    if not full_md:
        return []
    return [ExtractedPage(page_number=1, char_count=len(full_md), text=full_md, image_rel_path=None)]


def sanitize_text(text: str) -> str:
    """Strip bidi overrides, zero-width spaces, BOM, and soft hyphens while preserving syntax."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return BIDI_AND_INVISIBLE_CHARS.sub("", text)


def detect_chapter_markers(text: str) -> list[dict]:
    """Identify chapter and part boundary line offsets for REPL slicing."""
    pattern = re.compile(r"^(?:#{1,3}\s+)?(?i:(?:Chapter|Part)\s+[0-9IVXLCDM]+(?::\s*.*)?)$")
    markers = []
    for idx, line in enumerate(text.split("\n"), start=1):
        clean_line = line.strip()
        if pattern.match(clean_line):
            clean_title = re.sub(r"^#{1,3}\s+", "", clean_line)
            markers.append({"title": clean_title, "line": idx})
    return markers


def estimate_tokens(word_count: int) -> int:
    """Heuristic token estimator (1.3 tokens per word for prose/code mix)."""
    return int(word_count * 1.3)


def run_probe():
    tools = [
        ("pdftotext", "PDF text extraction (poppler)", "brew install poppler"),
        ("pdftoppm", "PDF rasterization (poppler)", "brew install poppler"),
        ("pandoc", "Universal document parser (EPUB, DOCX, HTML, RTF)", "brew install pandoc"),
        ("yt-dlp", "Video and caption extraction (YouTube, media streams)", "brew install yt-dlp"),
        ("ffmpeg", "Audio/video conversion and slicing", "brew install ffmpeg"),
        ("whisper-cpp", "Local GPU/CPU speech-to-text (offline ASR)", "brew install whisper-cpp"),
    ]
    print("=== field-kit Ingestion Extractor Ladder Probe ===")
    all_ok = True
    results = {}
    for cmd, desc, install_cmd in tools:
        found = check_tool(cmd)
        status = "READY" if found else "MISSING"
        results[cmd] = found
        marker = "[✓]" if found else "[!]"
        print(f"{marker} {cmd:12} : {status:7} - {desc}")
        if not found:
            print(f"    Install via: {install_cmd}")
            all_ok = False

    has_docling = check_python_package("docling")
    docling_status = "READY" if has_docling else "OPTIONAL"
    docling_marker = "[✓]" if has_docling else "[-]"
    results["docling"] = has_docling
    print(f"{docling_marker} {'docling':12} : {docling_status:7} - High-fidelity table/code PDF extraction (pip install docling)")

    has_ocr = check_tool("tesseract") or has_apple_vision_ocr()
    ocr_backend = "tesseract" if check_tool("tesseract") else ("Apple Vision (swift)" if has_apple_vision_ocr() else "none")
    results["ocr"] = has_ocr
    print(f"{'[✓]' if has_ocr else '[!]'} {'ocr':12} : {'READY' if has_ocr else 'MISSING':7} - Local scanned-page OCR ({ocr_backend})")

    has_mlx_whisper = check_python_package("mlx_whisper")
    results["mlx_whisper"] = has_mlx_whisper
    print(f"{'[✓]' if has_mlx_whisper else '[-]'} {'mlx-whisper':12} : {'READY' if has_mlx_whisper else 'OPTIONAL':7} - Apple Silicon GPU speech-to-text")

    return results


def extract_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def get_pdf_metadata(pdf_path: Path) -> dict[str, str]:
    """Extract metadata and total page count using pdfinfo or pypdf."""
    if check_tool("pdfinfo"):
        res = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
        if res.returncode == 0:
            meta = {}
            for line in res.stdout.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            return meta

    try:
        import pypdf
        reader = pypdf.PdfReader(str(pdf_path))
        return {"Pages": str(len(reader.pages))}
    except Exception:
        pass

    return {"Pages": "1"}


def extract_page_text(pdf_path: Path, page_num: int) -> tuple[str, int]:
    """Pass 1: Extract layout-preserved text for a single page.

    Returns (cleaned_text, non_whitespace_char_count).
    """
    if check_tool("pdftotext"):
        cmd = ["pdftotext", "-f", str(page_num), "-l", str(page_num), "-layout", str(pdf_path), "-"]
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if res.returncode == 0:
            text = res.stdout.replace("\x0c", "").strip()
            non_ws_chars = len(re.sub(r"\s+", "", text))
            return text, non_ws_chars

    try:
        import pypdf
        reader = pypdf.PdfReader(str(pdf_path))
        if page_num - 1 < len(reader.pages):
            text = (reader.pages[page_num - 1].extract_text() or "").strip()
            return text, len(re.sub(r"\s+", "", text))
    except Exception:
        pass

    return "", 0


def rasterize_page(pdf_path: Path, page_num: int, output_dir: Path, stem: str, dpi: int = 200) -> Path:
    """Pass 2: Render a single page as PNG using pdftoppm."""
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = f"{stem}_p{page_num:03d}"
    out_prefix_path = output_dir / prefix

    cmd = [
        "pdftoppm",
        "-png",
        "-r", str(dpi),
        "-f", str(page_num),
        "-l", str(page_num),
        str(pdf_path),
        str(out_prefix_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"pdftoppm failed on page {page_num}: {res.stderr.strip()}")

    candidates = list(output_dir.glob(f"{prefix}-*.png")) + list(output_dir.glob(f"{prefix}.png"))
    if not candidates:
        raise FileNotFoundError(f"pdftoppm output image not found for prefix {prefix}")

    target_image = output_dir / f"{stem}_page_{page_num}.png"
    if candidates[0] != target_image:
        shutil.move(str(candidates[0]), str(target_image))
    return target_image


def is_transcript_file(path: Path) -> bool:
    suf = path.suffix.lower()
    if suf in {".vtt", ".srt"}:
        return True
    if suf == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            return isinstance(data, dict) and ("segments" in data or "transcript" in data)
        except Exception:
            return False
    return False


def extract_transcript(path: Path) -> tuple[str, float]:
    """Parse .vtt, .srt, or JSON transcript logs with timestamps."""
    raw_content = path.read_text(encoding="utf-8", errors="replace")
    suf = path.suffix.lower()
    blocks = []
    duration_sec = 0.0

    if suf == ".json":
        try:
            data = json.loads(raw_content)
            segments = data.get("segments", [])
            for seg in segments:
                start = float(seg.get("start", 0))
                text = seg.get("text", "").strip()
                m, s = divmod(int(start), 60)
                h, m = divmod(m, 60)
                ts = f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"
                blocks.append(f"**[{ts}]** {text}")
                duration_sec = max(duration_sec, float(seg.get("end", start)))
            if not blocks and "transcript" in data:
                blocks.append(str(data["transcript"]))
        except Exception:
            blocks.append(raw_content)
    else:
        clean_lines = []
        for line in raw_content.splitlines():
            sline = line.strip()
            if not sline or sline.startswith("WEBVTT") or sline.isdigit() or "-->" in sline:
                continue
            clean_lines.append(sline)
        blocks.append(" ".join(clean_lines))

    return "\n\n".join(blocks), duration_sec


def extract_pdf(path: Path, mode: str = "text") -> str:
    """Extract text from PDF using Docling (if mode=technical and available), pdftotext, or pypdf."""
    if mode == "technical":
        try:
            from docling.document_converter import DocumentConverter
            converter = DocumentConverter()
            result = converter.convert(str(path))
            md = result.document.export_to_markdown()
            if md and md.strip():
                return md.strip()
        except (ImportError, Exception):
            pass

    if check_tool("pdftotext"):
        res = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip():
            pages = res.stdout.split("\x0c")
            chunks = []
            for i, p in enumerate(pages, start=1):
                clean_p = p.strip()
                if clean_p:
                    chunks.append(f"## Page {i}\n\n{clean_p}")
            return "\n\n---\n\n".join(chunks)

    try:
        import pypdf
        reader = pypdf.PdfReader(str(path))
        chunks = []
        for i, page in enumerate(reader.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                chunks.append(f"## Page {i}\n\n{txt.strip()}")
        if chunks:
            return "\n\n---\n\n".join(chunks)
    except Exception:
        pass

    raise RuntimeError("PDF extraction requires poppler utilities (pdftotext). Install via: brew install poppler")


def extract_via_pandoc(path: Path, fmt: str) -> str:
    if not check_tool("pandoc"):
        raise RuntimeError(f"{fmt.upper()} extraction requires pandoc. Install via: brew install pandoc")
    res = subprocess.run(["pandoc", "-f", fmt, "-t", "markdown", str(path)], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Pandoc extraction failed: {res.stderr}")
    return res.stdout.strip()


def extract_media(
    source_path: Union[str, Path],
    out_dir: Optional[Union[str, Path]] = None,
    char_threshold: int = 200,
    technical_pdf: bool = False,
    **kwargs,
) -> ExtractionResult:
    """Execute prioritized zero-token extraction ladder producing Staged Markdown."""
    if "mode" in kwargs and kwargs["mode"] == "technical":
        technical_pdf = True
    if "output_dir" in kwargs and out_dir is None:
        out_dir = kwargs["output_dir"]
    if "threshold" in kwargs:
        char_threshold = int(kwargs["threshold"])

    src_path = Path(source_path).resolve()
    if not src_path.is_file():
        raise FileNotFoundError(f"Source file not found: {source_path}")

    stem = src_path.stem
    base_out = Path(out_dir) if out_dir else DEFAULT_OUT_DIR
    out_folder = base_out / stem
    out_folder.mkdir(parents=True, exist_ok=True)
    images_dir = out_folder / "images"

    staged_md = out_folder / "staged.md"
    meta_json = out_folder / "metadata.json"

    suffix = src_path.suffix.lower()
    pages: list[ExtractedPage] = []
    attachments: list[Path] = []
    digital_pages = 0
    scanned_pages = 0
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    if suffix == ".pdf":
        fmt = "pdf"
        docling_used = False
        if technical_pdf:
            try:
                from docling.document_converter import DocumentConverter
                converter = DocumentConverter()
                result = converter.convert(str(src_path))
                split_pages = _split_docling_pages(result.document)
                if split_pages:
                    docling_used = True
                    pages.extend(split_pages)
                    digital_pages = len(split_pages)
                    raw_content = "\n\n---\n\n".join(
                        f"## Page {p.page_number} [Digital — {p.char_count} chars]\n"
                        f"<!-- page: {p.page_number} | type: docling | chars: {p.char_count} -->\n\n"
                        f"{p.text}"
                        for p in split_pages
                    )
            except Exception:
                docling_used = False

        if not docling_used:
            meta = get_pdf_metadata(src_path)
            total_pages = int(meta.get("Pages", 1))
            dpi = int(kwargs.get("dpi", 200))
            force_ocr = bool(kwargs.get("force_ocr", False))
            run_ocr = bool(kwargs.get("ocr", True))

            body_chunks = []
            for page_idx in range(1, total_pages + 1):
                if force_ocr:
                    text, char_count = "", 0
                else:
                    text, char_count = extract_page_text(src_path, page_idx)

                if char_count >= char_threshold and not force_ocr:
                    digital_pages += 1
                    pages.append(
                        ExtractedPage(
                            page_number=page_idx,
                            char_count=char_count,
                            text=text,
                            image_rel_path=None,
                        )
                    )
                    body_chunks.append(
                        f"## Page {page_idx} [Digital — {char_count} chars]\n"
                        f"<!-- page: {page_idx} | type: digital | chars: {char_count} -->\n\n"
                        f"{text}"
                    )
                else:
                    scanned_pages += 1
                    img_path = rasterize_page(src_path, page_idx, images_dir, stem, dpi=dpi)
                    attachments.append(img_path)
                    rel_img = f"images/{img_path.name}"
                    ocr_text = ocr_image(img_path) if run_ocr else ""
                    combined_page_text = "\n\n".join(part for part in (text, ocr_text) if part)
                    pages.append(
                        ExtractedPage(
                            page_number=page_idx,
                            char_count=char_count,
                            text=combined_page_text,
                            image_rel_path=rel_img,
                        )
                    )
                    chunk_lines = [
                        f"## Page {page_idx} [Scanned / Visual — {char_count} chars]",
                        f"<!-- page: {page_idx} | type: scanned | chars: {char_count} -->",
                        "",
                        f"> [!warning] Scanned or diagram page detected (< {char_threshold} characters).",
                        f"![Page {page_idx}]({rel_img})",
                    ]
                    if combined_page_text:
                        chunk_lines.extend(["", combined_page_text])
                    body_chunks.append("\n".join(chunk_lines))

            raw_content = "\n\n---\n\n".join(body_chunks)

    elif is_transcript_file(src_path):
        fmt = "transcript"
        raw_content, duration_sec = extract_transcript(src_path)
        char_count = len(raw_content)
        pages.append(ExtractedPage(page_number=1, char_count=char_count, text=raw_content, image_rel_path=None))
        digital_pages = 1

    elif suffix in [".txt", ".md", ".markdown"]:
        fmt = "text/markdown"
        raw_content = extract_text_file(src_path)
        char_count = len(raw_content)
        pages.append(ExtractedPage(page_number=1, char_count=char_count, text=raw_content, image_rel_path=None))
        digital_pages = 1

    elif suffix in [".epub", ".docx", ".html", ".htm", ".rtf"]:
        fmt = suffix.lstrip(".")
        raw_content = extract_via_pandoc(src_path, fmt)
        char_count = len(raw_content)
        pages.append(ExtractedPage(page_number=1, char_count=char_count, text=raw_content, image_rel_path=None))
        digital_pages = 1

    else:
        fmt = suffix.lstrip(".") or "raw"
        raw_content = extract_text_file(src_path)
        char_count = len(raw_content)
        pages.append(ExtractedPage(page_number=1, char_count=char_count, text=raw_content, image_rel_path=None))
        digital_pages = 1

    sanitized_content = sanitize_text(raw_content)
    word_count = len(sanitized_content.split())
    tokens = estimate_tokens(word_count)
    chapter_markers = detect_chapter_markers(sanitized_content)

    frontmatter = f"""---
type: staged-ingest
source: {src_path}
stem: {stem}
format: {fmt}
mode: {"technical" if technical_pdf else "text"}
total_pages: {len(pages)}
digital_pages: {digital_pages}
scanned_pages: {scanned_pages}
char_threshold: {char_threshold}
word_count: {word_count}
estimated_tokens: {tokens}
extracted_at: {now_iso}
---

# Staged Ingest: {stem}

{sanitized_content}
"""
    staged_md.write_text(frontmatter, encoding="utf-8")

    meta_data = {
        "source": str(src_path),
        "stem": stem,
        "format": fmt,
        "mode": "technical" if technical_pdf else "text",
        "total_pages": len(pages),
        "digital_pages": digital_pages,
        "scanned_pages": scanned_pages,
        "char_threshold": char_threshold,
        "word_count": word_count,
        "estimated_tokens": tokens,
        "chapter_markers": chapter_markers,
        "attachments": [str(a) for a in attachments],
        "extracted_at": now_iso,
        "staged_file": str(staged_md),
    }
    meta_json.write_text(json.dumps(meta_data, indent=2), encoding="utf-8")

    return ExtractionResult(
        source_path=src_path,
        staged_markdown_path=staged_md,
        total_pages=len(pages),
        digital_pages=digital_pages,
        scanned_pages=scanned_pages,
        attachments=attachments,
        pages=pages,
        metadata_path=meta_json,
    )


def main():
    parser = argparse.ArgumentParser(description="Modular Media Extractor Ladder for field-kit")
    parser.add_argument("source", nargs="?", help="Path to input media (PDF, EPUB, DOCX, text, transcript, etc.)")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUT_DIR), help="Directory to store staged extraction")
    parser.add_argument("--mode", choices=["text", "technical"], default="text", help="Extraction mode (text or technical)")
    parser.add_argument("--threshold", type=int, default=200, help="Character count threshold per page to qualify as digital (default: 200)")
    parser.add_argument("--probe", action="store_true", help="Probe system tool ladder readiness")
    parser.add_argument("--json", action="store_true", help="Output results in machine-readable JSON")

    args = parser.parse_args()

    if args.probe:
        res = run_probe()
        if args.json:
            print(json.dumps(res, indent=2))
        return 0

    if not args.source:
        parser.print_help()
        return 1

    result = extract_media(
        source_path=args.source,
        out_dir=Path(args.output_dir),
        char_threshold=args.threshold,
        technical_pdf=(args.mode == "technical"),
    )
    if args.json:
        print(json.dumps({
            "status": "success",
            "staged_file": str(result.staged_markdown_path),
            "metadata_file": str(result.metadata_path),
            "total_pages": result.total_pages,
            "digital_pages": result.digital_pages,
            "scanned_pages": result.scanned_pages,
            "attachments": [str(a) for a in result.attachments],
        }))
    else:
        print(f"Staged ingest complete:\n  Staged -> {result.staged_markdown_path}\n  Meta   -> {result.metadata_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
