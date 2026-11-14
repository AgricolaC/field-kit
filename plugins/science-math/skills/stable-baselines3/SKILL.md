---
name: stable-baselines3
description: "Train, evaluate, and deploy reinforcement learning agents with Stable-Baselines3 (SB3). Use for model-free RL algorithms (PPO, SAC, TD3, DQN, A2C), Gymnasium environment integration, vectorized environments (DummyVecEnv, SubprocVecEnv), custom callbacks, hyperparameter tuning, and policy evaluation."
disable-model-invocation: true
---

# Stable-Baselines3

Reinforcement learning framework providing validated PyTorch implementations of model-free RL algorithms (PPO, SAC, TD3, DQN, A2C), vectorized Gymnasium environments, and evaluation callbacks.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. If a calculation, retrieval, or simulation encounters an edge condition or fails, surface the exact failure mode immediately.

---

## Operating Protocol

1. **Algorithm-Action Space Matching**:
   - Discrete Actions: `DQN`, `PPO`, `A2C`.
   - Continuous Actions: `SAC`, `TD3`, `PPO`.
   - High Sample Efficiency Needs: Off-policy (`SAC`, `TD3`, `DQN`).
   - Stability & Large Distributed Setups: On-policy (`PPO`).
2. **Environment Contract Verification**: Always audit custom environments with `gymnasium.utils.env_checker.check_env(env)` before training to catch bounds mismatches, invalid reward types, or termination bugs.
3. **Observation & Reward Normalization**: Wrap environments in `VecNormalize` for continuous control tasks. Save normalization statistics alongside policy weights.
4. **Independent Evaluation Callback**: Never report training episode rewards as performance metrics. Use `EvalCallback` with an independent, un-normalized evaluation environment and deterministic actions (`deterministic=True`).

---

## Quick Reference Pattern

```python
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.callbacks import EvalCallback
from stable_baselines3.common.evaluation import evaluate_policy

# 1. Vectorized environment with seed control
env = make_vec_env("Pendulum-v1", n_envs=4, seed=42)
eval_env = make_vec_env("Pendulum-v1", n_envs=1, seed=100)

# 2. Evaluation callback tracking best policy
eval_callback = EvalCallback(
    eval_env,
    best_model_save_path="./logs/best_model",
    eval_freq=5000,
    deterministic=True,
    render=False
)

# 3. Train agent with explicit hyperparameter contract
model = PPO("MlpPolicy", env, verbose=1, learning_rate=3e-4, seed=42)
model.learn(total_timesteps=50_000, callback=eval_callback)

# 4. Final rigorous evaluation over 20 episodes
mean_reward, std_reward = evaluate_policy(model, eval_env, n_eval_episodes=20, deterministic=True)
print(f"Eval Reward: {mean_reward:.2f} +/- {std_reward:.2f}")
```

---

## Bundled CLI Tool Suite (`scripts/`)

- `scripts/custom_env_template.py`: Generates verified Gymnasium environment boilerplate with check_env verification.
- `scripts/train_rl_agent.py`: CLI runner for training SB3 agents with logging and checkpointing.
- `scripts/evaluate_agent.py`: Evaluates saved policy checkpoints across $N$ deterministic evaluation episodes.

---

## Reference Guides

- [`references/algorithms.md`](references/algorithms.md) — When to use PPO vs SAC vs TD3 vs DQN, hyperparameter rules of thumb.
- [`references/custom_environments.md`](references/custom_environments.md) — Designing Gymnasium environments, action spaces, observation spaces.
- [`references/vectorized_envs.md`](references/vectorized_envs.md) — DummyVecEnv vs SubprocVecEnv, VecNormalize, VecFrameStack.
- [`references/callbacks.md`](references/callbacks.md) — Checkpointing, early stopping, WandB integration, custom metric logging.

---

## Vault Integration

Downstream RL agent architectures, training curves, and benchmark evaluations feed into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).
