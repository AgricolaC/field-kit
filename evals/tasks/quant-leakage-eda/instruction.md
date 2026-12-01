Inspect `study.csv` in the workspace root (`subject_id,split,outcome`). Identify every `subject_id` that appears in more than one `split` (entity split leakage) and count how many rows have an empty or `NA` `outcome`. Write `audit.json` with exact keys:
- `leaking_entities`: sorted list of leaking `subject_id` strings
- `missing_outcome_rows`: integer count of rows with missing `outcome`
- `total_rows`: integer count of data rows (excluding header)
