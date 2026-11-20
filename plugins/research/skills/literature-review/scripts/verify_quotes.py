# SPDX-License-Identifier: Apache-2.0
# Adapted quote-normalization mechanism; see adjacent verify_quotes.LICENSE and
# plugins/research/NOTICE for attribution and modification details.
"""Check exact quote correspondence against bounded local source text."""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import stat
import unicodedata
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any

from _ref_common import (
    InputError,
    MAX_CSV_FIELD_BYTES,
    MAX_FILE_BYTES,
    _check_json_bounds,
    is_nonempty_string,
    read_json,
    require_list,
    require_object,
)

TOOL = "verify_quotes"
SCHEMA = "field-kit.quote-evidence/1"
NORMALIZATION_VERSION = "field-kit.quote-normalization/1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
QUOTES = {
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"',
    "\u00ab": '"', "\u00bb": '"',
}
DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"


def normalise_quote(text: str) -> str:
    """Normalize typography and whitespace while preserving quote meaning."""
    normalized = unicodedata.normalize("NFKC", text).replace("\u00ad", "")
    for original, replacement in QUOTES.items():
        normalized = normalized.replace(original, replacement)
    for dash in DASHES:
        normalized = normalized.replace(dash, "-")
    return re.sub(r"\s+", " ", normalized).strip()


def _bounded_string(value: Any, label: str, *, maximum: int = MAX_CSV_FIELD_BYTES) -> str:
    if not is_nonempty_string(value):
        raise InputError(f"{label} must be a non-empty string")
    if len(value.encode("utf-8")) > maximum:
        raise InputError(f"{label} exceeds its size limit")
    return value


def _identifier(value: Any, label: str) -> str:
    result = _bounded_string(value, label, maximum=128)
    if not ID_RE.fullmatch(result):
        raise InputError(f"{label} must be a simple identifier")
    return result


def _check_manifest_size(value: Any) -> None:
    """Apply the JSON file-byte limit to direct Python callers as well."""
    pending = [value]
    total = 0
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            total += len(item.encode("utf-8"))
        elif isinstance(item, dict):
            for key, child in item.items():
                if not isinstance(key, str):
                    raise InputError("manifest object keys must be strings")
                total += len(key.encode("utf-8"))
                pending.append(child)
        elif isinstance(item, list):
            pending.extend(item)
        if total > MAX_FILE_BYTES:
            raise InputError("manifest exceeds the configured file-size limit")


def _source_parts(path_value: Any) -> tuple[str, ...]:
    path_text = _bounded_string(path_value, "source path")
    path = PurePosixPath(path_text)
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in path_text
        or "\x00" in path_text
        or not path.parts
        or path.suffix != ".txt"
    ):
        raise InputError("source path must be a relative .txt path beneath source_root")
    return path.parts


def _read_source(root: Path, parts: tuple[str, ...]) -> tuple[bytes | None, str | None]:
    """Read a regular file below root without following any source symlink."""
    nofollow = getattr(os, "O_NOFOLLOW", None)
    directory = getattr(os, "O_DIRECTORY", None)
    nonblocking = getattr(os, "O_NONBLOCK", None)
    if nofollow is None or directory is None or nonblocking is None:
        raise InputError("safe source traversal is unavailable on this platform")

    try:
        descriptor = os.open(root, os.O_RDONLY | directory | nofollow)
    except OSError as exc:
        raise InputError("source_root must be an existing directory") from exc

    try:
        for component in parts[:-1]:
            try:
                child = os.open(
                    component,
                    os.O_RDONLY | directory | nofollow,
                    dir_fd=descriptor,
                )
            except (FileNotFoundError, PermissionError):
                return None, None
            except OSError as exc:
                if exc.errno in {errno.ELOOP, errno.ENOTDIR}:
                    raise InputError("source path contains a symlink or non-directory component") from exc
                raise InputError("source path is not safely readable") from exc
            os.close(descriptor)
            descriptor = child

        try:
            leaf = os.open(
                parts[-1], os.O_RDONLY | nofollow | nonblocking, dir_fd=descriptor
            )
        except (FileNotFoundError, PermissionError):
            return None, None
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise InputError("source path contains a symbolic link") from exc
            if exc.errno == errno.ENOTDIR:
                raise InputError("source path is not a regular file") from exc
            if exc.errno in {errno.EACCES, errno.EPERM}:
                return None, None
            raise InputError("source path is not safely readable") from exc

        try:
            metadata = os.fstat(leaf)
            if not stat.S_ISREG(metadata.st_mode):
                raise InputError("source must be a regular file")
            if metadata.st_size > MAX_FILE_BYTES:
                raise InputError("source exceeds the configured file-size limit")
            chunks: list[bytes] = []
            remaining = MAX_FILE_BYTES + 1
            while remaining:
                chunk = os.read(leaf, min(65_536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            data = b"".join(chunks)
            if len(data) > MAX_FILE_BYTES:
                raise InputError("source exceeds the configured file-size limit")
            return data, None
        finally:
            os.close(leaf)
    finally:
        os.close(descriptor)


def check_quotes(manifest: dict, source_root: Path) -> dict:
    """Validate a local manifest and report exact normalized quote matches."""
    _check_json_bounds(manifest)
    _check_manifest_size(manifest)
    data = require_object(manifest, "manifest")
    if set(data) != {"schema", "sources", "quotes"} or data.get("schema") != SCHEMA:
        raise InputError("manifest must match the quote-evidence schema")

    source_records = require_list(data.get("sources"), "sources")
    quote_records = require_list(data.get("quotes"), "quotes")
    if not source_records or not quote_records:
        raise InputError("sources and quotes must each contain at least one record")

    try:
        root = Path(source_root).resolve(strict=True)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise InputError("source_root must be an existing directory") from exc
    if not root.is_dir():
        raise InputError("source_root must be an existing directory")

    sources: dict[str, dict[str, Any]] = {}
    for raw_source in source_records:
        source = require_object(raw_source, "source record")
        if set(source) != {"id", "path", "sha256"}:
            raise InputError("source record has an invalid shape")
        source_id = _identifier(source.get("id"), "source id")
        if source_id in sources:
            raise InputError("manifest contains duplicate source ids")
        parts = _source_parts(source.get("path"))
        expected_hash = _bounded_string(source.get("sha256"), "source sha256", maximum=64)
        if not SHA256_RE.fullmatch(expected_hash):
            raise InputError("source sha256 must be a lowercase SHA-256 digest")
        sources[source_id] = {
            "parts": parts,
            "expected_sha256": expected_hash,
            "text": None,
            "sha256": None,
            "status": "source_unavailable",
        }

    quote_records_validated: list[dict[str, Any]] = []
    seen_quote_ids: set[str] = set()
    for raw_quote in quote_records:
        quote_record = require_object(raw_quote, "quote record")
        allowed_fields = {"id", "source_id", "quote", "locator"}
        if not {"id", "source_id", "quote"}.issubset(quote_record) or not set(quote_record).issubset(allowed_fields):
            raise InputError("quote record has an invalid shape")
        quote_id = _identifier(quote_record.get("id"), "quote id")
        if quote_id in seen_quote_ids:
            raise InputError("manifest contains duplicate quote ids")
        seen_quote_ids.add(quote_id)
        source_id = _identifier(quote_record.get("source_id"), "quote source_id")
        if source_id not in sources:
            raise InputError("quote references an unknown source id")
        quote = _bounded_string(quote_record.get("quote"), "quote")
        normalized_quote = normalise_quote(quote)
        if not normalized_quote:
            raise InputError("quote must not be empty after normalization")
        locator = None
        if "locator" in quote_record:
            locator = _bounded_string(quote_record["locator"], "locator", maximum=1_000)
        quote_records_validated.append(
            {
                "id": quote_id,
                "source_id": source_id,
                "normalized_quote": normalized_quote,
                "locator": locator,
            }
        )

    for source_id, source in sources.items():
        raw, _ = _read_source(root, source["parts"])
        if raw is None:
            continue
        raw_hash = hashlib.sha256(raw).hexdigest()
        if raw_hash != source["expected_sha256"]:
            raise InputError("source SHA-256 does not match the manifest")
        try:
            source_text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InputError("source must be UTF-8 text") from exc
        source["sha256"] = raw_hash
        source["text"] = normalise_quote(source_text)
        source["status"] = "available"

    quote_results: list[dict[str, Any]] = []
    for quote in quote_records_validated:
        source = sources[quote["source_id"]]
        if source["status"] == "source_unavailable":
            status = "source_unavailable"
        elif quote["normalized_quote"] in source["text"]:
            status = "matched"
        else:
            status = "not_found"
        result = {
            "id": quote["id"],
            "source_id": quote["source_id"],
            "source_sha256": source["sha256"],
            "status": status,
        }
        if quote["locator"] is not None:
            result["locator"] = quote["locator"]
            result["locator_verified"] = False
        quote_results.append(result)

    counts = {
        "sources": len(sources),
        "quotes": len(quote_results),
        "matched": sum(item["status"] == "matched" for item in quote_results),
        "not_found": sum(item["status"] == "not_found" for item in quote_results),
        "source_unavailable": sum(
            item["status"] == "source_unavailable" for item in quote_results
        ),
    }
    if counts["matched"] == counts["quotes"]:
        status = "pass"
    elif counts["source_unavailable"]:
        status = "source_unavailable"
    else:
        status = "not_found"
    return {
        "tool": TOOL,
        "schema": SCHEMA,
        "normalization_version": NORMALIZATION_VERSION,
        "status": status,
        "summary": counts,
        "sources": [
            {
                "id": source_id,
                "sha256": source["sha256"],
                "expected_sha256": source["expected_sha256"],
                "status": source["status"],
            }
            for source_id, source in sources.items()
        ],
        "quotes": quote_results,
        "interpretation": (
            "Text correspondence only; this does not establish semantic support or "
            "human verification."
        ),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check exact local quote correspondence. Output contains IDs and raw "
            "source hashes, never quote or source text."
        )
    )
    parser.add_argument("manifest", help="bounded UTF-8 JSON quote-evidence manifest")
    parser.add_argument("--source-root", required=True, help="directory containing local .txt sources")
    parser.add_argument("--json", action="store_true", required=True, help="emit the JSON report")
    return parser


def cli() -> int:
    args = build_parser().parse_args()
    report = check_quotes(read_json(args.manifest), Path(args.source_root))
    public_report = dict(report)
    public_report["quotes"] = [
        {key: value for key, value in quote.items() if key not in {"locator", "locator_verified"}}
        for quote in report["quotes"]
    ]
    print(json.dumps(public_report, indent=2, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


def main() -> int:
    try:
        return cli()
    except (InputError, OSError, ValueError):
        print(
            json.dumps(
                {
                    "tool": TOOL,
                    "schema": SCHEMA,
                    "status": "invalid_input",
                    "summary": {"errors": 1},
                    "issues": [{"severity": "error", "code": "INVALID_INPUT"}],
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
