---
name: defend
description: Inject defensive assertions, seeds, shape checks, and gradient sanity guards into ML pipelines.
---

# defend

Defensive machine learning engineering operates on a *fail-closed* premise: unverified pipelines silently corrupt training dynamics without throwing exceptions. Inject deterministic guards at every boundary.

<HARD-GATE name="defensive-guards">
### Non-Bypassable Defensive Mandate
Every production ML pipeline, data transformation, or training routine MUST implement the 4 deterministic assertion templates below. Never write a training loop or data split without explicit guards.
</HARD-GATE>

## Rationalization Disarming Table

| Excuse / Rationalization | Reality & Hard Constraint |
|---|---|
| "The tensor shapes are obvious from the architecture" | Broadcasting bugs silently create bogus batch dimensions. Assert exact tuple shapes. |
| "Setting seed is sufficient for reproducibility" | CUDA benchmarks and non-deterministic ops introduce silent drift. Lock deterministic flags. |
| "Preprocessing fit on full dataset is harmless" | Test-set statistics in the scaler cause data leakage. Fit strictly on train indices. |
| "Gradients will throw an error if broken" | Detached tensors or zeroed grads run cleanly with 0.0 loss progression. Smoke test gradients. |
| "I will add assertions during refactoring" | Silent numerical bugs corrupt early experiments. Add guards before training runs. |

---

## The 4 Deterministic Assertion Templates

### Template 1: Global Determinism & Reproducibility
Place at the entry point of every pipeline script:

```python
import os, random, numpy as np, torch

RANDOM_SEED = 42

def set_global_seeds(seed: int = RANDOM_SEED) -> None:
    """Lock all PRNG sources and enforce deterministic CUDA operations."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        torch.use_deterministic_algorithms(True, warn_only=True)
```

### Template 2: Input / Output Tensor & Invariant Assertions
Place before and after every layer, forward pass, or tensor transformation:

```python
# [SHAPE GUARD: Validate input tensor dimensions, types, and finite ranges]
assert isinstance(x, torch.Tensor), f"Expected torch.Tensor, got {type(x)}"
assert x.ndim == 3, f"Expected 3D tensor (B, N, D), got shape {x.shape}"
assert x.shape == (batch_size, num_nodes, feat_dim), (
    f"Shape mismatch: expected ({batch_size}, {num_nodes}, {feat_dim}), got {x.shape}"
)
assert torch.isfinite(x).all(), "Input tensor contains NaN or Inf values"

out = layer(x)

# [SHAPE GUARD: Validate output shape and numerical stability]
assert out.shape == (batch_size, num_nodes, hidden_dim), (
    f"Layer output mismatch: expected ({batch_size}, {num_nodes}, {hidden_dim}), got {out.shape}"
)
assert torch.isfinite(out).all(), "Layer output contains NaN or Inf values"
```

### Template 3: Data Split & Leakage Boundary Guards
Place immediately around data partitioning and feature scaling:

```python
# [LEAKAGE GUARD: Verify train/val/test disjointness and partition integrity]
train_set = set(train_indices)
val_set = set(val_indices)
test_set = set(test_indices)

assert train_set.isdisjoint(val_set), "Data leakage: train and val sets share indices"
assert train_set.isdisjoint(test_set), "Data leakage: train and test sets share indices"
assert val_set.isdisjoint(test_set), "Data leakage: val and test sets share indices"

# Scaler fit strictly on training split
scaler.fit(X[train_indices])
X_train = scaler.transform(X[train_indices])
X_val = scaler.transform(X[val_indices])
X_test = scaler.transform(X[test_indices])
```

### Template 4: Gradient Flow & Device Sanity Guards
Execute before launching full training loops:

```python
def verify_gradient_flow_and_device(model: torch.nn.Module, sample_batch: dict, device: torch.device) -> None:
    """Smoke test: verify device consistency and non-zero gradient flow across all trainable weights."""
    model.train()
    model.to(device)
    optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)
    optimizer.zero_grad()
    
    # [DEVICE GUARD: Verify device placement]
    inputs = {k: v.to(device) if isinstance(v, torch.Tensor) else v for k, v in sample_batch.items()}
    targets = inputs["targets"]
    outputs = model(inputs)
    assert outputs.device == targets.device, (
        f"Device mismatch: outputs on {outputs.device}, targets on {targets.device}"
    )
    
    loss = outputs.sum()
    loss.backward()
    
    # [GRADIENT GUARD: Check all requires_grad parameters received gradients]
    dead_params = []
    for name, param in model.named_parameters():
        if param.requires_grad:
            if param.grad is None or torch.all(param.grad == 0):
                dead_params.append(name)
                
    assert not dead_params, f"Gradient flow failure. Dead or unattached parameters: {dead_params}"
    print("✓ Gradient flow and device placement verified.")
```

### Template 5: Dimensional Bounds & Extreme Case Probing (Sanjoy Mahajan)
Before running expensive simulations or training epochs, verify mathematical stability at asymptotic limits:

```python
# [EXTREME CASE GUARD: Probe zero, unit, and asymptotic bounds]
with torch.no_grad():
    # 1. Zero-input boundary: verify finite non-divergent output
    zero_out = model(torch.zeros_like(dummy_input))
    assert torch.isfinite(zero_out).all(), "Zero-input produced NaN/Inf"

    # 2. Batch-size-one boundary: verify squeeze/unsqueeze ops preserve rank
    single_out = model(dummy_input[:1])
    assert single_out.ndim == outputs.ndim, (
        f"Batch-1 rank collapse: expected ndim {outputs.ndim}, got {single_out.ndim}"
    )

    # 3. Scale invariance / magnitude sanity: assert output scales within expected bounds
    large_out = model(dummy_input * 10.0)
    assert torch.isfinite(large_out).all(), "Scaled input (10x) caused numerical explosion"
```

---

## Guard Comment Annotations

Label defensive checkpoints directly in the implementation:
- `# SHAPE GUARD:` Dimensions, rank, and finite value bounds.
- `# LEAKAGE GUARD:` Data splits, scaling parameters, and target temporal boundaries.
- `# DEVICE GUARD:` Hardware placement and cross-device tensor transfers.
- `# GRADIENT GUARD:` Backpropagation flow, gradient clipping, and zero-grad resets.
- `# EXTREME CASE GUARD:` Asymptotic limits, batch-1 edge cases, and scale explosion tests.
