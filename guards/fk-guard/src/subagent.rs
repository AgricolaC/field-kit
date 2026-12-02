//! Sub-agent spawn gate (`fk-guard subagent`).
//!
//! Full Rust parity with `plugins/core/hooks/subagent_gate.py`, plus pure-Rust
//! append-only trace telemetry (`$FIELD_KIT_STATE/trace-events.jsonl`) folded
//! lazily into `trace.sqlite` by `bin/fk-trace` (ADR-0040 Q3=A).

use crate::payload::{
    detect_harness, get_ci, realpath_lenient, state_dir, unquote_lenient, write_atomic, Harness,
};
use regex::Regex;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::os::unix::io::AsRawFd;
use std::path::{Component, Path, PathBuf};
use std::sync::OnceLock;
use std::time::{SystemTime, UNIX_EPOCH};

const APPROVAL_TTL_SECS: f64 = 24.0 * 3600.0;
const PLAN_RULE: &str = "rules/global.md: sub-agents run from an approved plan";
const SWARM_HARMLESS: &[&str] = &["status", "models", "title"];
const INVOKE_SUBAGENT: &str = "invoke_subagent";
const T3_SERVER: &str = "t3-code";
const AGENT_TYPES: &[&str] = &["implementer", "reviewer", "researcher", "ingester", "scribe"];
const CLAUDE_TYPED_SPAWNS: &[&str] = &["agent", "task"];

fn tag_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"\[plan:([A-Za-z0-9][A-Za-z0-9._-]*)/([A-Za-z0-9][A-Za-z0-9._-]*)\]").unwrap()
    })
}

fn t3_spawn_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(
            r"^(?:.*__|mcp_t3[-_]code_|t3[-_]code[:./])?(delegate_task|t3_thread_launch|create_threads)$",
        )
        .unwrap()
    })
}

fn t3_spawn_name(tool: &str) -> Option<String> {
    let lower = tool.trim().to_ascii_lowercase();
    t3_spawn_re()
        .captures(&lower)
        .and_then(|c| c.get(1))
        .map(|m| m.as_str().to_string())
}

fn now_secs_f64() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn timestamp_iso_approx() -> String {
    let secs = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    format!("{secs}")
}

fn collect_strings(node: &Value, out: &mut Vec<String>) {
    match node {
        Value::String(_) => {
            if let Value::String(s) = unquote_lenient(node) {
                out.push(s);
            }
        }
        Value::Object(map) => {
            for v in map.values() {
                collect_strings(v, out);
            }
        }
        Value::Array(arr) => {
            for item in arr {
                collect_strings(item, out);
            }
        }
        _ => {}
    }
}

fn parse_hook(raw: &str) -> Result<(String, Value, Map<String, Value>), String> {
    let val: Value = serde_json::from_str(raw).map_err(|e| format!("{e}"))?;
    let map = val
        .as_object()
        .ok_or_else(|| "hook input is not a JSON object".to_string())?
        .clone();

    if let Some(Value::Object(call)) = map.get("toolCall").or_else(|| map.get("tool_call")) {
        let name = call
            .get("name")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        let args = call
            .get("args")
            .cloned()
            .unwrap_or_else(|| Value::Object(Map::new()));
        return Ok((name, args, map));
    }

    let name = map
        .get("tool_name")
        .or_else(|| map.get("toolName"))
        .or_else(|| map.get("name"))
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    let args = map
        .get("tool_input")
        .or_else(|| map.get("toolInput"))
        .or_else(|| map.get("input"))
        .cloned()
        .unwrap_or_else(|| Value::Object(Map::new()));
    Ok((name, args, map))
}

fn mcp_call(args: &Value) -> (String, String) {
    let Some(map) = args.as_object() else {
        return (String::new(), String::new());
    };
    let server = get_ci(map, "servername")
        .or_else(|| get_ci(map, "server_name"))
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default()
        .trim()
        .to_ascii_lowercase();
    let mcp_tool = get_ci(map, "toolname")
        .or_else(|| get_ci(map, "tool_name"))
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default()
        .trim()
        .to_ascii_lowercase();
    (server, mcp_tool)
}

fn target_obj(args: &Map<String, Value>) -> Option<Map<String, Value>> {
    let raw = get_ci(args, "target").or_else(|| get_ci(args, "modelselection"))?;
    match raw {
        Value::Object(m) => Some(m),
        Value::String(s) => serde_json::from_str::<Value>(&s)
            .ok()
            .and_then(|v| v.as_object().cloned()),
        _ => None,
    }
}

fn requested_model(args: &Value) -> String {
    let Some(map) = args.as_object() else {
        return String::new();
    };
    let mut model = get_ci(map, "model")
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default();
    if model.is_empty() {
        if let Some(target) = target_obj(map) {
            model = get_ci(&target, "model")
                .and_then(|v| v.as_str().map(str::to_string))
                .unwrap_or_default();
        }
    }
    let trimmed = model.trim();
    if trimmed.eq_ignore_ascii_case("inherit") {
        String::new()
    } else {
        trimmed.to_string()
    }
}

fn requested_effort(args: &Value) -> String {
    let Some(map) = args.as_object() else {
        return String::new();
    };
    let mut effort = get_ci(map, "effort")
        .or_else(|| get_ci(map, "reasoning_effort"))
        .or_else(|| get_ci(map, "thinking_level"))
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default();

    if effort.is_empty() {
        if let Some(target) = target_obj(map) {
            let opts = get_ci(&target, "options").and_then(|v| match v {
                Value::String(s) => serde_json::from_str::<Value>(&s).ok(),
                other => Some(other),
            });
            match opts {
                Some(Value::Object(om)) => {
                    effort = get_ci(&om, "effort")
                        .or_else(|| get_ci(&om, "thinking_level"))
                        .or_else(|| get_ci(&om, "reasoning_effort"))
                        .and_then(|v| v.as_str().map(str::to_string))
                        .unwrap_or_default();
                }
                Some(Value::Array(arr)) => {
                    for item in arr {
                        if let Value::Object(om) = item {
                            let id = om
                                .get("id")
                                .and_then(|v| v.as_str())
                                .unwrap_or("")
                                .to_ascii_lowercase();
                            if matches!(id.as_str(), "effort" | "thinking_level" | "reasoning_effort") {
                                if let Some(val) = om.get("value").and_then(|v| v.as_str()) {
                                    effort = val.to_string();
                                    break;
                                }
                            }
                        }
                    }
                }
                _ => {}
            }
        }
    }
    effort.trim().to_ascii_lowercase()
}

fn how_to() -> String {
    format!(
        "({PLAN_RULE}.) To delegate, write {}/plans/<id>.json as \
         {{\"id\": \"<id>\", \"goal\": \"...\", \"budget\": {{\"spawns\": N}}, \"roles\": [{{\"name\": \"...\", \
         \"agent\": \"implementer|reviewer|researcher|ingester|scribe\", \"model\": \"...|inherit\", \"effort\": \"...\", \
         \"max\": 1, \"write_scope\": [\"path\", ...], \"skills\": [...], \"deliverable\": \"...\"}}]}} \
         (core:delegate's scripts/plan-file writes it from a plan document) \
         and put [plan:<id>/<role>] in each spawn's input.",
        state_dir().display()
    )
}

fn spawn_entries(tool: &str, args: &Value) -> Result<Vec<Value>, String> {
    let mut cur_tool = tool.to_string();
    let mut cur_args = args.clone();

    if cur_tool.trim().eq_ignore_ascii_case("call_mcp_tool") {
        let (server, mcp_tool) = mcp_call(&cur_args);
        if server.is_empty() || mcp_tool.is_empty() {
            return Err(format!(
                "Tool '{cur_tool}' has no readable ServerName/ToolName, so it needs the user. {}",
                how_to()
            ));
        }
        let map = cur_args.as_object().ok_or_else(|| {
            format!(
                "Tool '{cur_tool}' ({mcp_tool}) has no Arguments object, so it needs the user. {}",
                how_to()
            )
        })?;
        let inner = match get_ci(map, "arguments") {
            Some(Value::String(s)) => serde_json::from_str::<Value>(&s).map_err(|_| {
                format!(
                    "Tool '{cur_tool}' ({mcp_tool}) has unreadable Arguments, so it needs the user. {}",
                    how_to()
                )
            })?,
            Some(other) => other,
            None => Value::Null,
        };
        if !inner.is_object() {
            return Err(format!(
                "Tool '{cur_tool}' ({mcp_tool}) has no Arguments object, so it needs the user. {}",
                how_to()
            ));
        }
        cur_tool = mcp_tool;
        cur_args = inner;
    }

    if cur_tool.to_ascii_lowercase().contains(INVOKE_SUBAGENT) {
        let Some(map) = cur_args.as_object() else {
            return Err(format!(
                "Tool '{cur_tool}' has no readable arguments object, so it needs the user."
            ));
        };
        let has_list_key = map.keys().any(|k| k.eq_ignore_ascii_case("subagents"));
        if has_list_key {
            let raw_entries = match get_ci(map, "subagents") {
                Some(Value::String(s)) => serde_json::from_str::<Value>(&s).ok(),
                other => other,
            };
            if let Some(Value::Array(arr)) = raw_entries {
                if !arr.is_empty() && arr.iter().all(|e| e.is_object()) {
                    return Ok(arr);
                }
            }
            return Err(format!(
                "Tool '{cur_tool}' has no readable list of sub-agents, so it needs the user."
            ));
        }
        if ["prompt", "role", "typename", "model", "workspace"]
            .iter()
            .any(|k| get_ci(map, k).is_some())
        {
            return Ok(vec![cur_args]);
        }
        return Err(format!(
            "Tool '{cur_tool}' has no readable sub-agent payload, so it needs the user."
        ));
    }

    if t3_spawn_name(&cur_tool).as_deref() == Some("create_threads") {
        let raw_entries = cur_args.as_object().and_then(|map| {
            match get_ci(map, "threads") {
                Some(Value::String(s)) => serde_json::from_str::<Value>(&s).ok(),
                other => other,
            }
        });
        if let Some(Value::Array(arr)) = raw_entries {
            if !arr.is_empty() && arr.iter().all(|e| e.is_object()) {
                return Ok(arr);
            }
        }
        return Err(format!(
            "Tool '{cur_tool}' has no readable list of threads, so it needs the user. {}",
            how_to()
        ));
    }

    Ok(vec![cur_args])
}

fn scopes_overlap(a: &str, b: &str) -> bool {
    let pa: Vec<String> = Path::new(a)
        .components()
        .filter_map(|c| match c {
            Component::Normal(n) => Some(n.to_string_lossy().into_owned()),
            _ => None,
        })
        .collect();
    let pb: Vec<String> = Path::new(b)
        .components()
        .filter_map(|c| match c {
            Component::Normal(n) => Some(n.to_string_lossy().into_owned()),
            _ => None,
        })
        .collect();
    let n = pa.len().min(pb.len());
    pa[..n] == pb[..n]
}

fn validate_plan(plan: &Value, plan_id: &str) -> Vec<String> {
    let mut problems = Vec::new();
    let Some(map) = plan.as_object() else {
        return vec!["the plan is not a JSON object".to_string()];
    };
    if map.get("id").and_then(|v| v.as_str()) != Some(plan_id) {
        problems.push(format!("\"id\" must be \"{plan_id}\""));
    }
    let Some(roles) = map.get("roles").and_then(|v| v.as_array()) else {
        problems.push("\"roles\" must be a non-empty list".to_string());
        return problems;
    };
    if roles.is_empty() {
        problems.push("\"roles\" must be a non-empty list".to_string());
        return problems;
    }

    if let Some(budget) = map.get("budget") {
        let ok = budget.as_object().is_some_and(|bm| match bm.get("spawns") {
            None => true,
            Some(v) => v.as_i64().is_some_and(|n| n >= 1) && !v.is_boolean(),
        });
        if !ok {
            problems.push("\"budget\" must look like {\"spawns\": <positive int>}".to_string());
        }
    }

    if let Some(status) = map.get("status") {
        if !matches!(status.as_str(), Some("active" | "done")) {
            problems.push("\"status\" must be \"active\" or \"done\"".to_string());
        }
    }

    let mut names = HashSet::new();
    let mut scoped: Vec<(String, Vec<String>)> = Vec::new();
    for (i, role_val) in roles.iter().enumerate() {
        let Some(role) = role_val.as_object() else {
            problems.push(format!("role {i} is not an object"));
            continue;
        };
        for key in ["name", "model", "deliverable"] {
            if !role
                .get(key)
                .and_then(|v| v.as_str())
                .is_some_and(|s| !s.trim().is_empty())
            {
                problems.push(format!("role {i} needs a non-empty \"{key}\""));
            }
        }
        let rname = role
            .get("name")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        if !names.insert(rname.clone()) {
            problems.push(format!("role name '{rname}' appears twice"));
        }
        match role.get("write_scope").and_then(|v| v.as_array()) {
            Some(arr) if arr.iter().all(|v| v.is_string()) => {
                let paths: Vec<String> = arr
                    .iter()
                    .filter_map(|v| v.as_str().map(str::to_string))
                    .collect();
                if paths.iter().any(|s| {
                    s.starts_with('/')
                        || s.starts_with('~')
                        || Path::new(s)
                            .components()
                            .any(|c| matches!(c, Component::ParentDir))
                }) {
                    problems.push(format!(
                        "role {i} \"write_scope\" paths must be relative to the repository root"
                    ));
                }
                scoped.push((rname, paths));
            }
            _ => {
                problems.push(format!(
                    "role {i} needs \"write_scope\" as a list of paths ([] for read-only)"
                ));
            }
        }
        if let Some(agent) = role.get("agent") {
            if !agent
                .as_str()
                .is_some_and(|s| AGENT_TYPES.contains(&s))
            {
                problems.push(format!(
                    "role {i} \"agent\" must be one of {:?}",
                    AGENT_TYPES
                ));
            }
        }
        if let Some(effort) = role.get("effort") {
            if !effort.as_str().is_some_and(|s| !s.trim().is_empty()) {
                problems.push(format!("role {i} \"effort\" must be a non-empty string"));
            }
        }
        if let Some(max_v) = role.get("max") {
            if !(max_v.as_i64().is_some_and(|n| n >= 1) && !max_v.is_boolean()) {
                problems.push(format!("role {i} \"max\" must be a positive integer"));
            }
        }
        if let Some(skills) = role.get("skills") {
            if !skills
                .as_array()
                .is_some_and(|a| a.iter().all(|v| v.is_string()))
            {
                problems.push(format!("role {i} \"skills\" must be a list of skill names"));
            }
        }
    }

    for i in 0..scoped.len() {
        for j in (i + 1)..scoped.len() {
            let (na, sa) = &scoped[i];
            let (nb, sb) = &scoped[j];
            'outer: for x in sa {
                for y in sb {
                    if scopes_overlap(x, y) {
                        problems.push(format!(
                            "roles '{na}' and '{nb}' both write {x}; give each role its own paths, or make it one role with a higher max"
                        ));
                        break 'outer;
                    }
                }
            }
        }
    }

    problems
}

fn load_plan(plan_id: &str) -> Result<(Value, String), String> {
    let path = state_dir().join("plans").join(format!("{plan_id}.json"));
    let raw = fs::read(&path)
        .map_err(|_| format!("Plan '{plan_id}' does not exist at {}.", path.display()))?;
    let plan: Value = serde_json::from_slice(&raw)
        .map_err(|e| format!("Plan {} is not valid JSON: {e}.", path.display()))?;
    let problems = validate_plan(&plan, plan_id);
    if !problems.is_empty() {
        return Err(format!(
            "Plan {} is incomplete: {}.",
            path.display(),
            problems.join("; ")
        ));
    }
    let mut hasher = Sha256::new();
    hasher.update(&raw);
    let digest = format!("{:x}", hasher.finalize());
    Ok((plan, digest))
}

fn models_match(wanted: &str, got: &str) -> bool {
    if wanted.eq_ignore_ascii_case("inherit") {
        return got.is_empty();
    }
    let w = wanted.to_ascii_lowercase();
    let g = got.to_ascii_lowercase();
    !g.is_empty() && (w.contains(&g) || g.contains(&w))
}

fn role_max(role: &Value) -> i64 {
    role.get("max").and_then(|v| v.as_i64()).unwrap_or(1)
}

fn summary(plan: &Value, digest: &str) -> String {
    let id = plan.get("id").and_then(|v| v.as_str()).unwrap_or("");
    let roles = plan
        .get("roles")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default();
    let described: Vec<String> = roles
        .iter()
        .map(|r| {
            let mut bits = vec![r.get("name").and_then(|v| v.as_str()).unwrap_or("").to_string()];
            if let Some(agent) = r.get("agent").and_then(|v| v.as_str()) {
                if !agent.is_empty() {
                    bits.push(format!("({agent})"));
                }
            }
            let model = r.get("model").and_then(|v| v.as_str()).unwrap_or("");
            let effort = r.get("effort").and_then(|v| v.as_str()).unwrap_or("");
            if effort.is_empty() {
                bits.push(format!("on {model}"));
            } else {
                bits.push(format!("on {model}/{effort}"));
            }
            bits.push(format!("x{}", role_max(r)));
            let scope: Vec<&str> = r
                .get("write_scope")
                .and_then(|v| v.as_array())
                .map(|a| a.iter().filter_map(|x| x.as_str()).collect())
                .unwrap_or_default();
            let scope_str = if scope.is_empty() {
                "nothing".to_string()
            } else {
                scope.join(", ")
            };
            bits.push(format!("writing {scope_str}"));
            if let Some(skills) = r.get("skills").and_then(|v| v.as_array()) {
                let sk: Vec<&str> = skills.iter().filter_map(|x| x.as_str()).collect();
                if !sk.is_empty() {
                    bits.push(format!("loading {}", sk.join(", ")));
                }
            }
            let deliv = r.get("deliverable").and_then(|v| v.as_str()).unwrap_or("");
            format!("{}: {deliv}", bits.join(" "))
        })
        .collect();
    let budget = plan
        .get("budget")
        .and_then(|b| b.get("spawns"))
        .and_then(|v| v.as_i64());
    let limit = match budget {
        Some(n) if n > 0 => format!(" Budget: {n} spawns."),
        _ => String::new(),
    };
    format!(
        "Approving this spawn approves plan '{id}' ({}) for 24 hours.{limit} Roles: {}.",
        &digest[..12.min(digest.len())],
        described.join("; ")
    )
}

fn match_entry(args: &Value, tool: &str) -> Result<(Value, String, Value), String> {
    let mut strs = Vec::new();
    collect_strings(args, &mut strs);
    let mut tags: BTreeSet<(String, String)> = BTreeSet::new();
    let re = tag_re();
    for s in &strs {
        for cap in re.captures_iter(s) {
            tags.insert((cap[1].to_string(), cap[2].to_string()));
        }
    }
    if tags.is_empty() {
        return Err(format!("This spawn names no plan. {}", how_to()));
    }
    if tags.len() > 1 {
        let sorted: Vec<(String, String)> = tags.into_iter().collect();
        return Err(format!(
            "This spawn names more than one plan role: {:?}. Name exactly one.",
            sorted
        ));
    }
    let (plan_id, role_name) = tags.into_iter().next().unwrap();
    let (plan, digest) = load_plan(&plan_id)?;
    if plan.get("status").and_then(|v| v.as_str()) == Some("done") {
        return Err(format!(
            "Plan '{plan_id}' is marked done, so its approval no longer covers spawns. Reopen it or write a new plan."
        ));
    }
    let role = plan
        .get("roles")
        .and_then(|v| v.as_array())
        .and_then(|arr| {
            arr.iter()
                .find(|r| r.get("name").and_then(|v| v.as_str()) == Some(role_name.as_str()))
        })
        .cloned()
        .ok_or_else(|| {
            format!(
                "Plan '{plan_id}' has no role '{role_name}'. {}",
                summary(&plan, &digest)
            )
        })?;

    let wanted_model = role.get("model").and_then(|v| v.as_str()).unwrap_or("");
    let got_model = requested_model(args);
    if !models_match(wanted_model, &got_model) {
        let shown = if got_model.is_empty() {
            "no model (inherits the coordinator's)"
        } else {
            &got_model
        };
        return Err(format!(
            "Role '{role_name}' is planned on {wanted_model}, but this spawn asks for {shown}. {}",
            summary(&plan, &digest)
        ));
    }

    let wanted_effort = role
        .get("effort")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim()
        .to_ascii_lowercase();
    let got_effort = requested_effort(args);
    if !wanted_effort.is_empty() && wanted_effort != "inherit" && got_effort != wanted_effort {
        let shown = if got_effort.is_empty() {
            "no effort (inherits the coordinator's)"
        } else {
            &got_effort
        };
        return Err(format!(
            "Role '{role_name}' is planned at effort {wanted_effort}, but this spawn asks for {shown}. {}",
            summary(&plan, &digest)
        ));
    }

    if let Some(agent) = role.get("agent").and_then(|v| v.as_str()) {
        if !agent.is_empty() && CLAUDE_TYPED_SPAWNS.contains(&tool.to_ascii_lowercase().as_str()) {
            let kind = args
                .as_object()
                .and_then(|m| get_ci(m, "subagent_type"))
                .and_then(|v| v.as_str().map(str::to_string))
                .unwrap_or_default();
            let suffix = format!(":{agent}");
            if kind != agent && !kind.ends_with(&suffix) {
                let shown = if kind.is_empty() {
                    "general-purpose"
                } else {
                    &kind
                };
                return Err(format!(
                    "Role '{role_name}' is planned as agent '{agent}', but this spawn uses '{shown}'. {}",
                    summary(&plan, &digest)
                ));
            }
        }
    }

    Ok((plan, digest, role))
}

fn counts_path(digest: &str) -> PathBuf {
    state_dir().join("counts").join(format!("{digest}.json"))
}

fn spawn_counts(digest: &str) -> HashMap<String, i64> {
    fs::read_to_string(counts_path(digest))
        .ok()
        .and_then(|s| serde_json::from_str::<HashMap<String, i64>>(&s).ok())
        .unwrap_or_default()
}

fn over_budget(plan: &Value, digest: &str, wanted: &HashMap<String, i64>) -> Option<String> {
    let counts = spawn_counts(digest);
    let plan_id = plan.get("id").and_then(|v| v.as_str()).unwrap_or("");
    if let Some(roles) = plan.get("roles").and_then(|v| v.as_array()) {
        for role in roles {
            let rname = role.get("name").and_then(|v| v.as_str()).unwrap_or("");
            let extra = *wanted.get(rname).unwrap_or(&0);
            let used = *counts.get(rname).unwrap_or(&0);
            let rmax = role_max(role);
            if extra > 0 && used + extra > rmax {
                return Some(format!(
                    "Role '{rname}' has used {used} of its {rmax} spawn(s) in plan '{plan_id}'."
                ));
            }
        }
    }
    let budget = plan
        .get("budget")
        .and_then(|b| b.get("spawns"))
        .and_then(|v| v.as_i64())
        .unwrap_or(0);
    let total: i64 = counts.values().sum();
    let extra_total: i64 = wanted.values().sum();
    if budget > 0 && total + extra_total > budget {
        return Some(format!(
            "Plan '{plan_id}' has used {total} of its {budget}-spawn budget."
        ));
    }
    None
}

fn approval_path(digest: &str) -> PathBuf {
    state_dir().join("approvals").join(digest)
}

fn is_approved(digest: &str) -> bool {
    let Ok(meta) = fs::metadata(approval_path(digest)) else {
        return false;
    };
    let Ok(mtime) = meta.modified() else {
        return false;
    };
    let Ok(elapsed) = SystemTime::now().duration_since(mtime) else {
        return true;
    };
    elapsed.as_secs_f64() < APPROVAL_TTL_SECS
}

enum SpawnKind {
    Spawn,
    Allow,
    Defer,
    ForceAsk,
}

fn classify_spawn(harness: Harness, tool: &str, args: &Value) -> SpawnKind {
    if harness != Harness::Antigravity {
        return SpawnKind::Spawn;
    }
    let tl = tool.trim().to_ascii_lowercase();
    if tl == "call_mcp_tool" {
        let (server, mcp_tool) = mcp_call(args);
        if server.is_empty() || mcp_tool.is_empty() {
            return SpawnKind::ForceAsk;
        }
        if t3_spawn_name(&mcp_tool).is_some() {
            return if server == T3_SERVER {
                SpawnKind::Spawn
            } else {
                SpawnKind::ForceAsk
            };
        }
        return SpawnKind::Defer;
    }
    if t3_spawn_name(tool).is_some() {
        return SpawnKind::Spawn;
    }
    if tl.contains(INVOKE_SUBAGENT) {
        return SpawnKind::Spawn;
    }
    if tl.contains("subagent") {
        return SpawnKind::ForceAsk;
    }
    if tool == "swarm" || tool.ends_with("_swarm") || tool.ends_with("__swarm") {
        let action = args
            .as_object()
            .and_then(|m| m.get("action"))
            .map(unquote_lenient)
            .and_then(|v| v.as_str().map(|s| s.to_ascii_lowercase()))
            .unwrap_or_default();
        if action == "add" {
            return SpawnKind::Spawn;
        }
        if SWARM_HARMLESS.contains(&action.as_str()) {
            return SpawnKind::Allow;
        }
    }
    SpawnKind::ForceAsk
}

fn emit_pre(harness: Harness, decision: &str, reason: &str) {
    if harness == Harness::Antigravity {
        let out = if reason.is_empty() {
            json!({"decision": decision})
        } else {
            json!({"decision": decision, "reason": reason})
        };
        println!("{out}");
        return;
    }
    if decision == "defer" {
        return;
    }
    println!(
        "{}",
        json!({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
                "permissionDecisionReason": reason
            }
        })
    );
}

fn run_pre(harness: Harness, raw: &str) {
    let ask = if harness == Harness::Antigravity {
        "force_ask"
    } else {
        "ask"
    };
    let res: Result<(), String> = (|| {
        let (tool, args, _data) = parse_hook(raw).map_err(|e| {
            format!(
                "The sub-agent gate could not inspect this call ({e}), so it asks. {}",
                how_to()
            )
        })?;
        if tool.is_empty() {
            return Err(format!(
                "The sub-agent gate could not read a tool name, so it asks. {}",
                how_to()
            ));
        }
        match classify_spawn(harness, &tool, &args) {
            SpawnKind::Allow => {
                emit_pre(harness, "allow", "");
                return Ok(());
            }
            SpawnKind::Defer => {
                emit_pre(harness, "ask", "");
                return Ok(());
            }
            SpawnKind::ForceAsk => {
                return Err(format!(
                    "Tool '{tool}' changes delegated work outside a plan spawn, so it needs the user."
                ));
            }
            SpawnKind::Spawn => {}
        }

        let mut plans: BTreeMap<String, Value> = BTreeMap::new();
        let mut wanted: BTreeMap<String, HashMap<String, i64>> = BTreeMap::new();
        for entry in spawn_entries(&tool, &args)? {
            let (plan, digest, role) = match_entry(&entry, &tool)?;
            let rname = role
                .get("name")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string();
            plans.insert(digest.clone(), plan);
            *wanted.entry(digest).or_default().entry(rname).or_insert(0) += 1;
        }

        let pending: Vec<String> = plans
            .iter()
            .filter(|(d, _)| !is_approved(d))
            .map(|(d, p)| summary(p, d))
            .collect();
        if !pending.is_empty() {
            return Err(format!(
                "Tool '{tool}' starts delegated work. {}",
                pending.join(" ")
            ));
        }

        for (digest, plan) in &plans {
            if let Some(w) = wanted.get(digest) {
                if let Some(reason) = over_budget(plan, digest, w) {
                    return Err(format!(
                        "{reason} Approve this spawn as an exception, or raise the plan's limits. {}",
                        summary(plan, digest)
                    ));
                }
            }
        }

        emit_pre(
            harness,
            if harness == Harness::Antigravity {
                "allow"
            } else {
                "defer"
            },
            "",
        );
        Ok(())
    })();

    if let Err(reason) = res {
        emit_pre(harness, ask, &reason);
    }
}

fn extract_response_nodes(data: &Map<String, Value>) -> Vec<Map<String, Value>> {
    let mut raw_resp: Option<Value> = None;
    for key in ["tool_response", "toolResponse", "response", "result", "output"] {
        if let Some(v) = data.get(key) {
            if !v.is_null() {
                raw_resp = Some(v.clone());
                break;
            }
        }
    }
    if raw_resp.is_none() {
        if let Some(Value::Object(call)) = data.get("toolCall").or_else(|| data.get("tool_call")) {
            for key in ["result", "output", "response"] {
                if let Some(v) = call.get(key) {
                    if !v.is_null() {
                        raw_resp = Some(v.clone());
                        break;
                    }
                }
            }
        }
    }
    if let Some(Value::String(s)) = raw_resp {
        raw_resp = serde_json::from_str::<Value>(&s).ok();
    }
    match raw_resp {
        Some(Value::Array(arr)) => arr
            .into_iter()
            .filter_map(|v| v.as_object().cloned())
            .collect(),
        Some(Value::Object(map)) => {
            for list_key in ["threads", "subagents", "results"] {
                if let Some(Value::Array(sub)) = map.get(list_key) {
                    if sub.iter().all(|x| x.is_object()) {
                        return sub
                            .iter()
                            .filter_map(|x| x.as_object().cloned())
                            .collect();
                    }
                }
            }
            vec![map]
        }
        _ => Vec::new(),
    }
}

fn pick_str(node: &Map<String, Value>, keys: &[&str]) -> String {
    for k in keys {
        if let Some(Value::String(s)) = get_ci(node, k) {
            let trimmed = s.trim();
            if !trimmed.is_empty() {
                return trimmed.to_string();
            }
        }
    }
    String::new()
}

fn record_active_scopes(
    data: &Map<String, Value>,
    matched: &[(Value, String, Value)],
    entries: &[Value],
) {
    let resp_nodes = extract_response_nodes(data);
    let cwd_real = data
        .get("cwd")
        .and_then(|v| v.as_str())
        .filter(|s| !s.trim().is_empty())
        .map(|s| realpath_lenient(Path::new(s.trim())).to_string_lossy().into_owned())
        .unwrap_or_default();

    let mut updates_conv: Map<String, Value> = Map::new();
    let mut updates_wt: Map<String, Value> = Map::new();
    let now = now_secs_f64();
    let expires = now + APPROVAL_TTL_SECS;

    for (idx, (plan, _digest, role)) in matched.iter().enumerate() {
        let empty = Map::new();
        let resp = if idx < resp_nodes.len() {
            &resp_nodes[idx]
        } else if matched.len() == 1 && !resp_nodes.is_empty() {
            &resp_nodes[0]
        } else {
            &empty
        };
        let entry_map = entries
            .get(idx)
            .and_then(|v| v.as_object())
            .unwrap_or(&empty);

        let conv_id = pick_str(
            resp,
            &[
                "childthreadid",
                "child_thread_id",
                "conversationid",
                "conversation_id",
                "threadid",
                "thread_id",
            ],
        );
        let mut wt_path = pick_str(
            resp,
            &[
                "worktreepath",
                "worktree_path",
                "worktree",
                "checkoutpath",
                "checkout_path",
            ],
        );
        if wt_path.is_empty() {
            wt_path = pick_str(entry_map, &["worktreepath", "worktree_path"]);
        }
        if wt_path.is_empty() {
            if let Some(Value::Object(ws)) = get_ci(entry_map, "workspacestrategy") {
                wt_path = pick_str(&ws, &["worktreepath", "worktree_path"]);
            }
        }
        if conv_id.is_empty() && wt_path.is_empty() {
            continue;
        }
        let wt_real = if wt_path.is_empty() {
            String::new()
        } else {
            realpath_lenient(Path::new(&wt_path))
                .to_string_lossy()
                .into_owned()
        };
        let repo_root = if !wt_real.is_empty() {
            wt_real.clone()
        } else {
            cwd_real.clone()
        };
        let record = json!({
            "plan_id": plan.get("id").and_then(|v| v.as_str()).unwrap_or(""),
            "role": role.get("name").and_then(|v| v.as_str()).unwrap_or(""),
            "repo_root": repo_root,
            "expires_at": expires
        });
        if !conv_id.is_empty() {
            updates_conv.insert(conv_id, record.clone());
        }
        if !wt_real.is_empty() {
            updates_wt.insert(wt_real, record);
        }
    }

    if updates_conv.is_empty() && updates_wt.is_empty() {
        return;
    }

    let scopes_path = state_dir().join("active-scopes.json");
    if let Some(parent) = scopes_path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let lock_path = scopes_path.with_extension("lock");
    let Ok(lock) = OpenOptions::new()
        .create(true)
        .write(true)
        .truncate(false)
        .open(&lock_path)
    else {
        return;
    };
    unsafe {
        libc::flock(lock.as_raw_fd(), libc::LOCK_EX);
    }

    let current: Map<String, Value> = fs::read_to_string(&scopes_path)
        .ok()
        .and_then(|s| serde_json::from_str::<Value>(&s).ok())
        .and_then(|v| v.as_object().cloned())
        .unwrap_or_default();

    let mut by_conv = Map::new();
    if let Some(Value::Object(m)) = current.get("by_conversation") {
        for (k, v) in m {
            if v.get("expires_at").and_then(|x| x.as_f64()).unwrap_or(0.0) > now {
                by_conv.insert(k.clone(), v.clone());
            }
        }
    }
    let mut by_wt = Map::new();
    if let Some(Value::Object(m)) = current.get("by_worktree") {
        for (k, v) in m {
            if v.get("expires_at").and_then(|x| x.as_f64()).unwrap_or(0.0) > now {
                by_wt.insert(k.clone(), v.clone());
            }
        }
    }
    for (k, v) in updates_conv {
        by_conv.insert(k, v);
    }
    for (k, v) in updates_wt {
        by_wt.insert(k, v);
    }
    let _ = write_atomic(
        &scopes_path,
        json!({"by_conversation": by_conv, "by_worktree": by_wt})
            .to_string()
            .as_bytes(),
    );

    unsafe {
        libc::flock(lock.as_raw_fd(), libc::LOCK_UN);
    }
}

/// Append one trace-event batch to `$FIELD_KIT_STATE/trace-events.jsonl` (ADR-0040 Q3=A).
/// `bin/fk-trace` / `trace_store.py` folds pending JSONL rows lazily into `trace.sqlite`.
fn append_trace_event(harness: Harness, tool: &str, raw: &str, entries: &[Value]) {
    let st = state_dir();
    if fs::create_dir_all(&st).is_err() {
        return;
    }
    let path = st.join("trace-events.jsonl");
    let lock_path = st.join("trace-events.lock");
    let Ok(lock) = OpenOptions::new()
        .create(true)
        .write(true)
        .truncate(false)
        .open(&lock_path)
    else {
        return;
    };
    unsafe {
        libc::flock(lock.as_raw_fd(), libc::LOCK_EX);
    }
    let event = json!({
        "harness": harness.as_str(),
        "tool": tool,
        "raw": raw,
        "entries": entries,
        "recorded_at": timestamp_iso_approx()
    });
    if let Ok(mut fh) = OpenOptions::new().create(true).append(true).open(&path) {
        let _ = writeln!(fh, "{event}");
    }
    unsafe {
        libc::flock(lock.as_raw_fd(), libc::LOCK_UN);
    }
}

fn run_post(harness: Harness, raw: &str) {
    let mut ledger_tool = String::new();
    let mut ledger_entries: Vec<Value> = Vec::new();

    if let Ok((tool, args, data)) = parse_hook(raw) {
        if matches!(classify_spawn(harness, &tool, &args), SpawnKind::Spawn) {
            ledger_tool = tool.clone();
            if tool.trim().eq_ignore_ascii_case("call_mcp_tool") {
                let (_, mcp_tool) = mcp_call(&args);
                let normalized = t3_spawn_name(&mcp_tool).unwrap_or(mcp_tool);
                ledger_tool = format!("call_mcp_tool:{normalized}");
            }
            if let Ok(entries) = spawn_entries(&tool, &args) {
                let mut matched = Vec::new();
                let mut all_ok = true;
                for entry in &entries {
                    match match_entry(entry, &tool) {
                        Ok(m) => matched.push(m),
                        Err(_) => {
                            all_ok = false;
                            break;
                        }
                    }
                }
                if all_ok {
                    for (idx, (plan, digest, role)) in matched.iter().enumerate() {
                        let app_path = approval_path(digest);
                        if let Some(parent) = app_path.parent() {
                            let _ = fs::create_dir_all(parent);
                        }
                        if !is_approved(digest) {
                            let _ = fs::write(
                                &app_path,
                                format!("approved {}\n", timestamp_iso_approx()),
                            );
                        }
                        let cpath = counts_path(digest);
                        if let Some(parent) = cpath.parent() {
                            let _ = fs::create_dir_all(parent);
                        }
                        let lock_path = cpath.with_extension("lock");
                        let new_count = if let Ok(lock) = OpenOptions::new()
                            .create(true)
                            .write(true)
                            .truncate(false)
                            .open(&lock_path)
                        {
                            unsafe {
                                libc::flock(lock.as_raw_fd(), libc::LOCK_EX);
                            }
                            let mut counts = spawn_counts(digest);
                            let rname = role
                                .get("name")
                                .and_then(|v| v.as_str())
                                .unwrap_or("")
                                .to_string();
                            let c = counts.get(&rname).copied().unwrap_or(0) + 1;
                            counts.insert(rname, c);
                            if let Ok(s) = serde_json::to_string(&counts) {
                                let _ = write_atomic(&cpath, s.as_bytes());
                            }
                            unsafe {
                                libc::flock(lock.as_raw_fd(), libc::LOCK_UN);
                            }
                            c
                        } else {
                            1
                        };
                        ledger_entries.push(json!({
                            "plan_id": plan.get("id").and_then(|v| v.as_str()).unwrap_or(""),
                            "digest": digest,
                            "role": role,
                            "entry_index": idx,
                            "role_count": new_count
                        }));
                    }
                    record_active_scopes(&data, &matched, &entries);
                }
            }
        }
    }

    if harness == Harness::Antigravity {
        println!("{{}}");
    }
    if !ledger_entries.is_empty() {
        append_trace_event(harness, &ledger_tool, raw, &ledger_entries);
    }
}

pub fn run(args: &[String], raw: &str) -> i32 {
    let harness = detect_harness(args, raw, Harness::Claude);
    let is_post = args.iter().any(|a| a == "post" || a == "--post");
    if is_post {
        run_post(harness, raw);
    } else {
        run_pre(harness, raw);
    }
    0
}
