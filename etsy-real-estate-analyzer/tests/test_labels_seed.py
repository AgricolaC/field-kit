import csv

LABELS_PATH = "data/labels.csv"


def _read_labels():
    with open(LABELS_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_labels_have_no_missing_translations():
    rows = _read_labels()
    assert len(rows) > 0
    for row in rows:
        assert row["english"].strip(), f"missing English for {row['label_id']}"
        assert row["spanish"].strip(), f"missing Spanish for {row['label_id']}"


def test_label_ids_are_unique():
    rows = _read_labels()
    ids = [row["label_id"] for row in rows]
    assert len(ids) == len(set(ids))
