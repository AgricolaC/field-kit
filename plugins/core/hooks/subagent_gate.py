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

import fcntl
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
T3_SERVER = "t3-code"
T3_SPAWN_TOOLS = {"delegate_task", "t3_thread_launch", "create_threads"}
T3_SPAWN_RE = re.compile(
    r"^(?:.*__|mcp_t3[-_]code_|t3[-_]code[:./])?(delegate_task|t3_thread_launch|create_threads)$"
)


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


def _t3_spawn_name(tool: str) -> str | None:
    m = T3_SPAWN_RE.fullmatch(tool.strip().lower())
    return m.group(1) if m else None


def _mcp_call(args) -> tuple[str, str]:
    if not isinstance(args, dict):
        return "", ""
    server = str(_get(args, "servername") or _get(args, "server_name") or "").strip().lower()
    mcp_tool = str(_get(args, "toolname") or _get(args, "tool_name") or "").strip().lower()
    return server, mcp_tool


def _target_obj(args: dict) -> dict | None:
    target = _get(args, "target") or _get(args, "modelselection")
    if isinstance(target, str):
        try:
            target = json.loads(target)
        except json.JSONDecodeError:
            target = None
    return target if isinstance(target, dict) else None


def requested_model(args) -> str:
    if not isinstance(args, dict):
        return ""
    model = _get(args, "model")
    target = _target_obj(args)
    if not model and target is not None:
        model = _get(target, "model")
    model = str(model or "").strip()
    return "" if model.lower() == "inherit" else model


def spawn_entries(tool: str, args) -> list:
    """One entry per sub-agent the call starts. invoke_subagent and T3's
    create_threads carry a list; every other spawn tool starts one."""
    if tool.strip().lower() == "call_mcp_tool":
        server, mcp_tool = _mcp_call(args)
        if not server or not mcp_tool:
            raise Ask(f"Tool '{tool}' has no readable ServerName/ToolName, so it needs the user. " + how_to())
        inner = _get(args, "arguments")
        if isinstance(inner, str):
            try:
                inner = json.loads(inner)
            except json.JSONDecodeError:
                raise Ask(f"Tool '{tool}' ({mcp_tool}) has unreadable Arguments, so it needs the user. " + how_to())
        if not isinstance(inner, dict):
            raise Ask(f"Tool '{tool}' ({mcp_tool}) has no Arguments object, so it needs the user. " + how_to())
        tool, args = mcp_tool, inner
    if INVOKE_SUBAGENT in tool.lower():
        if not isinstance(args, dict):
            raise Ask(f"Tool '{tool}' has no readable arguments object, so it needs the user.")
        has_list_key = any(isinstance(k, str) and k.lower() == "subagents" for k in args)
        if has_list_key:
            entries = _get(args, "subagents")
            if isinstance(entries, str):
                try:
                    entries = json.loads(entries)
                except json.JSONDecodeError:
                    entries = None
            if not isinstance(entries, list) or not entries or not all(isinstance(e, dict) for e in entries):
                raise Ask(f"Tool '{tool}' has no readable list of sub-agents, so it needs the user.")
            return entries
        if any(_get(args, k) is not None for k in ("prompt", "role", "typename", "model", "workspace")):
            return [args]
        raise Ask(f"Tool '{tool}' has no readable sub-agent payload, so it needs the user.")
    if _t3_spawn_name(tool) == "create_threads":
        entries = _get(args, "threads") if isinstance(args, dict) else None
        if isinstance(entries, str):
            try:
                entries = json.loads(entries)
            except json.JSONDecodeError:
                entries = None
        if not isinstance(entries, list) or not entries or not all(isinstance(e, dict) for e in entries):
            raise Ask(f"Tool '{tool}' has no readable list of threads, so it needs the user. " + how_to())
        return entries
    return [args]


AGENT_TYPES = {"implementer", "reviewer", "researcher", "ingester", "scribe"}


def _scopes_overlap(a: str, b: str) -> bool:
    pa, pb = Path(a.strip("/")).parts, Path(b.strip("/")).parts
    n = min(len(pa), len(pb))
    return pa[:n] == pb[:n]


def validate_plan(plan, plan_id: str) -> list[str]:
    """Every problem with a plan, in words a coordinator can act on."""
    problems = []
    if not isinstance(plan, dict):
        return ["the plan is not a JSON object"]
    if plan.get("id") != plan_id:
        problems.append(f'"id" must be "{plan_id}"')
    roles = plan.get("roles")
    if not isinstance(roles, list) or not roles:
        return problems + ['"roles" must be a non-empty list']
    budget = plan.get("budget", {})
    if not isinstance(budget, dict) or not isinstance(budget.get("spawns", 1), int) or budget.get("spawns", 1) < 1:
        problems.append('"budget" must look like {"spawns": <positive int>}')
    if plan.get("status", "active") not in ("active", "done"):
        problems.append('"status" must be "active" or "done"')
    names = set()
    for i, role in enumerate(roles):
        if not isinstance(role, dict):
            problems.append(f"role {i} is not an object")
            continue
        for key in ("name", "model", "deliverable"):
            if not isinstance(role.get(key), str) or not role[key].strip():
                problems.append(f'role {i} needs a non-empty "{key}"')
        if role.get("name") in names:
            problems.append(f"role name '{role.get('name')}' appears twice")
        names.add(role.get("name"))
        scope = role.get("write_scope")
        if not isinstance(scope, list) or not all(isinstance(s, str) for s in scope):
            problems.append(f'role {i} needs "write_scope" as a list of paths ([] for read-only)')
        elif any(s.startswith(("/", "~")) or ".." in Path(s).parts for s in scope):
            problems.append(f'role {i} "write_scope" paths must be relative to the repository root')
        if "agent" in role and role["agent"] not in AGENT_TYPES:
            problems.append(f'role {i} "agent" must be one of {sorted(AGENT_TYPES)}')
        if "effort" in role and (not isinstance(role["effort"], str) or not role["effort"].strip()):
            problems.append(f'role {i} "effort" must be a non-empty string')
        if "max" in role and (not isinstance(role["max"], int) or role["max"] < 1):
            problems.append(f'role {i} "max" must be a positive integer')
        if "skills" in role and (not isinstance(role["skills"], list) or not all(isinstance(k, str) for k in role["skills"])):
            problems.append(f'role {i} "skills" must be a list of skill names')
    scoped = [r for r in roles if isinstance(r, dict) and isinstance(r.get("write_scope"), list)]
    for i, a in enumerate(scoped):
        for b in scoped[i + 1:]:
            clash = [(x, y) for x in a["write_scope"] for y in b["write_scope"] if _scopes_overlap(x, y)]
            if clash:
                problems.append(f"roles '{a.get('name')}' and '{b.get('name')}' both write {clash[0][0]}; "
                                "give each role its own paths, or make it one role with a higher max")
    return problems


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
    problems = validate_plan(plan, plan_id)
    if problems:
        raise Ask(f"Plan {path} is incomplete: {'; '.join(problems)}.")
    return plan, hashlib.sha256(raw).hexdigest()


def models_match(wanted: str, got: str) -> bool:
    if wanted.lower() == "inherit":
        return got == ""
    w, g = wanted.lower(), got.lower()
    return bool(g) and (w in g or g in w)


def requested_effort(args) -> str:
    """The effort a spawn asks for: Claude's effort, T3's target.options, or
    Antigravity's thinking level. Empty when the spawn names none."""
    if not isinstance(args, dict):
        return ""
    effort = _get(args, "effort") or _get(args, "reasoning_effort") or _get(args, "thinking_level")
    target = _target_obj(args)
    if not effort and target is not None:
        options = _get(target, "options")
        if isinstance(options, str):
            try:
                options = json.loads(options)
            except json.JSONDecodeError:
                options = None
        if isinstance(options, dict):
            effort = _get(options, "effort") or _get(options, "thinking_level") or _get(options, "reasoning_effort")
        elif isinstance(options, list):
            effort = next((o.get("value") for o in options if isinstance(o, dict)
                           and str(o.get("id", "")).lower() in ("effort", "thinking_level", "reasoning_effort")), None)
    return str(effort or "").strip().lower()


def role_max(role) -> int:
    return role.get("max", 1)


def summary(plan, digest: str) -> str:
    def describe(r):
        bits = [f"{r['name']}"]
        if r.get("agent"):
            bits.append(f"({r['agent']})")
        bits.append(f"on {r['model']}" + (f"/{r['effort']}" if r.get("effort") else ""))
        bits.append(f"x{role_max(r)}")
        bits.append(f"writing {', '.join(r['write_scope']) or 'nothing'}")
        if r.get("skills"):
            bits.append(f"loading {', '.join(r['skills'])}")
        return " ".join(bits) + f": {r['deliverable']}"
    budget = plan.get("budget", {}).get("spawns")
    limit = f" Budget: {budget} spawns." if budget else ""
    return (f"Approving this spawn approves plan '{plan['id']}' ({digest[:12]}) for 24 hours.{limit} "
            f"Roles: {'; '.join(describe(r) for r in plan['roles'])}.")


def how_to() -> str:
    return (
        f"({PLAN_RULE}.) To delegate, write {state_dir()}/plans/<id>.json as "
        '{"id": "<id>", "goal": "...", "budget": {"spawns": N}, "roles": [{"name": "...", '
        '"agent": "implementer|reviewer|researcher|ingester|scribe", "model": "...|inherit", "effort": "...", '
        '"max": 1, "write_scope": ["path", ...], "skills": [...], "deliverable": "..."}]} '
        "(core:delegate's scripts/plan-file writes it from a plan document) "
        "and put [plan:<id>/<role>] in each spawn's input."
    )


CLAUDE_TYPED_SPAWNS = {"agent", "task"}


def match(args, tool: str = ""):
    """Return (plan, digest, role) for a tagged spawn that fits its plan."""
    tags = {m.groups() for s in strings(args) for m in TAG.finditer(s)}
    if not tags:
        raise Ask("This spawn names no plan. " + how_to())
    if len(tags) > 1:
        raise Ask(f"This spawn names more than one plan role: {sorted(tags)}. Name exactly one.")
    plan_id, role_name = tags.pop()
    plan, digest = load_plan(plan_id)
    if plan.get("status") == "done":
        raise Ask(f"Plan '{plan_id}' is marked done, so its approval no longer covers spawns. "
                  "Reopen it or write a new plan.")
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
    wanted_effort = str(role.get("effort", "")).strip().lower()
    got_effort = requested_effort(args)
    if wanted_effort and wanted_effort != "inherit" and got_effort != wanted_effort:
        shown = got_effort or "no effort (inherits the coordinator's)"
        raise Ask(f"Role '{role_name}' is planned at effort {wanted_effort}, but this spawn asks for {shown}. "
                  + summary(plan, digest))
    if role.get("agent") and tool.lower() in CLAUDE_TYPED_SPAWNS:
        kind = str(_get(args, "subagent_type") or "") if isinstance(args, dict) else ""
        if kind != role["agent"] and not kind.endswith(":" + role["agent"]):
            raise Ask(f"Role '{role_name}' is planned as agent '{role['agent']}', but this spawn uses "
                      f"'{kind or 'general-purpose'}'. " + summary(plan, digest))
    return plan, digest, role


def counts_path(digest: str) -> Path:
    return state_dir() / "counts" / f"{digest}.json"


def spawn_counts(digest: str) -> dict:
    try:
        data = json.loads(counts_path(digest).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def over_budget(plan, digest: str, wanted: dict) -> str:
    """Why `wanted` (role name -> new spawns) would exceed the plan, or ''."""
    counts = spawn_counts(digest)
    for role in plan["roles"]:
        extra = wanted.get(role["name"], 0)
        used = counts.get(role["name"], 0)
        if extra and used + extra > role_max(role):
            return f"Role '{role['name']}' has used {used} of its {role_max(role)} spawn(s) in plan '{plan['id']}'."
    budget = plan.get("budget", {}).get("spawns")
    total = sum(counts.values())
    if budget and total + sum(wanted.values()) > budget:
        return f"Plan '{plan['id']}' has used {total} of its {budget}-spawn budget."
    return ""


def approval(digest: str) -> Path:
    return state_dir() / "approvals" / digest


def approved(digest: str) -> bool:
    try:
        return time.time() - approval(digest).stat().st_mtime < APPROVAL_TTL
    except OSError:
        return False


def is_spawn(harness: str, tool: str, args) -> bool | str | None:
    """True for a spawn, False for allow, 'defer' to hand back ('ask'), None to force_ask."""
    if harness != "antigravity":
        return True
    if tool.strip().lower() == "call_mcp_tool":
        server, mcp_tool = _mcp_call(args)
        if not server or not mcp_tool:
            return None
        if _t3_spawn_name(mcp_tool):
            return True if server == T3_SERVER else None
        return "defer"
    if _t3_spawn_name(tool):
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
        if kind == "defer":
            emit_pre(harness, "ask")
            return
        if kind is None:
            raise Ask(f"Tool '{tool}' changes delegated work outside a plan spawn, so it needs the user.")
        plans, wanted = {}, {}
        for entry in spawn_entries(tool, args):
            plan, digest, role = match(entry, tool)
            plans[digest] = plan
            wanted.setdefault(digest, {}).setdefault(role["name"], 0)
            wanted[digest][role["name"]] += 1
        pending = {d: p for d, p in plans.items() if not approved(d)}
        if pending:
            raise Ask(f"Tool '{tool}' starts delegated work. " + " ".join(summary(p, d) for d, p in pending.items()))
        for digest, plan in plans.items():
            reason = over_budget(plan, digest, wanted[digest])
            if reason:
                raise Ask(reason + " Approve this spawn as an exception, or raise the plan's limits. "
                          + summary(plan, digest))
        emit_pre(harness, "allow" if harness == "antigravity" else "defer")
    except Ask as exc:
        emit_pre(harness, ask, str(exc))
    except Exception as exc:  # fail closed on anything unexpected
        emit_pre(harness, ask, f"The sub-agent gate could not inspect this call ({exc}), so it asks. " + how_to())


def _extract_response_nodes(data: dict) -> list[dict]:
    """Collect tool response dicts from Claude Code or Antigravity PostToolUse payloads."""
    raw_resp = None
    for key in ("tool_response", "toolResponse", "response", "result", "output"):
        if data.get(key) is not None:
            raw_resp = data[key]
            break
    if raw_resp is None:
        call = data.get("toolCall") or data.get("tool_call")
        if isinstance(call, dict):
            for key in ("result", "output", "response"):
                if call.get(key) is not None:
                    raw_resp = call[key]
                    break
    if isinstance(raw_resp, str):
        try:
            raw_resp = json.loads(raw_resp)
        except json.JSONDecodeError:
            raw_resp = None
    if isinstance(raw_resp, list):
        return [x for x in raw_resp if isinstance(x, dict)]
    if isinstance(raw_resp, dict):
        for list_key in ("threads", "subagents", "results"):
            sub = raw_resp.get(list_key)
            if isinstance(sub, list) and all(isinstance(x, dict) for x in sub):
                return sub
        return [raw_resp]
    return []


def _pick_str(node: dict, keys: tuple[str, ...]) -> str:
    for k in keys:
        val = _get(node, k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _record_active_scopes(raw: str, matched: list, entries: list) -> None:
    """Best-effort recording of child conversation/worktree bindings in $STATE/active-scopes.json."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        return
    resp_nodes = _extract_response_nodes(data)
    cwd_raw = data.get("cwd")
    cwd_real = os.path.realpath(cwd_raw) if isinstance(cwd_raw, str) and cwd_raw.strip() else ""

    updates_conv: dict[str, dict] = {}
    updates_wt: dict[str, dict] = {}
    now = time.time()
    expires = now + APPROVAL_TTL

    for idx, (plan, _digest, role) in enumerate(matched):
        resp = resp_nodes[idx] if idx < len(resp_nodes) else (resp_nodes[0] if len(matched) == 1 and resp_nodes else {})
        entry_args = entries[idx] if idx < len(entries) and isinstance(entries[idx], dict) else {}

        conv_id = _pick_str(resp, ("childthreadid", "child_thread_id", "conversationid", "conversation_id", "threadid", "thread_id"))
        wt_path = _pick_str(resp, ("worktreepath", "worktree_path", "worktree", "checkoutpath", "checkout_path"))
        if not wt_path:
            wt_path = _pick_str(entry_args, ("worktreepath", "worktree_path"))
        if not wt_path:
            ws = _get(entry_args, "workspacestrategy")
            if isinstance(ws, dict):
                wt_path = _pick_str(ws, ("worktreepath", "worktree_path"))

        if not conv_id and not wt_path:
            continue
        wt_real = os.path.realpath(wt_path) if wt_path else ""
        repo_root = wt_real or cwd_real
        record = {"plan_id": plan["id"], "role": role["name"], "repo_root": repo_root, "expires_at": expires}
        if conv_id:
            updates_conv[conv_id] = record
        if wt_real:
            updates_wt[wt_real] = record

    if not updates_conv and not updates_wt:
        return

    scopes_path = state_dir() / "active-scopes.json"
    scopes_path.parent.mkdir(parents=True, exist_ok=True)
    with open(scopes_path.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            current = json.loads(scopes_path.read_text())
            if not isinstance(current, dict):
                current = {}
        except (OSError, json.JSONDecodeError):
            current = {}
        by_conv = {
            k: v for k, v in (current.get("by_conversation") or {}).items()
            if isinstance(v, dict) and float(v.get("expires_at") or 0) > now
        }
        by_wt = {
            k: v for k, v in (current.get("by_worktree") or {}).items()
            if isinstance(v, dict) and float(v.get("expires_at") or 0) > now
        }
        by_conv.update(updates_conv)
        by_wt.update(updates_wt)
        scopes_path.write_text(json.dumps({"by_conversation": by_conv, "by_worktree": by_wt}))


def post(harness: str, raw: str) -> None:
    tool = ""
    ledger_tool = ""
    ledger_entries = []
    try:
        tool, args = parse(raw)
        if is_spawn(harness, tool, args) is True:
            ledger_tool = tool
            if tool.strip().lower() == "call_mcp_tool":
                _, mcp_tool = _mcp_call(args)
                ledger_tool = f"call_mcp_tool:{_t3_spawn_name(mcp_tool) or mcp_tool}"
            # Every entry must match before anything is recorded.
            entries = spawn_entries(tool, args)
            matched = [match(entry, tool) for entry in entries]
            for idx, (plan, digest, role) in enumerate(matched):
                path = approval(digest)
                path.parent.mkdir(parents=True, exist_ok=True)
                if not approved(digest):
                    path.write_text(f"approved {time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n")
                counts_path(digest).parent.mkdir(parents=True, exist_ok=True)
                # Parallel spawns finish together; lock so no increment is lost.
                with open(counts_path(digest).with_suffix(".lock"), "w") as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX)
                    counts = spawn_counts(digest)
                    new_count = counts.get(role["name"], 0) + 1
                    counts[role["name"]] = new_count
                    counts_path(digest).write_text(json.dumps(counts))
                ledger_entries.append({
                    "plan_id": plan["id"],
                    "digest": digest,
                    "role": role,
                    "entry_index": idx,
                    "role_count": new_count,
                })
            try:
                _record_active_scopes(raw, matched, entries)
            except Exception:
                pass
    except Exception:
        pass  # never record an approval from input we could not read
    if harness == "antigravity":
        print("{}", flush=True)
    if ledger_entries:
        try:
            hooks_dir = str(Path(__file__).resolve().parent)
            if hooks_dir not in sys.path:
                sys.path.insert(0, hooks_dir)
            import trace_store
        except Exception as exc:
            try:
                state = state_dir()
                state.mkdir(parents=True, exist_ok=True)
                with (state / "trace-errors.log").open("a", encoding="utf-8") as fh:
                    clean = " ".join(str(exc).splitlines()).strip()
                    fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} trace_store import failed: {clean}\n")
            except Exception:
                pass
        else:
            try:
                trace_store.record_spawns(
                    state_dir(),
                    harness=harness,
                    tool=ledger_tool or tool,
                    raw=raw,
                    entries=ledger_entries,
                )
            except Exception as exc:
                trace_store.log_error(state_dir(), f"record_spawns failed: {exc}")


def main(argv: list[str]) -> int:
    harness = "antigravity" if "antigravity" in argv else "claude"
    raw = sys.stdin.read()
    if harness == "claude" and ('"toolCall"' in raw or '"tool_call"' in raw):
        harness = "antigravity"
    (post if "post" in argv else pre)(harness, raw)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
