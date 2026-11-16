"""Fetch public benchmark data for the models field-kit delegates to.

Sources, all keyless and published for download:
  epoch      Epoch AI Benchmarking Hub ZIP of CSVs (CC BY 4.0). Effort level per row.
  benchlm    BenchLM JSON exports (CC BY-NC 4.0, personal use). One row per model,
             effort not stated; includes Artificial Analysis evaluations.
  livebench  Latest public LiveBench table on GitHub. Effort level in the model name.

Artificial Analysis is deliberately absent: its Terms of Use forbid automated
scraping. Use its free API with a key, or copy its chart tables by hand.

Writes, under $STATE/benchmarks/ (see subagent_gate.state_dir for $STATE):
  raw/<date>/...   the downloaded files, untouched, so every number can be traced
  scores.csv       one row per (source, benchmark, model, effort) for MODELS
and prints coverage per source, including models a source does not have.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

MODELS = (
    "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2",
    "gemini-4-hydrogen", "gemini-4-argon", "gemini-4-carbon",
)
EFFORTS = ("low", "medium", "high", "xhigh", "max")
_MODEL = re.compile(r"(" + "|".join(re.escape(m) for m in MODELS) + r")(?![0-9])")
_NOISE = {"effort", "thinking", "reasoning", ""}

EPOCH_ZIP = "https://epoch.ai/data/benchmark_data.zip"
BENCHLM_MODELS = "https://www.benchlm.ai/data/models.json"
LIVEBENCH_LIST = "https://api.github.com/repos/LiveBench/livebench.github.io/contents/public"
LIVEBENCH_RAW = "https://raw.githubusercontent.com/LiveBench/livebench.github.io/main/public/{name}"
USER_AGENT = "field-kit-benchmarks/1"

# For Epoch files that benchmark_metadata.csv does not list: the first of
# these columns present is the score.
EPOCH_SCORE_COLUMNS = ("Main score", "Best score (across scorers)", "Score", "Accuracy", "Performance",
                       "Pass@1 score", "Percent correct", "GDP.pdf score", "Arena Score", "mean_score")
EPOCH_SKIP = {"benchmark_metadata.csv", "model_metadata.csv"}

FIELDS = ("source", "benchmark", "model", "effort", "variant", "score", "scale", "raw_model", "license")
LICENSES = {"epoch": "CC BY 4.0 (Epoch AI)", "benchlm": "CC BY-NC 4.0 (BenchLM.ai)", "livebench": "LiveBench"}


def canonical(raw: str, effort_hint: str = ""):
    """(model, effort, variant) for one of MODELS, else None.

    Accepts the spellings the sources use: claude-opus-5-5_medium,
    claude-fable-5-2-high, Claude Fable 5.2 (xhigh), claude-sonnet-5-5-xhigh-effort."""
    norm = re.sub(r"[\s.]+", "-", raw.strip().lower())
    m = _MODEL.search(norm)
    if not m:
        return None
    tokens = [t for t in re.split(r"[-_(),]+", norm[m.end():]) if t not in _NOISE]
    hint = effort_hint.strip().lower()
    effort = hint if hint in EFFORTS else next((t for t in tokens if t in EFFORTS), "unspecified")
    variant = "-".join(t for t in tokens if t != effort)
    return m.group(1), effort, variant


def _row(source, benchmark, hit, score, scale, raw_model):
    model, effort, variant = hit
    return {"source": source, "benchmark": benchmark, "model": model, "effort": effort,
            "variant": variant, "score": score, "scale": scale, "raw_model": raw_model,
            "license": LICENSES[source]}


def epoch_rows(zip_bytes: bytes, unread: list[str] | None = None) -> list[dict]:
    """Rows from every Epoch CSV. Files listed in benchmark_metadata.csv use
    its score column; the rest use EPOCH_SCORE_COLUMNS. A file holding our
    models whose score column cannot be found is named in `unread`."""
    rows = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        names = {Path(n).name: n for n in z.namelist() if n.endswith(".csv")}
        meta = {b["source_file"]: b for b in csv.DictReader(io.TextIOWrapper(z.open(names["benchmark_metadata.csv"]), "utf-8"))}
        for file, name in sorted(names.items()):
            if file in EPOCH_SKIP:
                continue
            reader = csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8", errors="replace"))
            bench = meta.get(file)
            if bench:
                label, column, scale = bench["benchmark"], bench["score_column"], bench.get("scale", "")
            else:
                label = file.removesuffix(".csv").removesuffix("_external")
                column = next((c for c in EPOCH_SCORE_COLUMNS if c in (reader.fieldnames or [])), None)
                scale = ""
            found = False
            for rec in reader:
                raw = rec.get("Model version") or ""
                hit = canonical(raw, rec.get("Reasoning effort") or rec.get("Reasoning level") or "")
                if not hit:
                    continue
                found = True
                score = rec.get(column) if column else None
                if score not in (None, ""):
                    rows.append(_row("epoch", label, hit, score, scale, raw))
            if found and column is None and unread is not None:
                unread.append(file)
    return rows


def benchlm_rows(models_json: bytes) -> list[dict]:
    rows = []
    for item in json.loads(models_json).get("items", []):
        hit = canonical(item.get("slug", ""))
        if not hit:
            continue
        for category, scores in (item.get("benchmarks") or {}).items():
            for key, score in (scores or {}).items():
                if score is not None:
                    rows.append(_row("benchlm", f"{category}/{key}", hit, score, "", item["slug"]))
    return rows


def livebench_rows(table_csv: str, release: str) -> list[dict]:
    rows = []
    for rec in csv.DictReader(io.StringIO(table_csv)):
        raw = rec.pop("model", "")
        hit = canonical(raw)
        if not hit:
            continue
        for task, score in rec.items():
            if score not in (None, ""):
                rows.append(_row("livebench", f"{release}/{task}", hit, score, "100", raw))
    return rows


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def latest_livebench() -> tuple[str, str]:
    names = [f["name"] for f in json.loads(_get(LIVEBENCH_LIST)) if re.fullmatch(r"table_\d{4}_\d{2}_\d{2}\.csv", f["name"])]
    name = max(names)
    return name, _get(LIVEBENCH_RAW.format(name=name)).decode("utf-8", "replace")


def coverage(rows: list[dict]) -> list[str]:
    lines = []
    for source in LICENSES:
        mine = [r for r in rows if r["source"] == source]
        have = sorted({r["model"] for r in mine})
        missing = [m for m in MODELS if m not in have]
        lines.append(f"{source}: {len(mine)} rows, {len({r['benchmark'] for r in mine})} benchmarks; "
                     f"missing: {', '.join(missing) or 'none'}")
    return lines


def state_dir() -> Path:
    if os.environ.get("FIELD_KIT_STATE"):
        return Path(os.environ["FIELD_KIT_STATE"])
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "field-kit"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=None, help="default: $STATE/benchmarks")
    args = parser.parse_args(argv)
    out = args.out or state_dir() / "benchmarks"
    raw_dir = out / "raw" / time.strftime("%Y-%m-%d")
    raw_dir.mkdir(parents=True, exist_ok=True)

    rows, failures, unread = [], [], []
    steps = (
        ("epoch", lambda: _save(raw_dir / "epoch-benchmark_data.zip", _get(EPOCH_ZIP),
                                lambda data: epoch_rows(data, unread))),
        ("benchlm", lambda: _save(raw_dir / "benchlm-models.json", _get(BENCHLM_MODELS), benchlm_rows)),
        ("livebench", lambda: _livebench(raw_dir)),
    )
    for source, step in steps:
        try:
            rows.extend(step())
        except Exception as exc:  # one source failing must not hide the others
            failures.append(f"{source}: fetch failed: {exc}")

    rows.sort(key=lambda r: (r["model"], r["benchmark"], r["effort"], r["source"]))
    with open(out / "scores.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    if unread:
        failures.append(f"epoch: no known score column in {', '.join(unread)}; add it to EPOCH_SCORE_COLUMNS")
    for line in coverage(rows) + failures:
        print(f"fetch-benchmarks: {line}")
    print(f"fetch-benchmarks: wrote {len(rows)} rows to {out / 'scores.csv'}; raw files in {raw_dir}")
    return 1 if failures else 0


def _save(path: Path, data: bytes, parse) -> list[dict]:
    path.write_bytes(data)
    return parse(data)


def _livebench(raw_dir: Path) -> list[dict]:
    name, text = latest_livebench()
    (raw_dir / f"livebench-{name}").write_text(text)
    return livebench_rows(text, name.removeprefix("table_").removesuffix(".csv").replace("_", "-"))


if __name__ == "__main__":
    sys.exit(main())
