"""Holistic 3-tier evaluation runner for field-kit (ADR-0036).

Tier 1: Zero-token context-budget ratchet over auto-invocable skill metadata.
Tier 2: Cached, first-turn-aborted routing probe over evals/routing/.
Tier 3: Multi-arm Harbor outcome ablations via real harness CLIs + fk-box verifier.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from .cache import EvalCache, hash_paths, make_cache_key
from .harbor_task import HarborTask, stage_workspace, verify_workspace
from .stats import ArmSummary, SampleRun, compare_arms, summarize_arm

REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_LIB = REPO_ROOT / "plugins" / "core" / "scripts" / "lib"
if str(CORE_LIB) not in sys.path:
    sys.path.insert(0, str(CORE_LIB))


def _estimate_tokens(text: str) -> int:
    """Deterministic char/4 token approximation for zero-dependency budget ratcheting."""
    return max(1, (len(text.encode("utf-8")) + 3) // 4) if text else 0


def measure_context_budget(root: Path = REPO_ROOT) -> dict:
    """Measure always-on token tax for auto-invocable skills + global rules."""
    from marketplace import Marketplace

    mp = Marketplace.discover(root)
    global_rules = root / "rules" / "global.md"
    rules_text = global_rules.read_text(encoding="utf-8") if global_rules.is_file() else ""

    skills_data: dict[str, dict[str, int]] = {}
    total_skill_tokens = 0
    for skill in sorted(mp.skills(), key=lambda s: f"{s.plugin}:{s.name}"):
        if skill.deferred:
            continue
        meta_line = f"{skill.plugin}:{skill.name}: {skill.description}"
        toks = _estimate_tokens(meta_line)
        skills_data[f"{skill.plugin}:{skill.name}"] = {
            "meta_tokens": toks,
            "body_lines": len(skill.path.read_text(encoding="utf-8", errors="replace").splitlines()),
        }
        total_skill_tokens += toks

    rules_tokens = _estimate_tokens(rules_text)
    return {
        "schema": "field-kit.context-budget/1",
        "global_rules_tokens": rules_tokens,
        "auto_invocable_count": len(skills_data),
        "auto_invocable_meta_tokens": total_skill_tokens,
        "total_always_on_tokens": rules_tokens + total_skill_tokens,
        "skills": skills_data,
    }


def check_context_budget(root: Path = REPO_ROOT, baseline_path: Path | None = None) -> tuple[bool, dict, list[str]]:
    """Fail if always-on token tax exceeds the committed ratchet baseline."""
    bpath = baseline_path or (root / "evals" / "context-budget.json")
    current = measure_context_budget(root)
    if not bpath.is_file():
        return False, current, [f"Missing baseline {bpath}; run 'bin/fk-eval budget --update' to initialize."]
    baseline = json.loads(bpath.read_text(encoding="utf-8"))
    violations: list[str] = []
    for key in ("global_rules_tokens", "auto_invocable_meta_tokens", "total_always_on_tokens"):
        cur_val = int(current[key])
        base_val = int(baseline.get(key, 0))
        if cur_val > base_val:
            violations.append(
                f"{key} grew from {base_val} to {cur_val} (+{cur_val - base_val} tokens); "
                "trim metadata or explicitly bump evals/context-budget.json."
            )
    return len(violations) == 0, current, violations


@dataclass(frozen=True)
class EvalArm:
    name: str
    model: str
    effort: str = "medium"
    skill_paths: tuple[Path, ...] = ()

    def skill_digest(self) -> str:
        if not self.skill_paths:
            return "vanilla"
        return hash_paths(self.skill_paths)


def parse_stream_json_tokens(raw_stdout: str) -> tuple[int, str]:
    """Extract total token usage and final assistant text from Claude stream-json output."""
    tokens = 0
    final_text = ""
    for line in raw_stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        usage = event.get("usage")
        if isinstance(usage, dict):
            tokens = max(
                tokens,
                int(usage.get("input_tokens", 0))
                + int(usage.get("output_tokens", 0))
                + int(usage.get("cache_read_input_tokens", 0))
                + int(usage.get("cache_creation_input_tokens", 0)),
            )
        if event.get("type") == "result":
            res_text = event.get("result")
            if isinstance(res_text, str):
                final_text = res_text
    return tokens, final_text


def _build_arm_prompt(task: HarborTask, arm: EvalArm) -> str:
    if not arm.skill_paths:
        return task.instruction
    skill_blocks: list[str] = []
    for sp in arm.skill_paths:
        p = sp / "SKILL.md" if sp.is_dir() else sp
        if p.is_file():
            skill_blocks.append(f"### Skill: {p.parent.name}\n\n{p.read_text(encoding='utf-8')}")
    if not skill_blocks:
        return task.instruction
    return "\n\n".join(skill_blocks) + "\n\n---\n\n## Task\n\n" + task.instruction


def run_claude_cli(
    prompt: str,
    *,
    cwd: Path,
    model: str,
    max_turns: int | None = None,
    timeout_sec: float = 300.0,
) -> tuple[int, str, str, int, float]:
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", model]
    if max_turns is not None:
        cmd.extend(["--max-turns", str(max_turns)])
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        dur = time.monotonic() - t0
        tokens, _ = parse_stream_json_tokens(proc.stdout or "")
        return proc.returncode, proc.stdout or "", proc.stderr or "", tokens, dur
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 124, "", str(exc), 0, time.monotonic() - t0


def run_ablation(
    tasks: Sequence[HarborTask],
    arms: Sequence[EvalArm],
    *,
    epochs: int = 3,
    cache: EvalCache | None = None,
    use_box: bool = False,
    dry_run: bool = False,
) -> dict[str, list[SampleRun]]:
    """Run multi-arm × task × epoch ablation with repeat-scoped caching."""
    results: dict[str, list[SampleRun]] = {arm.name: [] for arm in arms}
    for task in tasks:
        task_digest = hash_paths([task.task_dir])
        for arm in arms:
            skill_digest = arm.skill_digest()
            for epoch in range(epochs):
                ckey = make_cache_key(
                    "tier3-ablation",
                    arm=arm.name,
                    model=arm.model,
                    effort=arm.effort,
                    task_digest=task_digest,
                    skill_digest=skill_digest,
                    repeat_index=epoch,
                )
                cached = cache.get(ckey) if cache else None
                if cached is not None:
                    results[arm.name].append(
                        SampleRun(
                            task_id=task.name,
                            epoch=epoch,
                            score=float(cached["score"]),
                            tokens=int(cached.get("tokens", 0)),
                            duration_sec=float(cached.get("duration_sec", 0.0)),
                            cached=True,
                        )
                    )
                    continue

                if dry_run:
                    results[arm.name].append(
                        SampleRun(task_id=task.name, epoch=epoch, score=0.0, error="dry-run")
                    )
                    continue

                with tempfile.TemporaryDirectory(prefix="fk-eval-ws-") as tmp_ws:
                    ws = stage_workspace(task, Path(tmp_ws))
                    prompt = _build_arm_prompt(task, arm)
                    rc, _, stderr, tokens, dur = run_claude_cli(
                        prompt,
                        cwd=ws,
                        model=arm.model,
                        timeout_sec=task.agent_timeout_sec,
                    )
                    if rc != 0:
                        results[arm.name].append(
                            SampleRun(
                                task_id=task.name,
                                epoch=epoch,
                                score=0.0,
                                tokens=tokens,
                                duration_sec=dur,
                                error=f"agent exit {rc}: {stderr[:200]}",
                            )
                        )
                        continue
                    try:
                        rewards, _ = verify_workspace(task, ws, use_box=use_box)
                        score = float(rewards.get("reward", next(iter(rewards.values()))))
                    except Exception as exc:
                        results[arm.name].append(
                            SampleRun(
                                task_id=task.name,
                                epoch=epoch,
                                score=0.0,
                                tokens=tokens,
                                duration_sec=dur,
                                error=f"verifier error: {exc}",
                            )
                        )
                        continue

                    if cache:
                        cache.set(
                            ckey,
                            {"score": score, "tokens": tokens, "duration_sec": dur},
                        )
                    results[arm.name].append(
                        SampleRun(
                            task_id=task.name,
                            epoch=epoch,
                            score=score,
                            tokens=tokens,
                            duration_sec=dur,
                        )
                    )
    return results


def format_matrix(summaries: Sequence[ArmSummary], *, k: int = 1) -> str:
    """Render a Promptfoo-style side-by-side comparison matrix with Inspect AI stats."""
    lines = [
        f"| Arm | Tasks | Runs | Mean ± SE | pass@{k} | pass^{k} | Tokens | Cache | Verdict vs. #1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    control = summaries[0] if summaries else None
    for idx, s in enumerate(summaries):
        mean_s = "n/a" if math.isnan(s.mean) else f"{s.mean:.2f} ± {s.stderr:.2f}"
        pat_s = "n/a" if math.isnan(s.pass_at_k) else f"{s.pass_at_k:.2f}"
        pk_s = "n/a" if math.isnan(s.pass_k) else f"{s.pass_k:.2f}"
        if idx == 0 or control is None:
            verdict = "control"
        else:
            cmp = compare_arms(control, s)
            d = cmp["delta_mean"]
            verdict = f"{cmp['verdict']} ({d:+.2f})" if isinstance(d, float) and not math.isnan(d) else str(cmp["verdict"])
        lines.append(
            f"| {s.arm} | {s.n_tasks} | {s.n_runs} | {mean_s} | {pat_s} | {pk_s} | {s.total_tokens} | {s.cache_hits} | {verdict} |"
        )
    return "\n".join(lines)
