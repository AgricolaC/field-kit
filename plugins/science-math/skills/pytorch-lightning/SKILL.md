---
name: pytorch-lightning
description: "Structure, scale, and train PyTorch models with PyTorch Lightning. Use for organizing deep learning code into LightningModule and LightningDataModule, multi-GPU and distributed training (DDP, FSDP, DeepSpeed), mixed precision (16-bit, bfloat16), callbacks (early stopping, checkpointing), gradient accumulation, and learning rate scheduling."
disable-model-invocation: true
---

# PyTorch Lightning

Deep learning scaffolding framework decoupling research code from engineering boilerplate, providing modular `LightningModule` architectures, reproducible `LightningDataModule` pipelines, and multi-GPU distributed training (DDP, FSDP).

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Strict Seam Separation**:
   - `LightningModule`: Model architecture, forward pass, loss computation, optimizer/scheduler setup. Zero data-loading or device-transfer code (`.to(device)` is forbidden).
   - `LightningDataModule`: Downloads, transforms, train/val/test splits, DataLoader instantiations.
   - `Trainer`: Hardware configuration, distributed strategy, gradient clipping, precision, callbacks.
2. **Distributed Data Parallel (DDP) Invariant**: When computing validation metrics in distributed runs, use TorchMetrics with `sync_dist=True` to compute correct all-reduced metrics across ranks.
3. **Reproducibility Contract**: Set seeds deterministically at entry using `lightning.pytorch.seed_everything(seed, workers=True)`.
4. **Checkpointing & Early Stopping**: Always configure `ModelCheckpoint` monitoring a validation metric with `mode="min"` or `mode="max"`.

---

## Quick Reference Pattern

```python
import lightning.pytorch as pl
import torch
import torch.nn as nn
from torchmetrics.classification import BinaryAccuracy

class LitClassifier(pl.LightningModule):
    def __init__(self, lr=1e-3):
        super().__init__()
        self.save_hyperparameters()
        self.net = nn.Sequential(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1))
        self.criterion = nn.BCEWithLogitsLoss()
        self.train_acc = BinaryAccuracy()
        self.val_acc = BinaryAccuracy()

    def training_step(self, batch, batch_idx):
        x, y = batch
        logits = self.net(x).squeeze(-1)
        loss = self.criterion(logits, y.float())
        self.train_acc(logits, y)
        self.log("train_loss", loss, prog_bar=True)
        self.log("train_acc", self.train_acc, prog_bar=True)
        return loss

    def validation_step(self, batch, batch_idx):
        x, y = batch
        logits = self.net(x).squeeze(-1)
        loss = self.criterion(logits, y.float())
        self.val_acc(logits, y)
        self.log("val_loss", loss, prog_bar=True, sync_dist=True)
        self.log("val_acc", self.val_acc, prog_bar=True, sync_dist=True)

    def configure_optimizers(self):
        return torch.optim.AdamW(self.parameters(), lr=self.hparams.lr)
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/template_lightning_module.py`: Generates complete LightningModule skeleton with metric logging.
- `scripts/template_datamodule.py`: Generates boilerplate for multi-worker DataModules.
- `scripts/quick_trainer_setup.py`: Configures standard Trainer flags for CPU, single-GPU, or DDP runs.

---

## Reference Guides

- [`references/lightning_module.md`](references/lightning_module.md) — Hooks, forward vs training_step, optimizer configuration.
- [`references/data_module.md`](references/data_module.md) — prepare_data vs setup, workers, pin_memory, transforms.
- [`references/trainer.md`](references/trainer.md) — Trainer arguments, gradient accumulation, fast_dev_run.
- [`references/distributed_training.md`](references/distributed_training.md) — DDP, FSDP, DeepSpeed, slurm orchestration.
- [`references/callbacks.md`](references/callbacks.md) — ModelCheckpoint, EarlyStopping, LearningRateMonitor.
- [`references/logging.md`](references/logging.md) — TensorBoard, WandB, CSVLogger integration.

---

## Vault Integration

Downstream neural network architectures, training curves, and validation checkpoints feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
