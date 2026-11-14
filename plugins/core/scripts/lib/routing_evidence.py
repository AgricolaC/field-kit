"""Conservative observations of structured Claude skill-routing events."""
import json


_SCHEMA = "field-kit.routing-observation/1"
_CAPABILITIES = [
    "observes structured root-level Claude Skill tool calls and paired tool results",
    "records directly reported Read input.file_path values ending in SKILL.md",
    "does not infer routing from prose, shell strings, or absent file reads",
    "does not establish whether any guidance existed outside observed file reads",
    "does not establish that natural routing was uninfluenced by prior prompt content",
]


def _canonical_json(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        return repr(value)


def _is_canonical_skill(skill):
    if not isinstance(skill, str) or skill.count(":") != 1:
        return False
    plugin, name = skill.split(":", 1)
    return bool(plugin and name and plugin.strip() == plugin and name.strip() == name)


def _normalise_skill(skill, known_skills):
    if not isinstance(skill, str) or not skill or skill.strip() != skill:
        return None
    if ":" in skill:
        return skill if _is_canonical_skill(skill) and skill in known_skills else None
    matches = sorted(item for item in known_skills if item.rsplit(":", 1)[-1] == skill)
    return matches[0] if len(matches) == 1 else None


def _parent_state(event):
    """Classify explicit nesting metadata without guessing malformed values."""
    if "parent_tool_use_id" not in event or event["parent_tool_use_id"] is None:
        return "root"
    parent_id = event["parent_tool_use_id"]
    if isinstance(parent_id, str) and parent_id.strip():
        return "nested"
    return "malformed"


def normalise_claude_events(events: list[dict], process_exit: int, known_skills: set[str]) -> dict:
    """Convert Claude JSONL events into auditable, conservative routing evidence.

    Only root assistant Skill calls with a unique, successful root tool result
    count as selected skills. A successful terminal event and zero process exit
    are also required before a run is considered complete.
    """
    observation = {
        "schema": _SCHEMA,
        "host": "claude",
        "delivery_mode": "natural",
        "coverage": "partial",
        "process_exit": process_exit if isinstance(process_exit, int) and not isinstance(process_exit, bool) else None,
        "terminal_success": False,
        "selected_skills": [],
        "evidence": [],
        "reasons": [],
        "exposure": {"skill_files": [], "guidance_absence": "unobserved"},
        "capabilities": list(_CAPABILITIES),
    }
    unsupported = set()
    incomplete = set()
    requests = []
    results = []
    terminals = []
    file_exposures = []
    known = set()
    terminal_root_seen = False

    if not isinstance(events, list):
        unsupported.add("events-not-list")
        events = []
    if not isinstance(known_skills, (set, frozenset)):
        unsupported.add("known-skills-not-set")
        known_skills = set()
    for skill in known_skills:
        if _is_canonical_skill(skill):
            known.add(skill)
        else:
            unsupported.add("known-skill-id-not-canonical")
    if observation["process_exit"] is None:
        incomplete.add("process-exit-invalid")

    def mark_delivery(event):
        marker = event.get("delivery_mode")
        if marker is not None and marker != "natural":
            observation["delivery_mode"] = str(marker)
            unsupported.add("explicit-or-unsupported-delivery-mode")
        for key in ("injected", "injection"):
            if key in event:
                if event[key] is True:
                    observation["delivery_mode"] = "explicit"
                    unsupported.add("explicit-or-unsupported-delivery-mode")
                elif event[key] is not False:
                    unsupported.add("malformed-delivery-marker")

    def add_request(event_index, tool_block, parent=None):
        if parent is not None:
            return
        tool_id = tool_block.get("id")
        name = tool_block.get("name")
        inputs = tool_block.get("input")
        if not isinstance(tool_id, str) or not tool_id or not isinstance(name, str) or not name or not isinstance(inputs, dict):
            unsupported.add("malformed-tool-use")
            return
        requests.append({
            "id": tool_id,
            "name": name,
            "input": inputs,
            "parent": parent,
            "event_index": event_index,
            "fingerprint": (name, _canonical_json(inputs), parent),
        })
        if name == "Read":
            file_path = inputs.get("file_path")
            if isinstance(file_path, str) and file_path.endswith("SKILL.md"):
                file_exposures.append({"event_index": event_index, "file_path": file_path, "tool_id": tool_id})

    def process_assistant(event_index, event):
        parent_state = _parent_state(event)
        if parent_state == "nested":
            return
        if parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            return
        message = event.get("message")
        if not isinstance(message, dict):
            unsupported.add("assistant-message-malformed")
            return
        if message.get("role", "assistant") != "assistant":
            unsupported.add("assistant-role-mismatch")
            return
        content = message.get("content")
        if not isinstance(content, list):
            unsupported.add("assistant-content-malformed")
            return
        for block in content:
            if not isinstance(block, dict):
                unsupported.add("assistant-content-block-malformed")
                continue
            block_type = block.get("type")
            if block_type == "text" and isinstance(block.get("text"), str):
                continue
            if block_type == "tool_use":
                add_request(event_index, block, None)
            elif block_type == "text":
                unsupported.add("assistant-text-block-malformed")
            else:
                unsupported.add("assistant-content-block-unsupported")

    def process_user(event_index, event):
        parent_state = _parent_state(event)
        if parent_state == "nested":
            return
        if parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            return
        message = event.get("message")
        if not isinstance(message, dict):
            unsupported.add("user-message-malformed")
            return
        if message.get("role", "user") != "user":
            unsupported.add("user-role-mismatch")
            return
        content = message.get("content")
        if not isinstance(content, list):
            unsupported.add("user-content-malformed")
            return
        for block in content:
            if not isinstance(block, dict):
                unsupported.add("user-content-block-malformed")
                continue
            block_type = block.get("type")
            if block_type == "text" and isinstance(block.get("text"), str):
                continue
            if block_type == "tool_result":
                tool_id = block.get("tool_use_id")
                is_error = block.get("is_error")
                if not isinstance(tool_id, str) or not tool_id:
                    unsupported.add("malformed-tool-result-id")
                    continue
                if not isinstance(is_error, bool):
                    incomplete.add("tool-result-status-unknown")
                results.append({
                    "id": tool_id,
                    "is_error": is_error if isinstance(is_error, bool) else None,
                    "content": block.get("content"),
                    "event_index": event_index,
                    "fingerprint": (is_error if isinstance(is_error, bool) else None, _canonical_json(block.get("content"))),
                })
            elif block_type == "text":
                unsupported.add("user-text-block-malformed")
            else:
                unsupported.add("user-content-block-unsupported")

    def process_terminal(event_index, event):
        nonlocal terminal_root_seen
        parent_state = _parent_state(event)
        if parent_state == "nested":
            return
        if parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            return
        if terminal_root_seen:
            incomplete.add("root-event-after-terminal")
        terminal_root_seen = True
        subtype = event.get("subtype")
        is_error = event.get("is_error")
        if not isinstance(subtype, str) or not subtype or not isinstance(is_error, bool):
            incomplete.add("terminal-status-unknown")
            terminals.append({"event_index": event_index, "subtype": subtype, "is_error": is_error})
            return
        terminals.append({"event_index": event_index, "subtype": subtype, "is_error": is_error})

    stream = None

    def process_full_event(event_index, event):
        event_type = event.get("type")
        if not isinstance(event_type, str):
            unsupported.add("event-type-malformed")
            return
        parent_state = _parent_state(event)
        if parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            return
        if parent_state == "nested":
            return
        if terminal_root_seen and event_type != "result":
            incomplete.add("root-event-after-terminal")
        if event_type == "system":
            if event.get("subtype") != "init":
                unsupported.add("system-event-unsupported")
            elif not isinstance(event.get("subtype"), str):
                unsupported.add("system-init-malformed")
        elif event_type == "assistant":
            process_assistant(event_index, event)
        elif event_type == "user":
            process_user(event_index, event)
        elif event_type == "result":
            process_terminal(event_index, event)
        else:
            unsupported.add("event-type-unsupported")

    for event_index, event in enumerate(events):
        if not isinstance(event, dict):
            unsupported.add("event-not-object")
            continue
        parent_state = _parent_state(event)
        if parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            continue
        if parent_state == "nested":
            continue
        mark_delivery(event)
        event_type = event.get("type")
        if not isinstance(event_type, str):
            unsupported.add("event-type-malformed")
            continue
        if event_type in {"assistant", "user", "system", "result"}:
            process_full_event(event_index, event)
            continue
        if event_type != "stream_event":
            unsupported.add("event-type-unsupported")
            continue
        if event.get("parent_tool_use_id") is not None:
            continue

        wrapped = event.get("event")
        if not isinstance(wrapped, dict):
            unsupported.add("stream-event-malformed")
            continue
        if "parent_tool_use_id" not in wrapped and "parent_tool_use_id" in event:
            wrapped = dict(wrapped, parent_tool_use_id=event.get("parent_tool_use_id"))
        wrapped_parent_state = _parent_state(wrapped)
        if wrapped_parent_state == "malformed":
            unsupported.add("parent-tool-use-id-malformed")
            continue
        if wrapped_parent_state == "nested":
            continue
        mark_delivery(wrapped)
        wrapped_type = wrapped.get("type")
        if not isinstance(wrapped_type, str):
            unsupported.add("stream-event-type-malformed")
            continue
        if wrapped_type in {"assistant", "user", "system", "result"}:
            process_full_event(event_index, wrapped)
            continue

        if terminal_root_seen:
            incomplete.add("root-event-after-terminal")
        parent = wrapped.get("parent_tool_use_id")
        if wrapped_type == "ping":
            continue
        if wrapped_type == "message_start":
            if stream is not None:
                incomplete.add("stream-message-overlap")
            message = wrapped.get("message")
            if not isinstance(message, dict) or message.get("role") != "assistant":
                unsupported.add("stream-message-start-malformed")
                stream = None
                continue
            initial_content = message.get("content", [])
            if not isinstance(initial_content, list) or initial_content:
                unsupported.add("stream-message-content-unsupported")
            stream = {"parent": parent, "blocks": {}, "start_index": event_index}
        elif wrapped_type == "content_block_start":
            block_index = wrapped.get("index")
            block = wrapped.get("content_block")
            if stream is None or not isinstance(block_index, int) or isinstance(block_index, bool) or not isinstance(block, dict):
                unsupported.add("stream-content-start-malformed")
                continue
            if block_index in stream["blocks"]:
                incomplete.add("stream-content-index-conflict")
                continue
            block_type = block.get("type")
            if not isinstance(block_type, str) or block_type not in {"text", "tool_use"}:
                unsupported.add("stream-content-block-unsupported")
                continue
            if block_type == "text" and not isinstance(block.get("text", ""), str):
                unsupported.add("stream-text-block-malformed")
                continue
            if block_type == "tool_use" and (
                not isinstance(block.get("id"), str)
                or not block.get("id")
                or not isinstance(block.get("name"), str)
                or not block.get("name")
                or not isinstance(block.get("input", {}), dict)
            ):
                unsupported.add("stream-tool-use-malformed")
                continue
            stream["blocks"][block_index] = {
                "block": block,
                "event_index": event_index,
                "partial_json": "",
                "stopped": False,
            }
        elif wrapped_type == "content_block_delta":
            block_index = wrapped.get("index")
            delta = wrapped.get("delta")
            if stream is None or not isinstance(block_index, int) or isinstance(block_index, bool) or not isinstance(delta, dict):
                unsupported.add("stream-content-delta-malformed")
                continue
            state = stream["blocks"].get(block_index)
            if state is None or state["stopped"]:
                incomplete.add("stream-content-delta-unpaired")
                continue
            delta_type = delta.get("type")
            if not isinstance(delta_type, str):
                unsupported.add("stream-content-delta-malformed")
                continue
            if delta_type == "text_delta" and isinstance(delta.get("text"), str):
                continue
            if delta_type == "input_json_delta" and isinstance(delta.get("partial_json"), str):
                state["partial_json"] += delta["partial_json"]
            elif delta_type in {"text_delta", "input_json_delta"}:
                unsupported.add("stream-content-delta-malformed")
            else:
                unsupported.add("stream-content-delta-unsupported")
        elif wrapped_type == "content_block_stop":
            block_index = wrapped.get("index")
            if stream is None or not isinstance(block_index, int) or isinstance(block_index, bool):
                unsupported.add("stream-content-stop-malformed")
                continue
            state = stream["blocks"].get(block_index)
            if state is None or state["stopped"]:
                incomplete.add("stream-content-stop-unpaired")
                continue
            state["stopped"] = True
            block = state["block"]
            if block.get("type") == "tool_use":
                inputs = block.get("input", {})
                if state["partial_json"]:
                    try:
                        decoded = json.loads(state["partial_json"])
                    except (TypeError, ValueError):
                        unsupported.add("stream-tool-input-json-malformed")
                        continue
                    if not isinstance(decoded, dict):
                        unsupported.add("stream-tool-input-not-object")
                        continue
                    inputs = dict(inputs)
                    inputs.update(decoded)
                add_request(
                    state["event_index"],
                    {"type": "tool_use", "id": block["id"], "name": block["name"], "input": inputs},
                    stream["parent"],
                )
        elif wrapped_type == "message_delta":
            if stream is None or not isinstance(wrapped.get("delta", {}), dict):
                unsupported.add("stream-message-delta-malformed")
        elif wrapped_type == "message_stop":
            if stream is None:
                incomplete.add("stream-message-stop-unpaired")
                continue
            if any(not block["stopped"] for block in stream["blocks"].values()):
                incomplete.add("stream-message-block-incomplete")
            stream = None
        else:
            unsupported.add("stream-event-type-unsupported")

    if stream is not None:
        incomplete.add("stream-message-incomplete")

    request_groups = {}
    for request in requests:
        request_groups.setdefault(request["id"], []).append(request)
    result_groups = {}
    for result in results:
        result_groups.setdefault(result["id"], []).append(result)

    unique_requests = {}
    latest_request_index = {}
    conflicting_ids = set()
    for tool_id, group in request_groups.items():
        latest_request_index[tool_id] = max(item["event_index"] for item in group)
        fingerprints = {item["fingerprint"] for item in group}
        if len(fingerprints) != 1:
            conflicting_ids.add(tool_id)
            incomplete.add("tool-use-id-conflict")
        else:
            unique_requests[tool_id] = min(group, key=lambda item: item["event_index"])

    unique_results = {}
    for tool_id, group in result_groups.items():
        fingerprints = {item["fingerprint"] for item in group}
        if len(fingerprints) != 1:
            conflicting_ids.add(tool_id)
            incomplete.add("tool-result-id-conflict")
        else:
            unique_results[tool_id] = min(group, key=lambda item: item["event_index"])

    for tool_id in result_groups:
        if tool_id not in request_groups:
            incomplete.add("orphan-tool-result")

    result_precedes_request = set()
    for tool_id, result in unique_results.items():
        if tool_id in latest_request_index and result["event_index"] <= latest_request_index[tool_id]:
            result_precedes_request.add(tool_id)
            incomplete.add("tool-result-before-request")

    selected = set()
    evidence = []
    exposure_paths = set()
    recorded_files = set()
    for exposure in file_exposures:
        file_path = exposure["file_path"]
        exposure_paths.add(file_path)
        key = (exposure["tool_id"], file_path)
        if key in recorded_files:
            continue
        recorded_files.add(key)
        result = unique_results.get(exposure["tool_id"])
        result_status = "reported"
        if exposure["tool_id"] in conflicting_ids:
            result_status = "conflict"
        elif exposure["tool_id"] in result_precedes_request:
            result_status = "predates_request"
        elif result is None:
            result_status = "attempt"
        elif result["is_error"] is True:
            result_status = "failed"
        elif result["is_error"] is None:
            result_status = "unknown"
        evidence.append({
            "event_index": exposure["event_index"],
            "kind": "skill_file_read",
            "skill_id": None,
            "file_path": file_path,
            "result": result_status,
        })

    for tool_id, request in unique_requests.items():
        if request["name"] != "Skill":
            continue
        requested_skill = request["input"].get("skill")
        canonical = _normalise_skill(requested_skill, known)
        if tool_id in conflicting_ids:
            result_status = "conflict"
        elif canonical is None:
            result_status = "unknown_skill"
            incomplete.add("skill-id-unknown-or-ambiguous")
        elif tool_id in result_precedes_request:
            result_status = "result_precedes_request"
        else:
            result_status = "missing"
            result = unique_results.get(tool_id)
            if result is None:
                incomplete.add("skill-tool-result-missing")
            elif result["is_error"] is True:
                result_status = "failed"
                incomplete.add("skill-tool-result-failed")
            elif result["is_error"] is None:
                result_status = "unknown_result"
                incomplete.add("skill-tool-result-status-unknown")
            else:
                result_status = "success"
                selected.add(canonical)
        if tool_id in conflicting_ids:
            incomplete.add("skill-tool-id-conflict")
        evidence.append({
            "event_index": request["event_index"],
            "kind": "skill_invocation",
            "skill_id": canonical,
            "requested_skill": requested_skill,
            "result": result_status,
        })

    terminal_fingerprints = {
        (item["subtype"], item["is_error"])
        for item in terminals
        if isinstance(item["subtype"], str) and isinstance(item["is_error"], bool)
    }
    if len(terminal_fingerprints) > 1:
        incomplete.add("terminal-result-conflict")
    process_ok = observation["process_exit"] == 0
    if observation["process_exit"] is not None and not process_ok:
        incomplete.add("process-exit-nonzero")
    successful_terminal = terminal_fingerprints == {("success", False)} and len(terminals) > 0
    observation["terminal_success"] = bool(successful_terminal and process_ok)
    if not terminals:
        incomplete.add("terminal-result-missing")
    elif not successful_terminal:
        incomplete.add("terminal-result-unsuccessful")

    observation["selected_skills"] = sorted(selected)
    observation["evidence"] = sorted(
        evidence,
        key=lambda item: (item["event_index"], item["kind"], item.get("skill_id") or "", item.get("file_path", "")),
    )
    observation["exposure"]["skill_files"] = sorted(exposure_paths)
    observation["reasons"] = sorted(unsupported | incomplete)
    if unsupported:
        observation["coverage"] = "unsupported"
    elif incomplete:
        observation["coverage"] = "partial"
    else:
        observation["coverage"] = "complete"
    return observation


def score_case(expected: set[str], observation: dict) -> dict:
    """Score one expected skill set, abstaining when evidence is incomplete."""
    malformed_expected = not isinstance(expected, (set, frozenset, list, tuple)) or any(
        not isinstance(skill, str) for skill in expected
    )
    expected_set = set(skill for skill in expected if isinstance(skill, str)) if not malformed_expected else set()
    expected_list = sorted(expected_set)
    if not isinstance(observation, dict):
        observation = {}
    raw_observed = observation.get("selected_skills", [])
    malformed_observed = not isinstance(raw_observed, (list, tuple, set, frozenset)) or any(
        not isinstance(skill, str) for skill in raw_observed
    )
    observed_set = set(skill for skill in raw_observed if isinstance(skill, str)) if not malformed_observed else set()
    extra = sorted(observed_set - expected_set)
    missing = sorted(expected_set - observed_set)
    coverage = observation.get("coverage", "unsupported")
    complete = (
        coverage == "complete"
        and observation.get("terminal_success") is True
        and observation.get("process_exit") == 0
        and observation.get("delivery_mode", "natural") == "natural"
        and not malformed_expected
        and not malformed_observed
    )
    reasons = list(observation.get("reasons", [])) if isinstance(observation.get("reasons", []), list) else []
    if malformed_expected:
        reasons.append("expected-skill-set-malformed")
    if malformed_observed:
        reasons.append("observed-skill-set-malformed")
    if observation.get("delivery_mode", "natural") != "natural":
        reasons.append("delivery-mode-not-natural")
    if not complete:
        if not reasons:
            reasons.append("observation-incomplete")
        outcome = "unobserved"
        failure = None
    elif expected_set == observed_set:
        outcome = "pass"
        failure = False
    else:
        outcome = "fail"
        failure = True
        reasons.append("selected-skills-mismatch")
    return {
        "expected": expected_list,
        "expected_label": "expect:none" if not expected_set else "expect:" + ",".join(expected_list),
        "observed": sorted(observed_set),
        "extra": extra,
        "missing": missing,
        "reasons": sorted(set(str(reason) for reason in reasons)),
        "coverage": coverage,
        "outcome": outcome,
        "failure": failure,
    }


def _metric(numerator, denominator):
    return {
        "value": numerator / denominator if denominator else None,
        "numerator": numerator,
        "denominator": denominator,
    }


def summarise_cases(results: list[dict]) -> dict:
    """Aggregate measured routing cases while retaining abstentions in totals."""
    if not isinstance(results, list):
        results = []
    total = len(results)
    measured = [item for item in results if isinstance(item, dict) and item.get("outcome") in {"pass", "fail"}]
    passed = [item for item in measured if item.get("outcome") == "pass"]
    failed = [item for item in measured if item.get("outcome") == "fail"]
    unobserved_count = total - len(measured)
    tp = fp = fn = 0
    negative_count = negative_correct = 0
    coverage_counts = {"complete": 0, "partial": 0, "unsupported": 0, "unknown": 0}
    for item in results:
        if not isinstance(item, dict):
            coverage_counts["unknown"] += 1
            continue
        coverage = item.get("coverage")
        coverage_counts[coverage if coverage in {"complete", "partial", "unsupported"} else "unknown"] += 1
    for item in measured:
        expected = set(item.get("expected", [])) if isinstance(item.get("expected", []), list) else set()
        observed = set(item.get("observed", [])) if isinstance(item.get("observed", []), list) else set()
        tp += len(expected & observed)
        fp += len(observed - expected)
        fn += len(expected - observed)
        if not expected:
            negative_count += 1
            if item.get("outcome") == "pass":
                negative_correct += 1
    return {
        "total_cases": total,
        "measured_cases": len(measured),
        "pass_cases": len(passed),
        "fail_cases": len(failed),
        "unobserved_cases": unobserved_count,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": _metric(tp, tp + fp),
        "recall": _metric(tp, tp + fn),
        "completed_negative_accuracy": _metric(negative_correct, negative_count),
        "abstentions": unobserved_count,
        "unknown_count": unobserved_count,
        "coverage": _metric(len(measured), total),
        "coverage_by_status": coverage_counts,
    }
