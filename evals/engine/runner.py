"""Holistic 3-tier evaluation runner for field-kit (ADR-0036, ADR-0039).

Tier 1: Zero-token context-budget ratchet over auto-invocable skill metadata.
Tier 2: Cached, first-turn-aborted routing probe over evals/routing/.
Tier 3: Multi-arm, multi-driver Harbor outcome ablations with real `--plugin-dir`
        loading, true Tier B `fk-box` agent + verifier containment, and
        fail-closed `stream-json` isolation verification.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from .cache import EvalCache, hash_paths, make_cache_key
from .harbor_task import HarborTask, stage_workspace, verify_workspace
from .stats import ArmSummary, SampleRun, compare_arms

REPO_ROOT = Path(__file__).resolve().parents[2]
CORE_LIB = REPO_ROOT / "plugins" / "core" / "scripts" / "lib"
if str(CORE_LIB) not in sys.path:
    sys.path.insert(0, str(CORE_LIB))

SUPPORTED_DRIVERS = ("claude", "gemini", "codex")
DRIVER_API_ENV_VARS: dict[str, tuple[str, ...]] = {
    "claude": ("ANTHROPIC_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "codex": ("OPENAI_API_KEY",),
}


def _estimate_tokens(text: str) -> int:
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
        toks = _estimate_tokens(f"{skill.plugin}:{skill.name}: {skill.description}")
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
    bpath = baseline_path or (root / "evals" / "context-budget.json")
    current = measure_context_budget(root)
    if not bpath.is_file():
        return False, current, [f"Missing baseline {bpath}; run 'bin/fk-eval budget --update' to initialize."]
    baseline = json.loads(bpath.read_text(encoding="utf-8"))
    violations: list[str] = []
    for key in ("global_rules_tokens", "auto_invocable_meta_tokens", "total_always_on_tokens"):
        cur_val, base_val = int(current[key]), int(baseline.get(key, 0))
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
    plugin_dirs: tuple[Path, ...] = ()
    driver: str = "claude"

    def __post_init__(self) -> None:
        if self.driver not in SUPPORTED_DRIVERS:
            raise ValueError(f"Unsupported driver {self.driver!r}; expected one of {SUPPORTED_DRIVERS}")

    @property
    def is_vanilla(self) -> bool:
        return len(self.plugin_dirs) == 0

    def skill_digest(self) -> str:
        return "vanilla" if self.is_vanilla else hash_paths(self.plugin_dirs)


def parse_stream_json_tokens(raw_stdout: str) -> tuple[int, str]:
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
        stats = event.get("stats") or event.get("usageMetadata")
        if isinstance(stats, dict):
            total = int(stats.get("total_tokens", 0) or stats.get("totalTokenCount", 0))
            if not total:
                total = (
                    int(stats.get("input_tokens", 0) or stats.get("promptTokenCount", 0))
                    + int(stats.get("output_tokens", 0) or stats.get("candidatesTokenCount", 0))
                )
            tokens = max(tokens, total)
        if event.get("type") == "result" and isinstance(event.get("result"), str):
            final_text = event["result"]
        elif isinstance(event.get("response"), str):
            final_text = event["response"]
    return tokens, final_text


def verify_init_isolation(
    raw_stdout: str,
    *,
    is_vanilla: bool,
    expected_plugins: Sequence[str] = (),
    driver: str = "claude",
) -> list[str]:
    """Fail-closed isolation check on agent CLI stream output."""
    if driver != "claude":
        # Non-Claude CLIs do not emit Claude's system/init plugin manifest event.
        # Isolation is enforced structurally by mounting zero plugin dirs and zero $HOME.
        return []

    init_event: dict | None = None
    for line in raw_stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            init_event = ev
            break
    if init_event is None:
        return ["missing stream-json system/init event (cannot verify isolation)"]

    loaded_plugins: list[str] = []
    for p in init_event.get("plugins") or ():
        if isinstance(p, dict):
            loaded_plugins.append(str(p.get("name") or p.get("path") or ""))
        elif isinstance(p, str):
            loaded_plugins.append(p)
    loaded_skills = [str(s) for s in (init_event.get("skills") or ())]
    loaded_cmds = [str(c) for c in (init_event.get("slash_commands") or ())]

    violations: list[str] = []
    if is_vanilla:
        if loaded_plugins:
            violations.append(f"vanilla control arm leaked plugins: {loaded_plugins}")
        fk_skills = [s for s in (*loaded_skills, *loaded_cmds) if ":" in s or "field-kit" in s.lower()]
        if fk_skills:
            violations.append(f"vanilla control arm leaked skills/commands: {fk_skills}")
        return violations

    expected = {name.lower() for name in expected_plugins if name}
    if expected:
        seen = {p.lower() for p in loaded_plugins} | {s.split(":", 1)[0].lower() for s in (*loaded_skills, *loaded_cmds) if ":" in s}
        missing = sorted(expected - seen)
        if missing:
            violations.append(f"plugin arm missing expected plugin(s) in init event: {missing}")
    return violations


def _compose_skill_prompt(prompt: str, plugin_dirs: Sequence[Path]) -> str:
    """Attach explicit read-by-path skill pointers for non-Claude harnesses."""
    if not plugin_dirs:
        return prompt
    skill_paths: list[str] = []
    for pdir in plugin_dirs:
        skills_root = pdir / "skills"
        if skills_root.is_dir():
            for md in sorted(skills_root.glob("*/SKILL.md")):
                skill_paths.append(str(md))
        else:
            skill_paths.append(str(pdir))
    listing = "\n".join(f"- {p}" for p in skill_paths)
    return (
        "Relevant skill instructions are available at the following paths; read the matching "
        f"SKILL.md before acting:\n{listing}\n\nTask:\n{prompt}"
    )


def build_claude_cmd(
    prompt: str,
    *,
    model: str,
    effort: str | None = None,
    plugin_dirs: Sequence[Path] = (),
    max_turns: int | None = None,
    auth_mode: str = "auto",
    env: Mapping[str, str] | None = None,
) -> list[str]:
    active_env = env if env is not None else os.environ
    use_bare = (auth_mode == "bare") or (auth_mode == "auto" and bool(active_env.get("ANTHROPIC_API_KEY", "").strip()))
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", model]
    if effort:
        cmd.extend(["--effort", effort])
    if use_bare:
        cmd.append("--bare")
    else:
        cmd.extend(["--setting-sources", "", "--strict-mcp-config", "--settings", "{}"])
    if plugin_dirs:
        for pdir in plugin_dirs:
            cmd.extend(["--plugin-dir", str(pdir)])
    else:
        cmd.append("--disable-slash-commands")
    if max_turns is not None:
        cmd.extend(["--max-turns", str(max_turns)])
    return cmd


def build_agent_cmd(
    driver: str,
    prompt: str,
    *,
    model: str,
    effort: str | None = None,
    plugin_dirs: Sequence[Path] = (),
    guest_plugin_dirs: Sequence[Path] | None = None,
    max_turns: int | None = None,
    auth_mode: str = "auto",
    env: Mapping[str, str] | None = None,
) -> list[str]:
    if driver not in SUPPORTED_DRIVERS:
        raise ValueError(f"Unsupported driver {driver!r}; expected one of {SUPPORTED_DRIVERS}")
    effective_plugins = guest_plugin_dirs if guest_plugin_dirs is not None else plugin_dirs
    if driver == "claude":
        return build_claude_cmd(
            prompt,
            model=model,
            effort=effort,
            plugin_dirs=effective_plugins,
            max_turns=max_turns,
            auth_mode=auth_mode,
            env=env,
        )
    if driver == "gemini":
        full_prompt = _compose_skill_prompt(prompt, effective_plugins)
        cmd = ["gemini", "-p", full_prompt, "--output-format", "stream-json", "--model", model, "--yolo"]
        return cmd
    # codex
    full_prompt = _compose_skill_prompt(prompt, effective_plugins)
    cmd = ["codex", "exec", "--json", "--model", model]
    if effort:
        cmd.extend(["-c", f"model_reasoning_effort={effort}"])
    cmd.append(full_prompt)
    return cmd


def build_boxed_agent_cmd(
    *,
    driver: str,
    prompt: str,
    workspace: Path,
    model: str,
    effort: str | None = None,
    plugin_dirs: Sequence[Path] = (),
    image: str = "python:3.12-slim",
    cpus: int = 2,
    memory: str = "2G",
    max_turns: int | None = None,
    fk_box_path: Path | None = None,
    repo_root: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> list[str]:
    """Wrap the agent CLI itself inside a Tier B fk-box microVM (zero $HOME mount).

    Mounts workspace RW at /workspace, each plugin dir RO at /field-kit/plugins/<name>,
    and bin/fk-run RO at /usr/local/bin/fk-run. Forwards only the driver's API key and
    fails closed when no API key is available (host OAuth stores are never mounted).
    """
    active_env = env if env is not None else os.environ
    key_candidates = DRIVER_API_ENV_VARS.get(driver, ())
    forwarded_env: list[str] = ["FIELD_KIT_ROOT=/field-kit"]
    found_key = False
    for var in key_candidates:
        val = active_env.get(var, "").strip()
        if val:
            forwarded_env.append(f"{var}={val}")
            found_key = True
    if not found_key:
        names = " or ".join(key_candidates)
        raise ValueError(
            f"Tier B boxed agent execution for driver '{driver}' requires {names} in the environment "
            "(host OAuth/keychain stores are intentionally never mounted into fk-box)."
        )

    root = repo_root or REPO_ROOT
    box_bin = fk_box_path or (root / "bin" / "fk-box")
    mount_ro: list[str] = []
    guest_plugins: list[Path] = []
    fk_run_host = root / "bin" / "fk-run"
    if fk_run_host.is_file():
        mount_ro.append(f"{fk_run_host}:/usr/local/bin/fk-run")
    bin_host = root / "bin"
    if bin_host.is_dir():
        mount_ro.append(f"{bin_host}:/field-kit/bin")

    seen_names: set[str] = set()
    for pdir in plugin_dirs:
        real_pdir = Path(os.path.realpath(pdir))
        pname = real_pdir.name
        if pname in seen_names:
            continue
        seen_names.add(pname)
        guest_path = Path(f"/field-kit/plugins/{pname}")
        mount_ro.append(f"{real_pdir}:{guest_path}")
        guest_plugins.append(guest_path)

    # Inside the zero-$HOME microVM, Claude always runs in --bare API-key mode.
    inner_cmd = build_agent_cmd(
        driver,
        prompt,
        model=model,
        effort=effort,
        plugin_dirs=plugin_dirs,
        guest_plugin_dirs=guest_plugins,
        max_turns=max_turns,
        auth_mode="bare",
        env=active_env,
    )

    cmd: list[str] = [
        str(box_bin),
        "--image", image,
        "--workspace", str(workspace),
        "--cpus", str(cpus),
        "--memory", memory,
        "--allow-net",
    ]
    for m in mount_ro:
        cmd.extend(["--mount-ro", m])
    for item in forwarded_env:
        cmd.extend(["-e", item])
    cmd.append("--")
    cmd.extend(inner_cmd)
    return cmd


def run_agent_cli(
    driver: str,
    prompt: str,
    *,
    cwd: Path,
    model: str,
    effort: str | None = None,
    plugin_dirs: Sequence[Path] = (),
    max_turns: int | None = None,
    timeout_sec: float = 300.0,
    auth_mode: str = "auto",
    use_box: bool = False,
    box_image: str | None = None,
    cpus: int = 2,
    memory: str = "2G",
) -> tuple[int, str, str, int, float]:
    t0 = time.monotonic()
    try:
        if use_box:
            image = box_image or os.environ.get("FK_BOX_AGENT_IMAGE") or "python:3.12-slim"
            cmd = build_boxed_agent_cmd(
                driver=driver,
                prompt=prompt,
                workspace=cwd,
                model=model,
                effort=effort,
                plugin_dirs=plugin_dirs,
                image=image,
                cpus=cpus,
                memory=memory,
                max_turns=max_turns,
            )
            run_cwd = None
        else:
            cmd = build_agent_cmd(
                driver,
                prompt,
                model=model,
                effort=effort,
                plugin_dirs=plugin_dirs,
                max_turns=max_turns,
                auth_mode=auth_mode,
            )
            run_cwd = str(cwd)
        proc = subprocess.run(cmd, cwd=run_cwd, capture_output=True, text=True, timeout=timeout_sec)
        dur = time.monotonic() - t0
        tokens, _ = parse_stream_json_tokens(proc.stdout or "")
        return proc.returncode, proc.stdout or "", proc.stderr or "", tokens, dur
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return 124, "", str(exc), 0, time.monotonic() - t0


def run_claude_cli(
    prompt: str,
    *,
    cwd: Path,
    model: str,
    effort: str | None = None,
    plugin_dirs: Sequence[Path] = (),
    max_turns: int | None = None,
    timeout_sec: float = 300.0,
    auth_mode: str = "auto",
    use_box: bool = False,
    box_image: str | None = None,
    cpus: int = 2,
    memory: str = "2G",
) -> tuple[int, str, str, int, float]:
    return run_agent_cli(
        "claude",
        prompt,
        cwd=cwd,
        model=model,
        effort=effort,
        plugin_dirs=plugin_dirs,
        max_turns=max_turns,
        timeout_sec=timeout_sec,
        auth_mode=auth_mode,
        use_box=use_box,
        box_image=box_image,
        cpus=cpus,
        memory=memory,
    )


def run_ablation(
    tasks: Sequence[HarborTask],
    arms: Sequence[EvalArm],
    *,
    epochs: int = 3,
    cache: EvalCache | None = None,
    use_box: bool = False,
    agent_image: str | None = None,
    dry_run: bool = False,
    auth_mode: str = "auto",
) -> dict[str, list[SampleRun]]:
    """Run multi-arm × task × epoch ablation with repeat-scoped caching and verified isolation."""
    results: dict[str, list[SampleRun]] = {arm.name: [] for arm in arms}
    for task in tasks:
        task_digest = hash_paths([task.task_dir])
        for arm in arms:
            skill_digest = arm.skill_digest()
            expected_plugins = [p.name for p in arm.plugin_dirs]
            extra_key: dict[str, object] = {}
            if arm.driver != "claude":
                extra_key["driver"] = arm.driver
            if use_box:
                extra_key["use_box"] = True
            for epoch in range(epochs):
                ckey = make_cache_key(
                    "tier3-ablation-v2",
                    arm=arm.name,
                    model=arm.model,
                    effort=arm.effort,
                    task_digest=task_digest,
                    skill_digest=skill_digest,
                    repeat_index=epoch,
                    extra=extra_key or None,
                )
                cached = cache.get(ckey) if cache else None
                if cached is not None:
                    results[arm.name].append(
                        SampleRun(
                            task_id=task.name, epoch=epoch, score=float(cached["score"]),
                            tokens=int(cached.get("tokens", 0)), duration_sec=float(cached.get("duration_sec", 0.0)),
                            cached=True,
                        )
                    )
                    continue
                if dry_run:
                    results[arm.name].append(SampleRun(task_id=task.name, epoch=epoch, score=0.0, error="dry-run"))
                    continue
                with tempfile.TemporaryDirectory(prefix="fk-eval-ws-") as tmp_ws:
                    ws = stage_workspace(task, Path(tmp_ws))
                    if arm.driver == "claude":
                        rc, stdout, stderr, tokens, dur = run_claude_cli(
                            task.instruction,
                            cwd=ws,
                            model=arm.model,
                            effort=arm.effort,
                            plugin_dirs=arm.plugin_dirs,
                            timeout_sec=task.agent_timeout_sec,
                            auth_mode=auth_mode,
                            use_box=use_box,
                            box_image=agent_image or task.image,
                            cpus=task.cpus,
                            memory=task.memory,
                        )
                    else:
                        rc, stdout, stderr, tokens, dur = run_agent_cli(
                            arm.driver,
                            task.instruction,
                            cwd=ws,
                            model=arm.model,
                            effort=arm.effort,
                            plugin_dirs=arm.plugin_dirs,
                            timeout_sec=task.agent_timeout_sec,
                            auth_mode=auth_mode,
                            use_box=use_box,
                            box_image=agent_image or task.image,
                            cpus=task.cpus,
                            memory=task.memory,
                        )
                    if rc != 0:
                        results[arm.name].append(
                            SampleRun(task_id=task.name, epoch=epoch, score=0.0, tokens=tokens, duration_sec=dur, error=f"agent exit {rc}: {stderr[:200]}")
                        )
                        continue
                    iso_violations = verify_init_isolation(
                        stdout,
                        is_vanilla=arm.is_vanilla,
                        expected_plugins=expected_plugins,
                        driver=arm.driver,
                    )
                    if iso_violations:
                        results[arm.name].append(
                            SampleRun(task_id=task.name, epoch=epoch, score=0.0, tokens=tokens, duration_sec=dur, error="isolation violation: " + "; ".join(iso_violations))
                        )
                        continue
                    try:
                        rewards, _ = verify_workspace(task, ws, use_box=use_box)
                        score = float(rewards.get("reward", next(iter(rewards.values()))))
                    except Exception as exc:
                        results[arm.name].append(
                            SampleRun(task_id=task.name, epoch=epoch, score=0.0, tokens=tokens, duration_sec=dur, error=f"verifier error: {exc}")
                        )
                        continue
                    if cache:
                        cache.set(ckey, {"score": score, "tokens": tokens, "duration_sec": dur})
                    results[arm.name].append(SampleRun(task_id=task.name, epoch=epoch, score=score, tokens=tokens, duration_sec=dur))
    return results


def format_matrix(summaries: Sequence[ArmSummary], *, k: int = 1) -> str:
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
        lines.append(f"| {s.arm} | {s.n_tasks} | {s.n_runs} | {mean_s} | {pat_s} | {pk_s} | {s.total_tokens} | {s.cache_hits} | {verdict} |")
    return "\n".join(lines)
