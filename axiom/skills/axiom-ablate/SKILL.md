---
name: axiom-ablate
description: Use when designing or auditing code that contains multiple mechanisms stacked together (normalizations, auxiliary losses, regularizers, stability tricks, architectural embellishments) and you need to make each independently toggleable for ablation studies. Trigger on "make this ablatable", "I need to run ablations", "which part is load-bearing", "add config flags for each mechanism". This skill is code-design only — it makes ablations a config change rather than a refactor, but does not decide which ablations to run.
---

# axiom-ablate — Ablation-Ready Code Design

A model converges. Someone asks *which part made it work*. If you can't answer without editing the code, the code wasn't built for ablation. Your job is to structure code so that every non-trivial mechanism can be switched off, one at a time, without touching the code — and switching it off changes exactly that one thing.

**Scope boundary**: This skill covers code structure — config surface, toggle points, off-path behavior, orthogonality between knobs. It does NOT cover deciding which ablations to run, sweep design, or statistical comparison. Hand off cleanly at that boundary.

## What Counts as a "Non-Trivial Mechanism"

A mechanism is ablatable if it's something added *on top of the minimal method* that you might later need to justify: a normalization choice, a regularizer, an auxiliary objective, a stability trick, an architectural embellishment, a reweighting. The core computation is not ablatable — removing a policy-gradient loss isn't an ablation, it's a broken model.

## Design Principles

### 1. Config Surface Matches Architecture Scale

**Small model / single module → one central config dataclass:**
```python
@dataclass
class LossConfig:
    standardize_advantages: bool = True
    entropy_coef: float = 0.01
    clip_rewards: bool = True
```

**Multi-module architecture → per-module configs composing into a root:**
```python
@dataclass
class ActorConfig:
    standardize_advantages: bool = True
    entropy_coef: float = 0.01

@dataclass
class ModelConfig:
    actor: ActorConfig = field(default_factory=ActorConfig)
    gradient_clip: float = 0.5  # global mechanism at root level
```

Someone should be able to read the config definition(s) and see the complete ablation surface without hunting through code.

### 2. Defaults Reproduce the Full Method

Every flag defaults to the value that gives the complete, intended model. Running with defaults *is* the paper's model; an ablation is a deliberate departure from defaults.

### 3. The Off-Path Must Be a True No-Op

This is the principle most often violated. "Off" must route through a behaviorally neutral path:
- Disabling advantage standardization → raw advantages pass through unchanged
- Disabling an auxiliary loss → multiply by coefficient `0.0`, not remove the term
- Disabling a normalization → make it identity, not swap to a different normalizer
- Disabling a residual block → drop the skip-add, don't rewire into something else

If the "off" branch introduces its own behavior, you haven't isolated the mechanism — you've created a confound. When you can't make a clean no-op, say so explicitly.

### 4. One Flag, One Mechanism

Each toggle isolates exactly one thing. A flag that controls two behaviors makes results unattributable.

### 5. If the Knob Is a Value, Expose the Value

A magnitude buried as a hardcoded literal is an ablation you can't run without editing code. Lift it to config with `0.0` as the clean "off":
```python
# ❌ Hardcoded
return policy_loss - 0.01 * entropy.mean()

# ✅ Configurable
entropy_bonus = cfg.entropy_coef * entropy.mean()  # set 0.0 to ablate
return policy_loss - entropy_bonus
```

### 6. Record the Resolved Config Alongside Outputs

Make the active config easy to log or serialize so results can be traced back to the exact configuration that produced them.

## Anti-Patterns to Flag

| Anti-pattern | Problem |
|---|---|
| Ablation-by-comment | Commenting out lines is not reproducible |
| Confounded off-path | `if use_norm: x = layernorm(x) else: x = batchnorm(x)` — "off" isn't off |
| Entangled flag | One boolean gates several unrelated mechanisms |
| Buried magnitude | Ablation target hardcoded as a literal |
| Scattered surface | Toggles spread across many files with no single readable list |

## Output: Ablation-Readiness Pass

Lead with an inventory:

| Mechanism | Toggle | Off-path behavior | Notes |
|---|---|---|---|
| Advantage standardization | `cfg.standardize_advantages` (default True) | raw advantages pass through | clean no-op |
| Entropy bonus | `cfg.entropy_coef` (default 0.01) | coef 0.0 removes the term | clean no-op |

Then show the refactored code. Flag any mechanism you could *not* make a clean no-op and explain why — that honesty is more useful than a table that pretends everything isolated cleanly.
