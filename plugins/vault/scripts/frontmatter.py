#!/usr/bin/env python3
"""Read YAML frontmatter from a vault note.

Standard library only, so it can be projected below the Audit Floor
(ADR-0013). PyYAML is used when importable; a line-based parser covers
the common key: value and list shapes otherwise.
"""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

try:
    import yaml
except ImportError:
    yaml = None


@dataclass
class NoteHeader:
    frontmatter: Dict[str, Any]
    body_offset: int
    raw_frontmatter: str = ""


def _lightweight_yaml_fallback(fm_text: str) -> Dict[str, Any]:
    """Lightweight fallback parser for YAML frontmatter key-value and list pairs."""
    data: Dict[str, Any] = {}
    current_key = None
    in_list = False
    list_items: List[Any] = []

    for line in fm_text.splitlines():
        line_clean = line.strip()
        if not line_clean or line_clean.startswith("#"):
            continue

        if line_clean.startswith("- ") and current_key:
            in_list = True
            list_items.append(line_clean[2:].strip().strip('"').strip("'"))
            continue
        elif in_list:
            data[current_key] = list_items
            current_key = None
            in_list = False
            list_items = []

        if ":" in line_clean:
            key, _, val = line_clean.partition(":")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if val:
                data[key] = val
            else:
                current_key = key

    if in_list and current_key:
        data[current_key] = list_items

    return data


def _parse_yaml(fm_text: str) -> Dict[str, Any]:
    """Parses YAML text using PyYAML if available, falling back to lightweight parser."""
    if not fm_text.strip():
        return {}
    if yaml is not None:
        try:
            parsed = yaml.safe_load(fm_text)
            if isinstance(parsed, dict):
                return parsed
            elif parsed is None:
                return {}
        except Exception:
            pass
    return _lightweight_yaml_fallback(fm_text)


def _parse_header_from_string(content: str, max_bytes: Optional[int] = None) -> NoteHeader:
    """Parses NoteHeader from markdown string."""
    if not content:
        return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")

    prefix_len = 0
    text = content
    if text.startswith("\ufeff"):
        prefix_len = 1
        text = text[1:]

    stripped_text = text.lstrip()
    leading_whitespace_len = len(text) - len(stripped_text)

    if not stripped_text.startswith("---"):
        return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")

    first_newline = stripped_text.find("\n")
    if first_newline == -1:
        return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")

    first_line = stripped_text[:first_newline].rstrip("\r")
    if first_line.strip() != "---":
        return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")

    fm_start = first_newline + 1

    search_limit = len(stripped_text)
    if max_bytes is not None and max_bytes > fm_start:
        search_limit = min(len(stripped_text), max_bytes)

    pattern = re.compile(r"^(---\s*|\.\.\.\s*)$", re.MULTILINE)

    match = None
    for m in pattern.finditer(stripped_text[:search_limit], fm_start):
        match = m
        break

    if match is None and search_limit < len(stripped_text):
        for m in pattern.finditer(stripped_text, fm_start):
            match = m
            break

    if match is None:
        return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")

    fm_text = stripped_text[fm_start : match.start()].rstrip("\r\n")
    delim_line_end = match.end()
    if delim_line_end < len(stripped_text) and stripped_text[delim_line_end] == "\r":
        delim_line_end += 1
    if delim_line_end < len(stripped_text) and stripped_text[delim_line_end] == "\n":
        delim_line_end += 1

    body_offset = prefix_len + leading_whitespace_len + delim_line_end
    fm_data = _parse_yaml(fm_text)

    return NoteHeader(
        frontmatter=fm_data,
        body_offset=body_offset,
        raw_frontmatter=fm_text,
    )


def _parse_header_from_file(path: Path, max_bytes: Optional[int] = 4096) -> NoteHeader:
    """Parses NoteHeader by streaming from file path."""
    with open(path, "r", encoding="utf-8", errors="ignore") as fp:
        if max_bytes is not None and max_bytes > 0:
            head = fp.read(max_bytes)
            stripped = head.lstrip("\ufeff").lstrip()
            if stripped.startswith("---"):
                hdr = _parse_header_from_string(head, max_bytes=None)
                if hdr.body_offset > 0:
                    return hdr
                # If closing delimiter was not found in head, read remaining content
                rest = fp.read()
                return _parse_header_from_string(head + rest, max_bytes=None)
            else:
                return NoteHeader(frontmatter={}, body_offset=0, raw_frontmatter="")
        else:
            content = fp.read()
            return _parse_header_from_string(content, max_bytes=None)


def parse_note_header(
    content_or_path: Union[str, Path],
    max_bytes: Optional[int] = 4096,
) -> NoteHeader:
    """
    Parses NoteHeader (frontmatter dict, body_offset, raw_frontmatter) from content or file path.
    Streaming and fast; supports PyYAML with lightweight fallback.
    """
    if isinstance(content_or_path, Path):
        p = content_or_path.resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Note does not exist: {p}")
        return _parse_header_from_file(p, max_bytes=max_bytes)
    elif isinstance(content_or_path, str):
        if "\n" not in content_or_path and not content_or_path.startswith("---"):
            p = Path(content_or_path)
            if p.is_file():
                return _parse_header_from_file(p.resolve(), max_bytes=max_bytes)
            elif "/" in content_or_path or "\\" in content_or_path or content_or_path.endswith((".md", ".markdown")):
                raise FileNotFoundError(f"Note does not exist: {p}")
        return _parse_header_from_string(content_or_path, max_bytes=max_bytes)
    else:
        raise TypeError(f"Expected str or Path, got {type(content_or_path).__name__}")


def strip_frontmatter(content: str) -> str:
    """Strips YAML frontmatter from markdown content."""
    if not content:
        return ""
    hdr = parse_note_header(content)
    if hdr.body_offset > 0:
        return content[hdr.body_offset:]
    return content
