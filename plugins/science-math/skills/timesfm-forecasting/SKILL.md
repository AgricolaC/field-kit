---
name: timesfm-forecasting
description: "Zero-shot time series forecasting using Google's TimesFM foundation model. Use for univariate and multivariate time series forecasting without task-specific training, quantile forecasts (10th to 90th percentiles), long-horizon predictions, covariate integration, and automated forecasting pipelines on CPU or GPU."
disable-model-invocation: true
---

# TimesFM Forecasting

Zero-shot foundation model for time series forecasting developed by Google Research, producing point estimates and calibrated quantile intervals (10th–90th percentiles) without model fine-tuning.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **System & Backend Preflight**: Run `check_system.py` before forecasting. Verify PyTorch/JAX backend, CUDA availability, and memory constraints. Use CPU backend when GPU is absent.
2. **Context Window Requirement**: Supply at least $3\times$ to $5\times$ the forecasting horizon in historical context (e.g. for a 12-step forecast, provide $\ge 60$ historical time steps) to enable periodic pattern recognition.
3. **Data Quality & Regularity**: TimesFM expects uniformly sampled series. Handle missing timestamps explicitly (forward-fill or interpolation); never pass series with irregular gaps.
4. **Quantile Uncertainty**: Always utilize the 10th and 90th prediction intervals rather than relying solely on the mean forecast.

---

## Bundled CLI Tool Suite (`scripts/`; run from your project directory)

| Stage | Command | Action |
|---|---|---|
| **System Check** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/timesfm-forecasting/scripts/check_system.py"` | Audits PyTorch/JAX installation, CUDA memory, and model cache |
| **Forecast CSV** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/timesfm-forecasting/scripts/forecast_csv.py" series.csv --horizon 24 --output forecast.csv` | Generates point estimates and 10–90% quantile intervals from CSV |

---

## Quick Reference Pattern

```python
import timesfm

# 1. Initialize foundation model
tfm = timesfm.TimesFm(
    hparams=timesfm.TimesFmHparams(
        context_len=512,
        horizon_len=128,
        input_patch_len=32,
        output_patch_len=128,
        num_layers=20,
        model_dims=1280
    ),
    checkpoint=timesfm.TimesFmCheckpoint(category="pytorch")
)
tfm.load_from_checkpoint()

# 2. Compile forecast on uniform context series
point_forecast, quantile_forecast = tfm.forecast(
    inputs=[historical_series],
    freq=[0] # 0 = high frequency / generic
)

# 3. Extract 50th percentile (median) and uncertainty bands
median_prediction = quantile_forecast[0, :, 5] # 50th percentile
p10 = quantile_forecast[0, :, 1]
p90 = quantile_forecast[0, :, 9]
```

---

## Reference Guides

- [`references/api_reference.md`](references/api_reference.md) — Class APIs, parameters, context lengths, checkpoint specifications.
- [`references/data_preparation.md`](references/data_preparation.md) — Normalization, resampling irregular series, calendar features.
- [`references/output_and_config.md`](references/output_and_config.md) — Formatting CSV/JSON output schemas and quantile mappings.
- [`references/performance_tuning.md`](references/performance_tuning.md) — Batching, GPU acceleration, FP16 vs BF16 precision.
- [`references/system_requirements.md`](references/system_requirements.md) — RAM/VRAM footprint, dependency versions.
- [`references/workflows.md`](references/workflows.md) — Integrating covariates and multi-step evaluation loops.

---

## Vault Integration

Downstream forecast models, prediction intervals, and trend projections feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
