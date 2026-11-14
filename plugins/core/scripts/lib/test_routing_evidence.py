"""Contracts for conservative Claude skill-routing observations."""
import unittest

from routing_evidence import (
    normalise_claude_events,
    score_case,
    summarise_cases,
)


FLOW = "core:flow"
OTHER = "vault:polyglow"


def assistant(index, content, parent=None):
    event = {
        "type": "assistant",
        "message": {"type": "message", "role": "assistant", "content": content},
    }
    if parent is not None:
        event["parent_tool_use_id"] = parent
    return event


def skill_use(tool_id="toolu-1", skill=FLOW, parent=None):
    block = {"type": "tool_use", "id": tool_id, "name": "Skill", "input": {"skill": skill}}
    return assistant(0, [block], parent)


def tool_result(tool_id="toolu-1", is_error=False, content="loaded", parent=None):
    block = {
        "type": "tool_result",
        "tool_use_id": tool_id,
        "is_error": is_error,
        "content": content,
    }
    event = {"type": "user", "message": {"type": "message", "role": "user", "content": [block]}}
    if parent is not None:
        event["parent_tool_use_id"] = parent
    return event


def terminal(exit_code=0, success=True):
    return {
        "type": "result",
        "subtype": "success" if success else "error",
        "is_error": not success,
    }


def run(events, process_exit=0, known=None):
    return normalise_claude_events(
        events,
        process_exit,
        known if known is not None else {FLOW, OTHER},
    )


def complete_skill(skill=FLOW, tool_id="toolu-1"):
    return run(
        [
            {"type": "system", "subtype": "init", "session_id": "s1"},
            skill_use(tool_id=tool_id, skill=skill),
            tool_result(tool_id=tool_id),
            terminal(),
        ]
    )


class NormaliseClaudeEventsTests(unittest.TestCase):
    def test_prose_mention_is_not_a_skill_selection(self):
        observation = run(
            [
                assistant(0, [{"type": "text", "text": "I will use core:flow."}]),
                terminal(),
            ]
        )
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(observation["selected_skills"], [])
        self.assertEqual(score_case(set(), observation)["outcome"], "pass")

    def test_successful_root_skill_pair_selects_canonical_id(self):
        observation = complete_skill()
        self.assertEqual(observation["schema"], "field-kit.routing-observation/1")
        self.assertEqual(observation["host"], "claude")
        self.assertEqual(observation["delivery_mode"], "natural")
        self.assertEqual(observation["coverage"], "complete")
        self.assertTrue(observation["terminal_success"])
        self.assertEqual(observation["selected_skills"], [FLOW])
        self.assertEqual(observation["evidence"][0]["kind"], "skill_invocation")
        self.assertEqual(observation["evidence"][0]["result"], "success")

    def test_failed_skill_result_is_attempt_and_cannot_pass(self):
        observation = run([skill_use(), tool_result(is_error=True), terminal()])
        scored = score_case({FLOW}, observation)
        self.assertEqual(observation["selected_skills"], [])
        self.assertEqual(observation["coverage"], "partial")
        self.assertEqual(scored["outcome"], "unobserved")

    def test_missing_skill_result_is_incomplete(self):
        observation = run([skill_use(), terminal()])
        self.assertEqual(observation["selected_skills"], [])
        self.assertEqual(observation["coverage"], "partial")
        self.assertEqual(score_case({FLOW}, observation)["outcome"], "unobserved")

    def test_identical_duplicate_ids_are_deduplicated(self):
        use = skill_use()
        result = tool_result()
        observation = run([use, use.copy(), result, result.copy(), terminal()])
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(observation["selected_skills"], [FLOW])
        self.assertEqual(len(observation["evidence"]), 1)

    def test_conflicting_duplicate_ids_cannot_create_a_pass(self):
        observation = run(
            [skill_use(skill=FLOW), skill_use(skill=OTHER), tool_result(), terminal()]
        )
        self.assertEqual(observation["selected_skills"], [])
        self.assertNotEqual(observation["coverage"], "complete")
        self.assertEqual(score_case({FLOW}, observation)["outcome"], "unobserved")

    def test_unique_unqualified_alias_resolves_but_collision_does_not(self):
        unique = run(
            [skill_use(skill="polyglow"), tool_result(), terminal()],
            known={FLOW, OTHER},
        )
        self.assertEqual(unique["selected_skills"], [OTHER])
        ambiguous = run(
            [skill_use(skill="flow"), tool_result(), terminal()],
            known={"core:flow", "vault:flow"},
        )
        self.assertEqual(ambiguous["selected_skills"], [])
        self.assertNotEqual(ambiguous["coverage"], "complete")
        self.assertEqual(score_case({"core:flow"}, ambiguous)["outcome"], "unobserved")

    def test_root_skill_call_counts_and_nested_calls_are_ignored(self):
        observation = run(
            [
                skill_use(tool_id="root"),
                skill_use(tool_id="nested", skill=OTHER, parent="root"),
                tool_result(tool_id="root"),
                tool_result(tool_id="nested", parent="root"),
                terminal(),
            ]
        )
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(observation["selected_skills"], [FLOW])

    def test_nested_only_skill_call_does_not_count_as_root_selection(self):
        observation = run(
            [
                skill_use(tool_id="nested", skill=OTHER, parent="parent"),
                tool_result(tool_id="nested", parent="parent"),
                terminal(),
            ]
        )
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(observation["selected_skills"], [])

    def test_unknown_skill_and_malformed_or_unknown_shapes_never_prove_a_pass(self):
        unknown = run([skill_use(skill="mystery:skill"), tool_result(), terminal()])
        self.assertEqual(unknown["selected_skills"], [])
        self.assertNotEqual(unknown["coverage"], "complete")
        malformed = run([{"type": "assistant", "message": {"content": "not a list"}}, terminal()])
        self.assertEqual(malformed["coverage"], "unsupported")
        unknown_event = run([{"type": "future_event", "payload": {}}, terminal()])
        self.assertEqual(unknown_event["coverage"], "unsupported")
        self.assertEqual(score_case(set(), unknown_event)["outcome"], "unobserved")

    def test_unhashable_event_content_wrapper_and_delta_types_are_unsupported(self):
        def wrapped(event):
            return {"type": "stream_event", "event": event}

        start = wrapped({"type": "message_start", "message": {"role": "assistant", "content": []}})
        text_block = wrapped({
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "text", "text": ""},
        })
        malformed_cases = [
            [{"type": []}],
            [{"type": {}}],
            [assistant(0, [{"type": []}])],
            [{"type": "stream_event", "event": []}],
            [wrapped({"type": []})],
            [wrapped({"type": {}})],
            [
                start,
                wrapped({
                    "type": "content_block_start",
                    "index": 0,
                    "content_block": {"type": []},
                }),
            ],
            [
                start,
                wrapped({
                    "type": "content_block_start",
                    "index": 0,
                    "content_block": {"type": {}},
                }),
            ],
            [start, text_block, wrapped({
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": []},
            })],
            [start, text_block, wrapped({
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": {}},
            })],
        ]
        for malformed in malformed_cases:
            with self.subTest(event=malformed):
                observation = run([*malformed, terminal()])
                self.assertEqual(observation["coverage"], "unsupported")
                self.assertEqual(score_case(set(), observation)["outcome"], "unobserved")

    def test_stream_event_wrapper_reconstructs_a_successful_skill_call(self):
        events = [
            {"type": "stream_event", "event": {"type": "message_start", "message": {"id": "m1", "role": "assistant", "content": []}}},
            {"type": "stream_event", "event": {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": "toolu-stream", "name": "Skill", "input": {}}}},
            {"type": "stream_event", "event": {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": '{"skill":"core:flow"}'}}},
            {"type": "stream_event", "event": {"type": "content_block_stop", "index": 0}},
            {"type": "stream_event", "event": {"type": "message_stop"}},
            tool_result(tool_id="toolu-stream"),
            terminal(),
        ]
        observation = run(events)
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(observation["selected_skills"], [FLOW])

    def test_malformed_or_truncated_stream_event_is_not_complete(self):
        observation = run(
            [
                {"type": "stream_event", "event": {"type": "message_start", "message": {"role": "assistant", "content": []}}},
                {"type": "stream_event", "event": {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": "toolu-x", "name": "Skill", "input": {}}}},
                terminal(),
            ]
        )
        self.assertNotEqual(observation["coverage"], "complete")
        self.assertEqual(score_case(set(), observation)["outcome"], "unobserved")

    def test_complete_text_only_run_measures_no_structured_invocation(self):
        observation = run([assistant(0, [{"type": "text", "text": "Done."}]), terminal()])
        self.assertEqual(observation["coverage"], "complete")
        self.assertEqual(score_case(set(), observation)["outcome"], "pass")
        self.assertEqual(observation["exposure"]["guidance_absence"], "unobserved")

    def test_truncated_negative_and_process_failure_are_unobserved(self):
        truncated = run([assistant(0, [{"type": "text", "text": "Done."}])])
        process_error = run([assistant(0, [{"type": "text", "text": "Done."}]), terminal()], process_exit=2)
        self.assertEqual(score_case(set(), truncated)["outcome"], "unobserved")
        self.assertEqual(score_case(set(), process_error)["outcome"], "unobserved")

    def test_nested_terminal_cannot_complete_root_text_only_run(self):
        nested_terminal = terminal()
        nested_terminal["parent_tool_use_id"] = "subagent-tool"
        wrapped_nested_terminal = {
            "type": "stream_event",
            "event": {
                "type": "result",
                "subtype": "success",
                "is_error": False,
                "parent_tool_use_id": "subagent-tool",
            },
        }
        for completion in (nested_terminal, wrapped_nested_terminal):
            with self.subTest(completion=completion):
                observation = run([assistant(0, [{"type": "text", "text": "Done."}]), completion])
                self.assertNotEqual(observation["coverage"], "complete")
                self.assertFalse(observation["terminal_success"])
                self.assertEqual(score_case(set(), observation)["outcome"], "unobserved")

    def test_skill_result_must_follow_its_root_request(self):
        observation = run([tool_result(), skill_use(), terminal()])
        self.assertEqual(observation["selected_skills"], [])
        self.assertNotEqual(observation["coverage"], "complete")
        self.assertEqual(score_case({FLOW}, observation)["outcome"], "unobserved")

    def test_malformed_parent_metadata_cannot_hide_skill_traffic_as_nested(self):
        observation = run(
            [
                skill_use(parent=7),
                tool_result(parent=7),
                terminal(),
            ]
        )
        self.assertEqual(observation["coverage"], "unsupported")
        self.assertEqual(score_case(set(), observation)["outcome"], "unobserved")

    def test_root_skill_traffic_after_terminal_makes_run_incomplete(self):
        observation = run([terminal(), skill_use(), tool_result()])
        self.assertNotEqual(observation["coverage"], "complete")
        self.assertEqual(score_case({FLOW}, observation)["outcome"], "unobserved")

    def test_read_skill_file_is_reported_as_file_exposure(self):
        read = assistant(
            0,
            [{"type": "tool_use", "id": "read-1", "name": "Read", "input": {"file_path": "/repo/plugins/core/skills/flow/SKILL.md"}}],
        )
        observation = run([read, tool_result(tool_id="read-1"), terminal()])
        self.assertEqual(observation["exposure"]["skill_files"], ["/repo/plugins/core/skills/flow/SKILL.md"])
        self.assertEqual(observation["exposure"]["guidance_absence"], "unobserved")
        self.assertTrue(any(item["kind"] == "skill_file_read" for item in observation["evidence"]))

    def test_explicit_injection_marker_never_proves_natural_discovery(self):
        injected = skill_use()
        injected["delivery_mode"] = "explicit"
        observation = run([injected, tool_result(), terminal()])
        self.assertEqual(observation["delivery_mode"], "explicit")
        self.assertNotEqual(observation["coverage"], "complete")
        self.assertEqual(score_case({FLOW}, observation)["outcome"], "unobserved")


class ScoreCaseTests(unittest.TestCase):
    def test_exact_expected_set_passes_and_reports_empty_case_label(self):
        positive = score_case({FLOW}, complete_skill())
        negative = score_case(set(), run([terminal()]))
        self.assertEqual(positive["outcome"], "pass")
        self.assertFalse(positive["failure"])
        self.assertEqual(negative["expected_label"], "expect:none")
        self.assertEqual(negative["outcome"], "pass")

    def test_wrong_or_extra_selection_is_measured_failure(self):
        wrong = score_case({FLOW}, complete_skill(skill=OTHER))
        extra = score_case(set(), complete_skill(skill=FLOW))
        self.assertEqual(wrong["outcome"], "fail")
        self.assertTrue(wrong["failure"])
        self.assertEqual(wrong["missing"], [FLOW])
        self.assertEqual(wrong["extra"], [OTHER])
        self.assertEqual(extra["outcome"], "fail")
        self.assertEqual(extra["extra"], [FLOW])

    def test_incomplete_observation_is_unobserved_not_failure(self):
        result = score_case({FLOW}, run([skill_use(), terminal()]))
        self.assertEqual(result["outcome"], "unobserved")
        self.assertIsNone(result["failure"])


class SummariseCasesTests(unittest.TestCase):
    def test_aggregate_counts_unobserved_cases_and_excludes_them_from_metrics(self):
        cases = [
            score_case({FLOW}, complete_skill()),
            score_case(set(), run([terminal()])),
            score_case({OTHER}, run([skill_use(), terminal()])),
            score_case({FLOW}, complete_skill(skill=OTHER)),
        ]
        summary = summarise_cases(cases)
        self.assertEqual(summary["total_cases"], 4)
        self.assertEqual(summary["measured_cases"], 3)
        self.assertEqual(summary["pass_cases"], 2)
        self.assertEqual(summary["fail_cases"], 1)
        self.assertEqual(summary["unobserved_cases"], 1)
        self.assertEqual(summary["tp"], 1)
        self.assertEqual(summary["fp"], 1)
        self.assertEqual(summary["fn"], 1)
        self.assertEqual(summary["precision"], {"value": 0.5, "numerator": 1, "denominator": 2})
        self.assertEqual(summary["recall"], {"value": 0.5, "numerator": 1, "denominator": 2})
        self.assertEqual(summary["completed_negative_accuracy"]["value"], 1.0)
        self.assertEqual(summary["abstentions"], 1)
        self.assertEqual(summary["coverage"]["value"], 0.75)

    def test_zero_metric_denominators_are_null_and_rare_positive_is_counted(self):
        rare_positive = score_case({FLOW}, complete_skill())
        empty_negative = score_case(set(), run([terminal()]))
        summary = summarise_cases([rare_positive, empty_negative])
        self.assertEqual(summary["tp"], 1)
        self.assertEqual(summary["precision"]["value"], 1.0)
        self.assertEqual(summary["recall"]["value"], 1.0)
        self.assertIsNone(summarise_cases([])["precision"]["value"])
        self.assertIsNone(summarise_cases([])["recall"]["value"])
        self.assertIsNone(summarise_cases([rare_positive])["completed_negative_accuracy"]["value"])


if __name__ == "__main__":
    unittest.main()
