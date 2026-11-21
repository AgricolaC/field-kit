---
name: timesfm
description: "Zero-shot time series forecasting using Google's TimesFM foundation model. Use for univariate and multivariate time series forecasting without task-specific training, quantile forecasts (10th to 90th percentiles), long-horizon predictions, covariate integration, and automated forecasting pipelines on CPU or GPU."
disable-model-invocation: true
---

# TimesFM Forecasting

Zero-shot foundation model for time series forecasting (Google Research), producing point estimates and quantile intervals (10th-90th percentiles) without task-specific fine-tuning.

---

## Invariants

1. **Contract before forecasting.** Fix sampling frequency, context length, horizon, missing-value handling, and evaluation holdout before running the model.
2. **Provenance output always.** Record exact `timesfm` version, Hugging Face checkpoint ID, backend (`cpu`/`gpu`), `ForecastConfig` parameters, and preflight report.
3. **Fail visible, not plausible.** Run `check_system.py` before forecasting. Never pass irregularly sampled series silently; never report uncalibrated nominal quantiles as verified coverage without held-out calibration.

---

## Operating Protocol

1. **System & Backend Preflight**: Run `scripts/check_system.py` first to verify PyTorch/JAX backend, memory/VRAM, and checkpoint cache. Fall back to CPU when GPU is absent.
2. **Context Window**: Supply at least $3\times$-$5\times$ the forecast horizon in historical context (e.g., $\ge 60$ steps for a 12-step horizon) so periodic structure is visible.
3. **Regular Sampling**: TimesFM expects uniformly sampled series. Resample and handle missing timestamps explicitly (documenting interpolation/fill rules).
4. **Quantile Uncertainty**: Report 10th-90th quantile bands alongside point/median forecasts and verify checkpoint quantile-index mapping against the pinned `timesfm` release.

---

## Verified CLI Tool Suite (`scripts/`)

Run any script with `--help` for full options.

| Stage | Command | Action |
|---|---|---|
| **System Preflight** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/timesfm/scripts/check_system.py" --model v2.5 --json` | Audits Python, PyTorch/JAX, CUDA/MPS memory, and model cache |
| **Forecast CSV** | `python3 "${CLAUDE_PLUGIN_ROOT}/skills/timesfm/scripts/forecast_csv.py" series.csv --horizon 24 --output forecast.csv` | Generates point estimates and quantile intervals (`--date-col`, `--value-cols`, `--format json`) |

---

## Quick Reference Pattern (TimesFM 2.5 PyTorch)

```python
import timesfm
import torch

torch.set_float32_matmul_precision("high")
model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
model.compile(
    timesfm.ForecastConfig(
        max_context=1024,
        max_horizon=256,
        normalize_inputs=True,
        use_continuous_quantile_head=True,
        force_flip_invariance=True,
        infer_is_positive=True,
        fix_quantile_crossing=True,
    )
)
point_forecast, quantile_forecast = model.forecast(horizon=24, inputs=[historical_series])
```

Verify exact API signatures for your installed `timesfm` version in [`references/api_reference.md`](references/api_reference.md).

---

## Reference Guides

- [`references/api_reference.md`](references/api_reference.md): Class APIs, parameters, context lengths, and checkpoint specs.
- [`references/data_preparation.md`](references/data_preparation.md): Resampling irregular series, missing-value strategies, and covariates.
- [`references/output_and_config.md`](references/output_and_config.md): Output schemas, `ForecastConfig`, and quantile-index mapping.
- [`references/performance_tuning.md`](references/performance_tuning.md): Batching, GPU/MPS acceleration, and precision trade-offs.
- [`references/system_requirements.md`](references/system_requirements.md): RAM/VRAM footprints and dependency versions.
- [`references/workflows.md`](references/workflows.md): Covariates (XReg), anomaly detection, and rolling backtests.
- [`references/examples_and_validation.md`](references/examples_and_validation.md): Validation protocols and reference examples in `examples/`.

---

## Downstream Handoffs

- Quantitative diagnostics & statistical evaluation: [`research:quant`](../quant/SKILL.md)
- Publication figures: [`research:publish`](../publish/SKILL.md)
- Knowledge ingestion & synthesis: [`vault:ingest`](../../../vault/skills/ingest/SKILL.md), [`vault:learn`](../../../vault/skills/learn/SKILL.md)
