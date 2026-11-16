#!/usr/bin/env python3
"""Sub-agent gate: spawns run from an approved plan file.

A coordinator writes a plan to $STATE/plans/<id>.json and tags each spawn
with [plan:<id>/<role>] anywhere in the spawn's input. The first spawn under
a plan is put to the user through the harness's own permission prompt, with
the whole plan in the reason, so approving it approves the plan. The
PostToolUse half records that approval: it only fires when the spawn ran,
and with an "ask" in front of it that only happens if the user said yes.

Later spawns that name a listed role with that role's model proceed. Anything
else asks again: no tag, an unknown plan or role, another model, an edited
plan (its hash changes), or an approval older than APPROVAL_TTL.

This guards against a cooperative agent delegating without approval. It does
not stop an agent that deliberately writes into $STATE/approvals.

Usage: subagent_gate.py [claude|antigravity] [pre|post]   (stdin: hook JSON)
State: $FIELD_KIT_STATE, else $XDG_STATE_HOME/field-kit, else ~/.local/state/field-kit
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

APPROVAL_TTL = 24 * 3600
TAG = re.compile(r"\[plan:([A-Za-z0-9][A-Za-z0-9._-]*)/([A-Za-z0-9][A-Za-z0-9._-]*)\]")
PLAN_RULE = "rules/global.md: sub-agents run from an approved plan"
# Antigravity's swarm tool: actions that only read or label are harmless;
# "add" spawns; anything else (kill, model) goes to the user.
SWARM_HARMLESS = {"status", "models", "title"}
# Antigravity's invoke_subagent spawns a list of sub-agents in one call, each
# with its own Model and Prompt. Its schema is not documented; read it loosely.
INVOKE_SUBAGENT = "invoke_subagent"


class Ask(Exception):
    """The spawn needs the user. The message is the reason shown."""


def state_dir() -> Path:
    if os.environ.get("FIELD_KIT_STATE"):
        return Path(os.environ["FIELD_KIT_STATE"])
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "field-kit"


def unquote(value):
    """Antigravity sometimes JSON-encodes string args a second time."""
    if isinstance(value, str) and len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def strings(node):
    if isinstance(node, str):
        yield unquote(node)
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from strings(item)


def parse(raw: str):
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("hook input is not a JSON object")
    call = data.get("toolCall") or data.get("tool_call")
    if isinstance(call, dict):
        return str(call.get("name") or ""), call.get("args") or {}
    name = data.get("tool_name") or data.get("toolName") or data.get("name") or ""
    args = data.get("tool_input") or data.get("toolInput") or data.get("input") or {}
    return str(name), args


def _get(node: dict, key: str):
    """Case-insensitive key lookup: Antigravity uses Model, Claude model."""
    for k, v in node.items():
        if isinstance(k, str) and k.lower() == key:
            return unquote(v)
    return None


def requested_model(args) -> str:
    if not isinstance(args, dict):
        return ""
    model = _get(args, "model")
    target = _get(args, "target")
    if not model and isinstance(target, dict):
        model = _get(target, "model")
    model = str(model or "").strip()
    return "" if model.lower() == "inherit" else model


def spawn_entries(tool: str, args) -> list:
    """One entry per sub-agent the call starts. invoke_subagent carries a
    list; every other spawn tool starts one."""
    if INVOKE_SUBAGENT not in tool.lower():
        return [args]
    entries = _get(args, "subagents") if isinstance(args, dict) else None
    if isinstance(entries, str):
        try:
            entries = json.loads(entries)
        except json.JSONDecodeError:
            entries = None
    if not isinstance(entries, list) or not entries or not all(isinstance(e, dict) for e in entries):
        raise Ask(f"Tool '{tool}' has no readable list of sub-agents, so it needs the user.")
    return entries


def load_plan(plan_id: str):
    path = state_dir() / "plans" / f"{plan_id}.json"
    try:
        raw = path.read_bytes()
    except OSError:
        raise Ask(f"Plan '{plan_id}' does not exist at {path}.")
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise Ask(f"Plan {path} is not valid JSON: {exc}.")
    problems = []
    if not isinstance(plan, dict) or plan.get("id") != plan_id:
        problems.append(f'"id" must be "{plan_id}"')
    roles = plan.get("roles") if isinstance(plan, dict) else None
    if not isinstance(roles, list) or not roles:
        problems.append('"roles" must be a non-empty list')
        roles = []
    for i, role in enumerate(roles):
        if not isinstance(role, dict):
            problems.append(f"role {i} is not an object")
            continue
        for key in ("name", "model", "deliverable"):
            if not isinstance(role.get(key), str) or not role[key].strip():
                problems.append(f'role {i} needs a non-empty "{key}"')
        scope = role.get("write_scope")
        if not isinstance(scope, list) or not all(isinstance(s, str) for s in scope):
            problems.append(f'role {i} needs "write_scope" as a list of paths ([] for read-only)')
    if problems:
        raise Ask(f"Plan {path} is incomplete: {'; '.join(problems)}.")
    return plan, hashlib.sha256(raw).hexdigest()


def models_match(wanted: str, got: str) -> bool:
    if wanted.lower() == "inherit":
        return got == ""
    w, g = wanted.lower(), got.lower()
    return bool(g) and (w in g or g in w)


def summary(plan, digest: str) -> str:
    roles = "; ".join(
        f"{r['name']} on {r['model']} writing {', '.join(r['write_scope']) or 'nothing'}: {r['deliverable']}"
        for r in plan["roles"]
    )
    return f"Approving this spawn approves plan '{plan['id']}' ({digest[:12]}) for 24 hours. Roles: {roles}."


def how_to() -> str:
    return (
        f"({PLAN_RULE}.) To delegate, write {state_dir()}/plans/<id>.json as "
        '{"id": "<id>", "goal": "...", "roles": [{"name": "...", "model": "haiku|sonnet|...|inherit", '
        '"write_scope": ["path", ...], "deliverable": "..."}]} and put [plan:<id>/<role>] in each spawn\'s input.'
    )


def match(args):
    """Return (plan, digest, role) for a tagged spawn that fits its plan."""
    tags = {m.groups() for s in strings(args) for m in TAG.finditer(s)}
    if not tags:
        raise Ask("This spawn names no plan. " + how_to())
    if len(tags) > 1:
        raise Ask(f"This spawn names more than one plan role: {sorted(tags)}. Name exactly one.")
    plan_id, role_name = tags.pop()
    plan, digest = load_plan(plan_id)
    role = next((r for r in plan["roles"] if r["name"] == role_name), None)
    if role is None:
        raise Ask(f"Plan '{plan_id}' has no role '{role_name}'. " + summary(plan, digest))
    got = requested_model(args)
    if not models_match(role["model"], got):
        shown = got or "no model (inherits the coordinator's)"
        raise Ask(
            f"Role '{role_name}' is planned on {role['model']}, but this spawn asks for {shown}. "
            + summary(plan, digest)
        )
    return plan, digest, role


def approval(digest: str) -> Path:
    return state_dir() / "approvals" / digest


def approved(digest: str) -> bool:
    try:
        return time.time() - approval(digest).stat().st_mtime < APPROVAL_TTL
    except OSError:
        return False


def is_spawn(harness: str, tool: str, args) -> bool | None:
    """True for a spawn, False for a harmless call, None to ask anyway."""
    if harness != "antigravity":
        return True
    if INVOKE_SUBAGENT in tool.lower():
        return True
    if "subagent" in tool.lower():
        return None  # define_subagent, manage_subagents: not a planned spawn
    if tool == "swarm" or tool.endswith("_swarm") or tool.endswith("__swarm"):
        action = unquote(args.get("action")) if isinstance(args, dict) else None
        action = str(action or "").lower()
        if action == "add":
            return True
        if action in SWARM_HARMLESS:
            return False
    return None


def emit_pre(harness: str, decision: str, reason: str = "") -> None:
    if harness == "antigravity":
        out = {"decision": decision}
        if reason:
            out["reason"] = reason
        print(json.dumps(out))
        return
    if decision == "defer":
        return  # Claude Code: no output leaves the call to the normal permission flow.
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }))


def pre(harness: str, raw: str) -> None:
    ask = "force_ask" if harness == "antigravity" else "ask"
    try:
        tool, args = parse(raw)
        if not tool:
            raise Ask("The sub-agent gate could not read a tool name, so it asks. " + how_to())
        kind = is_spawn(harness, tool, args)
        if kind is False:
            emit_pre(harness, "allow")
            return
        if kind is None:
            raise Ask(f"Tool '{tool}' changes delegated work outside a plan spawn, so it needs the user.")
        pending = {}
        for entry in spawn_entries(tool, args):
            plan, digest, _ = match(entry)
            if not approved(digest):
                pending[digest] = plan
        if not pending:
            emit_pre(harness, "allow" if harness == "antigravity" else "defer")
            return
        raise Ask(f"Tool '{tool}' starts delegated work. " + " ".join(summary(p, d) for d, p in pending.items()))
    except Ask as exc:
        emit_pre(harness, ask, str(exc))
    except Exception as exc:  # fail closed on anything unexpected
        emit_pre(harness, ask, f"The sub-agent gate could not inspect this call ({exc}), so it asks. " + how_to())


def post(harness: str, raw: str) -> None:
    try:
        tool, args = parse(raw)
        if is_spawn(harness, tool, args):
            # Every entry must match before anything is recorded.
            digests = {match(entry)[1] for entry in spawn_entries(tool, args)}
            for digest in digests:
                path = approval(digest)
                path.parent.mkdir(parents=True, exist_ok=True)
                if not approved(digest):
                    path.write_text(f"approved {time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n")
    except Exception:
        pass  # never record an approval from input we could not read
    if harness == "antigravity":
        print("{}")


def main(argv: list[str]) -> int:
    harness = "antigravity" if "antigravity" in argv else "claude"
    raw = sys.stdin.read()
    if harness == "claude" and ('"toolCall"' in raw or '"tool_call"' in raw):
        harness = "antigravity"
    (post if "post" in argv else pre)(harness, raw)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
