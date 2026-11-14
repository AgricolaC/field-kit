---
name: ablate
description: Design independent config toggles for ablation studies across multi-mechanism machine learning code.
---

# ablate

Every non-trivial mechanism in an ML system must be independently switchable via configuration without modifying implementation code. If disabling a component requires editing source files, the architecture lacks ablation seams.

## Scope Boundary
This skill governs code structure: configuration surfaces, toggle points, clean off-path no-ops, and orthogonality between knobs. Sweep orchestration and statistical hypothesis testing are handled downstream.

---

## Design Principles

### 1. Unified Configuration Surface
Every ablatable knob must be declared on an explicit configuration schema:

```python
from dataclasses import dataclass, field

@dataclass
class ModelAblationConfig:
    # Feature mechanisms
    use_positional_encoding: bool = True
    standardize_advantages: bool = True
    
    # Loss coefficients (0.0 disables mechanism)
    entropy_coef: float = 0.01
    auxiliary_contrastive_weight: float = 0.1
    
    # Architectural seams
    normalization: str = "layer"  # "layer", "none" (identity)
    dropout_rate: float = 0.1
```

### 2. Defaults Reproduce Full Baseline
Default config values must reproduce the full, complete method described in the paper/spec. An ablation run is a deliberate departure from defaults.

### 3. The Off-Path Must Be a Clean No-Op
Disabling a mechanism must route through a behaviorally neutral path:
- Disabling an auxiliary loss $\rightarrow$ multiply coefficient by `0.0`, leaving computational graph intact.
- Disabling normalization $\rightarrow$ execute `nn.Identity()`, never substitute a different normalizer.
- Disabling a skip connection $\rightarrow$ pass identity, avoiding topology rewiring.

<HARD-GATE name="ablation-orthogonality">
### Confound Prevention Mandate
Never allow an "off" toggle to introduce an alternate active mechanism. If a clean no-op is mathematically impossible, explicitly document the residual baseline shift in the inventory.
</HARD-GATE>

### 4. One Flag, One Mechanism
Each boolean or numeric toggle controls exactly one inductive bias. Never couple two architectural choices to a single config key.

---

## Output: Ablation Inventory Contract

Lead any refactoring or code generation with the ablation inventory matrix:

| Mechanism | Configuration Field | Default | Off-Path Behavior | Seam Isolation |
|---|---|---|---|---|
| Advantage standardization | `cfg.standardize_advantages` | `True` | Raw advantages pass through | Clean no-op |
| Entropy regularization | `cfg.entropy_coef` | `0.01` | Multiplied by 0.0 | Clean no-op |
| Positional encoding | `cfg.use_positional_encoding` | `True` | Additive zeros | Clean no-op |
| Layer normalization | `cfg.normalization` | `"layer"` | `nn.Identity()` | Clean no-op |

Show the refactored module implementation following the inventory table.
