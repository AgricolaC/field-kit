# ---------------------------------------------------------------
# VENDORED: adapted from upstream; re-derive rather than patching blindly.
#   Source:    https://github.com/harbor-framework/harbor
#   Path:      src/harbor/verifier/verifier.py & src/harbor/models/task/config.py
#   Commit:    86f2367657ebc5c7f0c4c69f01b87116d2dc3fdd  (2026-12-01)
#   Author:    Harbor / Terminal-Bench contributors (Laude Institute)
#   License:   Apache-2.0
#   Adapted:   evals/engine/harbor_task.py: task.toml loader, stale-reward purge, fail-closed reward parser
#   Deviation: ~165 lines: replaced pydantic/toml/async with stdlib tomllib/subprocess;
#              added explicit bool rejection in numeric reward validation
# ---------------------------------------------------------------
"""Harbor / Terminal-Bench task contract and fail-closed deterministic verifier."""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

VALID_NETWORK_MODES = frozenset({"no-network", "public", "allowlist"})


class HarborTaskError(ValueError):
    """Raised when a Harbor task directory or task.toml fails validation."""


class RewardParseError(ValueError):
    """Raised when verifier reward output is missing, empty, non-numeric, or non-finite."""


@dataclass(frozen=True)
class HarborTask:
    task_dir: Path
    name: str
    description: str
    category: str
    difficulty: str
    instruction: str
    agent_timeout_sec: float
    verifier_timeout_sec: float
    cpus: int
    memory: str
    network_mode: str
    image: str
    test_script: Path
    workspace_seed: Path | None


def load_task(task_dir: Path | str) -> HarborTask:
    root = Path(os.path.realpath(os.path.expanduser(str(task_dir))))
    toml_path = root / "task.toml"
    instr_path = root / "instruction.md"
    test_script = root / "tests" / "test.sh"

    if not toml_path.is_file():
        raise HarborTaskError(f"Missing task.toml in {root}")
    if not instr_path.is_file():
        raise HarborTaskError(f"Missing instruction.md in {root}")
    if not test_script.is_file():
        raise HarborTaskError(f"Missing tests/test.sh in {root}")

    try:
        raw = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise HarborTaskError(f"Invalid TOML in {toml_path}: {exc}") from exc

    task_sec = raw.get("task") if isinstance(raw.get("task"), dict) else {}
    meta_sec = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    agent_sec = raw.get("agent") if isinstance(raw.get("agent"), dict) else {}
    verif_sec = raw.get("verifier") if isinstance(raw.get("verifier"), dict) else {}
    env_sec = raw.get("environment") if isinstance(raw.get("environment"), dict) else {}

    name = str(task_sec.get("name") or root.name).strip()
    if not name or ".." in name:
        raise HarborTaskError(f"Invalid task name {name!r} in {toml_path}")

    network_mode = str(env_sec.get("network_mode") or "no-network").strip()
    if network_mode not in VALID_NETWORK_MODES:
        raise HarborTaskError(f"Invalid network_mode {network_mode!r} in {toml_path}")

    instruction = instr_path.read_text(encoding="utf-8").strip()
    if not instruction:
        raise HarborTaskError(f"Empty instruction.md in {root}")

    seed = root / "workspace"
    return HarborTask(
        task_dir=root,
        name=name,
        description=str(task_sec.get("description") or "").strip(),
        category=str(meta_sec.get("category") or "general").strip(),
        difficulty=str(meta_sec.get("difficulty") or "medium").strip(),
        instruction=instruction,
        agent_timeout_sec=float(agent_sec.get("timeout_sec", 300.0)),
        verifier_timeout_sec=float(verif_sec.get("timeout_sec", 120.0)),
        cpus=int(env_sec.get("cpus", 2)),
        memory=str(env_sec.get("memory") or "2G"),
        network_mode=network_mode,
        image=str(env_sec.get("image") or "python:3.12-slim"),
        test_script=test_script,
        workspace_seed=seed if seed.is_dir() else None,
    )


def discover_tasks(tasks_root: Path | str) -> list[HarborTask]:
    root = Path(tasks_root)
    if not root.is_dir():
        return []
    tasks: list[HarborTask] = []
    for candidate in sorted(root.iterdir()):
        if candidate.is_dir() and (candidate / "task.toml").is_file():
            tasks.append(load_task(candidate))
    return tasks


def purge_stale_rewards(reward_dir: Path) -> None:
    """Discard stale reward.txt / reward.json before running the verifier (Harbor invariant)."""
    for fname in ("reward.txt", "reward.json"):
        p = reward_dir / fname
        if p.exists():
            p.unlink()


def _validate_finite_number(value: object, source: Path) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RewardParseError(f"Non-numeric reward {value!r} in {source}")
    num = float(value)
    if not math.isfinite(num):
        raise RewardParseError(f"Non-finite reward {value!r} in {source}")
    return num


def parse_reward_dir(reward_dir: Path) -> dict[str, float]:
    """Parse reward.json or reward.txt fail-closed, rejecting empty/NaN/Inf/bool values."""
    json_path = reward_dir / "reward.json"
    text_path = reward_dir / "reward.txt"

    if json_path.is_file():
        if json_path.stat().st_size == 0:
            raise RewardParseError(f"Reward file is empty at {json_path}")
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RewardParseError(f"Failed to parse JSON reward {json_path}: {exc}") from exc
        if isinstance(data, dict) and data:
            return {str(k): _validate_finite_number(v, json_path) for k, v in data.items()}
        return {"reward": _validate_finite_number(data, json_path)}

    if text_path.is_file():
        if text_path.stat().st_size == 0:
            raise RewardParseError(f"Reward file is empty at {text_path}")
        raw = text_path.read_text(encoding="utf-8").strip()
        try:
            val = float(raw)
        except ValueError as exc:
            raise RewardParseError(f"Failed to parse numeric reward {raw!r} in {text_path}") from exc
        return {"reward": _validate_finite_number(val, text_path)}

    raise RewardParseError(f"No reward.json or reward.txt written in {reward_dir}")


def stage_workspace(task: HarborTask, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    if task.workspace_seed is not None:
        shutil.copytree(task.workspace_seed, dest, dirs_exist_ok=True)
    return dest


def verify_workspace(
    task: HarborTask,
    workspace: Path,
    *,
    use_box: bool = False,
    fk_box_path: Path | None = None,
) -> tuple[dict[str, float], str]:
    """Run task tests/test.sh against `workspace` and return fail-closed rewards + log."""
    with tempfile.TemporaryDirectory(prefix="fk-reward-") as tmp_reward:
        reward_dir = Path(tmp_reward)
        purge_stale_rewards(reward_dir)
        tests_dir = task.task_dir / "tests"

        if use_box:
            box_bin = fk_box_path or (Path(__file__).resolve().parents[2] / "bin" / "fk-box")
            cmd = [
                str(box_bin),
                "--image", task.image,
                "--workspace", str(workspace),
                "--cpus", str(task.cpus),
                "--memory", task.memory,
                "--no-net",
                "--mount-ro", f"{tests_dir}:/tests",
                "--mount-rw", f"{reward_dir}:/logs/verifier",
                "-e", "REWARD_DIR=/logs/verifier",
                "-e", "WORKSPACE_DIR=/workspace",
                "--",
                "sh", "/tests/test.sh",
            ]
            env = None
        else:
            cmd = ["sh", str(task.test_script)]
            env = dict(os.environ)
            env["REWARD_DIR"] = str(reward_dir)
            env["WORKSPACE_DIR"] = str(workspace)

        proc = subprocess.run(
            cmd,
            cwd=None if use_box else str(workspace),
            env=env,
            capture_output=True,
            text=True,
            timeout=task.verifier_timeout_sec,
        )
        log = (proc.stdout or "") + (proc.stderr or "")
        rewards = parse_reward_dir(reward_dir)
        return rewards, log
