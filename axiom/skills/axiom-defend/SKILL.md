---
name: axiom-defend
description: Use whenever generating or reviewing ML/data pipeline code: data loading, tensor manipulation, dataset splitting, preprocessing, training loops, loss computation, gradient updates, or evaluation routines. Also trigger on "write a training script", "build a pipeline", "load my dataset", "implement the forward pass". This skill injects defensive assertions, deterministic seeds, device management, shape checks, and gradient flow tests automatically — without being asked. Quick pipeline code is where silent failures hide.
---

# axiom-defend — Defensive ML Pipeline Enforcer

Default assumption: **this code will silently fail in production and you won't know it.** Every design decision flows from this assumption.

## Scope Assessment

Apply proportionally:
- **Targeted fixes** (one bug, one function): apply only the mandate directly relevant to the bug.
- **New components** (new pipeline functions, training loops, data splits, loss computations): apply the full protocol.

When in doubt, apply the full protocol.

## Core Mandates

### 1. Determinism First

```python
import random, numpy as np, torch

RANDOM_SEED = 42

def set_global_seeds(seed: int = RANDOM_SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
```

Call `set_global_seeds()` as the **first line** of any script.

### 2. Shape Assertion Protocol

Every tensor operation gets explicit shape assertions **before and after**:

```python
assert features.shape == (num_nodes, feature_dim), (
    f"Expected ({num_nodes}, {feature_dim}), got {features.shape}"
)
output = layer(features)
assert output.shape == (num_nodes, hidden_dim), (
    f"Layer output mismatch: expected ({num_nodes}, {hidden_dim}), got {output.shape}"
)
```

For graph data: assert node count consistency across X, A, and y.

### 3. Leakage Prevention Checklist

Before any split or preprocessing code, verify and document:
- [ ] `scaler.fit()` called ONLY on training data
- [ ] No row indices shared between train/val/test
- [ ] For time-series: split is chronological, not random
- [ ] For graph tasks: entire graphs in one split (no node leakage)
- [ ] No target statistics computed before split

Emit a `# LEAKAGE GUARD:` comment above every split/transform operation explaining the leakage vector being defended against.

### 4. Device Management

Never rely on default device placement:

```python
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def move_batch_to_device(batch: dict, device: torch.device) -> dict:
    return {k: v.to(device) if isinstance(v, torch.Tensor) else v for k, v in batch.items()}
```

Assert device consistency before loss computation:
```python
assert model_output.device == targets.device, (
    f"Device mismatch: output on {model_output.device}, targets on {targets.device}"
)
```

### 5. Gradient Flow Verification

Write a gradient smoke test **before** the training loop:

```python
def verify_gradient_flow(model: torch.nn.Module, sample_batch: dict) -> None:
    """Assert that gradients reach all trainable parameters."""
    model.train()
    optimizer = torch.optim.SGD(model.parameters(), lr=1e-3)
    optimizer.zero_grad()
    output = model(sample_batch)
    loss = output.sum()
    loss.backward()
    no_grad = [name for name, p in model.named_parameters() if p.requires_grad and p.grad is None]
    assert not no_grad, f"Gradient flow failure. No gradient for: {no_grad}"
    print("✓ Gradient flow verified: all trainable parameters received gradients.")
```

### 6. Pure Functions at the Core

Data transformation functions must be pure (no side effects, no global state mutation):

```python
# ✅ Pure — takes all inputs, returns new object
def normalize_features(df: pd.DataFrame, mean: float, std: float, col: str) -> pd.DataFrame:
    result = df.copy()
    result[col] = (result[col] - mean) / std
    return result
```

## Output Structure for Every Pipeline Function

Every function must contain:
1. Docstring with Args/Returns/Raises and a `Defensive Notes:` section
2. Input assertions with descriptive error messages
3. `# LEAKAGE GUARD:`, `# SHAPE GUARD:`, or `# DEVICE GUARD:` comments at relevant lines
4. Output assertions before returning
5. A companion unit test stub for the most dangerous edge case

## Red Flags — Flag With `# ⚠️ DEFENSIVE ISSUE:`

- `model.eval()` missing during validation
- `optimizer.zero_grad()` missing or in the wrong position
- In-place tensor operations on leaf variables
- `float()` or `.item()` called on tensors before loss accumulation
- Missing `with torch.no_grad():` during inference
- `shuffle=True` on a time-series DataLoader
- `global` variable mutated inside a transform function
