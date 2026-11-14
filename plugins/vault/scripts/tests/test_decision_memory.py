"""Tests for decision_memory.py.

Verifies read-only explicit decision document projection per ADR-0035:
- Exact line spans, source path, content hashes.
- Authored status (proposed, accepted, superseded, unresolved).
- Malformed/unknown status handling.
- Scope only if stated.
- Rationale extraction where present.
- Explicit supersession references, missing targets, ambiguous stems, cycles.
- Changed-source invalidation.
- Path confinement.
- No-answer / unsupported outcomes with no invented dates or confidence.
"""
import hashlib
import tempfile
from pathlib import Path
import pytest

from decision_memory import (
    DecisionDocument,
    DecisionMemory,
    DecisionStatus,
    PathConfinementError,
    SourceValidationResult,
    parse_decision_document,
)


def test_exact_path_does_not_fall_back_to_another_directory(tmp_path):
    for folder in ('first', 'second'):
        directory = tmp_path / folder
        directory.mkdir()
        (directory / '0001-choice.md').write_text('Status: Accepted\n## Decision\nKeep it.\n')
    memory = DecisionMemory.from_vault(tmp_path, list(tmp_path.glob('*/*.md')))
    assert memory.get_decision('first/0001-choice.md').doc_path == 'first/0001-choice.md'
    assert memory.get_decision('missing/0001-choice.md') is None


def test_missing_decision_cannot_be_accepted(tmp_path):
    source = tmp_path / '0001-empty.md'
    source.write_text('Status: Accepted\n## Context\nNo actual decision.\n')
    assert parse_decision_document(source, tmp_path).status == DecisionStatus.UNRESOLVED


def test_code_examples_do_not_authorize_status(tmp_path):
    source = tmp_path / '0001-example.md'
    source.write_text('```markdown\nStatus: Accepted\n```\n## Decision\nKeep it.\n')
    assert parse_decision_document(source, tmp_path).status == DecisionStatus.UNRESOLVED


def test_changed_projection_not_returned_as_current(tmp_path):
    source = tmp_path / '0001-choice.md'
    source.write_text('Status: Accepted\n## Decision\nKeep it.\n')
    memory = DecisionMemory.from_vault(tmp_path, [source])
    source.write_text('Status: Proposed\n## Decision\nReplace it.\n')
    assert memory.get_decision('0001-choice') is None
    assert memory.find_decisions() == []


def test_decision_subsections_and_code_keep_exact_source(tmp_path):
    source = tmp_path / '0001-code.md'
    source.write_text('Status: Accepted\n## Decision\nKeep this.\n### Detail\n```\nStatus: Proposed\n```\n## Scope\nLocal.\n')
    document = parse_decision_document(source, tmp_path)
    assert document.decision_text == 'Keep this.\n### Detail\n```\nStatus: Proposed\n```'
    assert document.decision_span == (2, 7)
    assert document.status == DecisionStatus.ACCEPTED


def test_supersession_chain_is_independent_of_input_order(tmp_path):
    sources = []
    for number in range(1, 4):
        source = tmp_path / f'{number:04d}-choice.md'
        relation = f'Supersedes: {number - 1:04d}\n' if number > 1 else ''
        source.write_text(f'Status: Accepted\n{relation}## Decision\nChoice {number}.\n')
        sources.append(source)
    memory = DecisionMemory.from_vault(tmp_path, list(reversed(sources)))
    assert memory.get_decision('0001').status == DecisionStatus.SUPERSEDED
    assert memory.get_decision('0002').status == DecisionStatus.SUPERSEDED
    assert memory.get_decision('0003').status == DecisionStatus.ACCEPTED


def test_drivers_are_not_the_decision_and_broken_refs_are_preserved(tmp_path):
    source = tmp_path / '0001-choice.md'
    source.write_text('Status: Accepted\nSupersedes: missing\n## Decision Drivers\nReduce cost.\n## Decision\nKeep local state.\n')
    memory = DecisionMemory.from_vault(tmp_path, [source])
    document = memory.get_decision('0001')
    assert document.decision_text == 'Keep local state.'
    assert document.supersedes == ['missing']


def test_unknown_status_prefix_and_conflicting_status_are_unresolved(tmp_path):
    for authored_status in ('Status: Acceptedly', 'Status: Accepted\nStatus: Proposed'):
        source = tmp_path / '0001-choice.md'
        source.write_text(authored_status + '\n## Decision\nKeep it.\n')
        assert parse_decision_document(source, tmp_path).status == DecisionStatus.UNRESOLVED


@pytest.fixture
def temp_vault(tmp_path: Path) -> Path:
    """Creates a temporary synthetic vault structure."""
    adr_dir = tmp_path / "docs" / "adr"
    adr_dir.mkdir(parents=True, exist_ok=True)
    return tmp_path


def test_parse_explicit_adr_markdown(temp_vault: Path):
    """Parses a well-formed ADR Markdown document with decision, context, scope, and status."""
    adr_file = temp_vault / "docs" / "adr" / "0001-test-framework.md"
    content = (
        "# 0001 — Test Framework Architecture\n\n"
        "**Status:** Accepted\n\n"
        "## Context\n"
        "Legacy tests were slow and lacked isolation.\n\n"
        "## Decision\n"
        "Adopt pytest with synthetic temporary directory fixtures.\n\n"
        "## Scope\n"
        "Vault plugin test suites only.\n\n"
        "## Consequences\n"
        "Tests execute rapidly and cleanly without shared state.\n"
    )
    adr_file.write_text(content, encoding="utf-8")

    doc = parse_decision_document(adr_file, temp_vault)

    assert doc.doc_path == "docs/adr/0001-test-framework.md"
    assert doc.decision_id == "0001-test-framework"
    assert doc.title == "0001 — Test Framework Architecture"
    assert doc.status == DecisionStatus.ACCEPTED
    assert doc.raw_status == "Accepted"
    assert "Adopt pytest with synthetic temporary directory fixtures." in doc.decision_text
    assert doc.decision_span == (8, 9)
    assert doc.scope == "Vault plugin test suites only."
    assert "Legacy tests were slow and lacked isolation." in doc.rationale
    assert doc.rationale_span == (5, 6)
    expected_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    assert doc.content_hash == expected_hash
    assert doc.unresolved_reasons == []


def test_status_proposed_vs_accepted(temp_vault: Path):
    """Distinguishes proposed from accepted status."""
    proposed_file = temp_vault / "docs" / "adr" / "0002-proposed-migration.md"
    content_prop = (
        "# 0002 — Proposed Migration\n\n"
        "Status: Proposed\n\n"
        "## Decision\n"
        "Migrate to asynchronous queue.\n"
    )
    proposed_file.write_text(content_prop, encoding="utf-8")

    doc = parse_decision_document(proposed_file, temp_vault)
    assert doc.status == DecisionStatus.PROPOSED
    assert doc.raw_status == "Proposed"


def test_malformed_and_unknown_status(temp_vault: Path):
    """Malformed or unknown status resolves to UNRESOLVED with clear reason."""
    bad_file = temp_vault / "docs" / "adr" / "0003-ambiguous-status.md"
    content = (
        "# 0003 — Ambiguous Status Decision\n\n"
        "Status: Work-In-Progress-Maybe\n\n"
        "## Decision\n"
        "Some tentative decision.\n"
    )
    bad_file.write_text(content, encoding="utf-8")

    doc = parse_decision_document(bad_file, temp_vault)
    assert doc.status == DecisionStatus.UNRESOLVED
    assert doc.raw_status == "Work-In-Progress-Maybe"
    assert any("Unknown or malformed status" in r for r in doc.unresolved_reasons)

    # Missing status line completely
    no_status_file = temp_vault / "docs" / "adr" / "0004-no-status.md"
    no_status_file.write_text("# 0004 — No Status\n\n## Decision\nAction.\n", encoding="utf-8")
    doc_no_status = parse_decision_document(no_status_file, temp_vault)
    assert doc_no_status.status == DecisionStatus.UNRESOLVED
    assert doc_no_status.raw_status is None
    assert any("Missing explicit authored status" in r for r in doc_no_status.unresolved_reasons)


def test_scope_only_if_stated(temp_vault: Path):
    """Scope is strictly None when not authored; never hallucinated."""
    file_path = temp_vault / "docs" / "adr" / "0005-no-scope.md"
    content = (
        "# 0005 — No Scope Explicit\n\n"
        "Status: Accepted\n\n"
        "## Decision\n"
        "Execute without explicit scope section.\n"
    )
    file_path.write_text(content, encoding="utf-8")

    doc = parse_decision_document(file_path, temp_vault)
    assert doc.scope is None


def test_rationale_absent_returns_none(temp_vault: Path):
    """Rationale is None when no Context/Rationale/Decision Drivers section is present."""
    file_path = temp_vault / "docs" / "adr" / "0006-no-context.md"
    content = (
        "# 0006 — No Context\n\n"
        "Status: Accepted\n\n"
        "## Decision\n"
        "A bare decision without context or drivers.\n"
    )
    file_path.write_text(content, encoding="utf-8")

    doc = parse_decision_document(file_path, temp_vault)
    assert doc.rationale is None
    assert doc.rationale_span is None


def test_valid_supersession(temp_vault: Path):
    """Projecting decisions correctly updates predecessor to SUPERSEDED."""
    old_file = temp_vault / "docs" / "adr" / "0007-old-method.md"
    old_file.write_text(
        "# 0007 — Old Method\n\n"
        "Status: Accepted\n\n"
        "## Decision\n"
        "Use manual method.\n",
        encoding="utf-8",
    )

    new_file = temp_vault / "docs" / "adr" / "0008-new-method.md"
    new_file.write_text(
        "# 0008 — New Method\n\n"
        "Status: Accepted\n"
        "Supersedes: 0007-old-method\n\n"
        "## Decision\n"
        "Use automated method.\n",
        encoding="utf-8",
    )

    memory = DecisionMemory.from_vault(temp_vault)
    old_doc = memory.get_decision("0007-old-method")
    new_doc = memory.get_decision("0008-new-method")

    assert old_doc is not None
    assert new_doc is not None
    assert old_doc.status == DecisionStatus.SUPERSEDED
    assert "0008-new-method" in old_doc.superseded_by
    assert new_doc.status == DecisionStatus.ACCEPTED
    assert "0007-old-method" in new_doc.supersedes


def test_missing_supersession_target_unresolved(temp_vault: Path):
    """Broken supersession reference to non-existent document makes status UNRESOLVED."""
    file_path = temp_vault / "docs" / "adr" / "0009-broken-ref.md"
    file_path.write_text(
        "# 0009 — Broken Reference\n\n"
        "Status: Accepted\n"
        "Supersedes: 9999-does-not-exist\n\n"
        "## Decision\n"
        "Attempt to supersede phantom target.\n",
        encoding="utf-8",
    )

    memory = DecisionMemory.from_vault(temp_vault)
    doc = memory.get_decision("0009-broken-ref")

    assert doc is not None
    assert doc.status == DecisionStatus.UNRESOLVED
    assert any("Missing supersession target" in r for r in doc.unresolved_reasons)


def test_ambiguous_supersession_target_duplicate_stems_unresolved(temp_vault: Path):
    """Duplicate stems must never silently select a document; mark UNRESOLVED."""
    # Create two documents with identical stems in different subfolders
    dir1 = temp_vault / "docs" / "adr"
    dir2 = temp_vault / "archive" / "adr"
    dir2.mkdir(parents=True, exist_ok=True)

    (dir1 / "0010-target.md").write_text("# 0010 — Target One\nStatus: Accepted\n## Decision\nTarget 1\n", encoding="utf-8")
    (dir2 / "0010-target.md").write_text("# 0010 — Target Two\nStatus: Accepted\n## Decision\nTarget 2\n", encoding="utf-8")

    # Document attempting to reference the ambiguous stem
    ref_file = dir1 / "0011-ref.md"
    ref_file.write_text(
        "# 0011 — Referencing Ambiguous Target\n\n"
        "Status: Accepted\n"
        "Supersedes: 0010-target\n\n"
        "## Decision\n"
        "Supersede target.\n",
        encoding="utf-8",
    )

    memory = DecisionMemory.from_vault(temp_vault)
    doc = memory.get_decision("0011-ref")

    assert doc is not None
    assert doc.status == DecisionStatus.UNRESOLVED
    assert any("Ambiguous supersession target '0010-target'" in r for r in doc.unresolved_reasons)


def test_supersession_cycle_detection_unresolved(temp_vault: Path):
    """Cyclic supersession (A supersedes B and B supersedes A) is flagged UNRESOLVED."""
    file_a = temp_vault / "docs" / "adr" / "0012-cycle-a.md"
    file_b = temp_vault / "docs" / "adr" / "0013-cycle-b.md"

    file_a.write_text(
        "# 0012 — Cycle A\nStatus: Accepted\nSupersedes: 0013-cycle-b\n## Decision\nA\n",
        encoding="utf-8",
    )
    file_b.write_text(
        "# 0013 — Cycle B\nStatus: Accepted\nSupersedes: 0012-cycle-a\n## Decision\nB\n",
        encoding="utf-8",
    )

    memory = DecisionMemory.from_vault(temp_vault)
    doc_a = memory.get_decision("0012-cycle-a")
    doc_b = memory.get_decision("0013-cycle-b")

    assert doc_a.status == DecisionStatus.UNRESOLVED
    assert doc_b.status == DecisionStatus.UNRESOLVED
    assert any("Supersession cycle" in r for r in doc_a.unresolved_reasons)
    assert any("Supersession cycle" in r for r in doc_b.unresolved_reasons)


def test_proposed_cannot_supersede_accepted(temp_vault: Path):
    """A proposed document cannot supersede an accepted decision."""
    file_acc = temp_vault / "docs" / "adr" / "0014-accepted.md"
    file_acc.write_text("# 0014 — Accepted Baseline\nStatus: Accepted\n## Decision\nBaseline\n", encoding="utf-8")

    file_prop = temp_vault / "docs" / "adr" / "0015-proposed-superseder.md"
    file_prop.write_text(
        "# 0015 — Proposed Superseder\nStatus: Proposed\nSupersedes: 0014-accepted\n## Decision\nProposed\n",
        encoding="utf-8",
    )

    memory = DecisionMemory.from_vault(temp_vault)
    doc_acc = memory.get_decision("0014-accepted")
    doc_prop = memory.get_decision("0015-proposed-superseder")

    # Accepted document remains ACCEPTED (not superseded by a proposal)
    assert doc_acc.status == DecisionStatus.ACCEPTED
    assert doc_prop.status == DecisionStatus.PROPOSED


def test_changed_source_invalidation(temp_vault: Path):
    """Detects when underlying file has changed since decision was projected."""
    file_path = temp_vault / "docs" / "adr" / "0016-changing.md"
    file_path.write_text("# 0016 — Changing\nStatus: Accepted\n## Decision\nInitial\n", encoding="utf-8")

    doc = parse_decision_document(file_path, temp_vault)
    res = doc.validate_source(temp_vault)
    assert res.is_valid is True

    # Mutate the file
    file_path.write_text("# 0016 — Changing\nStatus: Accepted\n## Decision\nModified Content\n", encoding="utf-8")

    res_modified = doc.validate_source(temp_vault)
    assert res_modified.is_valid is False
    assert "Content hash mismatch" in res_modified.reason


def test_path_confinement(temp_vault: Path):
    """Rejects traversal attempts outside vault root."""
    with tempfile.TemporaryDirectory() as external_dir:
        outside_file = Path(external_dir) / "secret.md"
        outside_file.write_text("# Secret\nStatus: Accepted\n## Decision\nSecret\n", encoding="utf-8")

        with pytest.raises(PathConfinementError):
            parse_decision_document(outside_file, temp_vault)


def test_no_answer_on_missing_or_unsupported_query(temp_vault: Path):
    """Querying non-existent decisions returns explicit None / no-answer."""
    memory = DecisionMemory.from_vault(temp_vault)
    result = memory.get_decision("non-existent-adr")
    assert result is None

    query_res = memory.find_decisions(query="quantum teleportation")
    assert query_res == []


def test_no_invented_dates_or_confidence(temp_vault: Path):
    """No invented confidence or dates appear on decision document."""
    file_path = temp_vault / "docs" / "adr" / "0017-plain.md"
    file_path.write_text("# 0017 — Plain\nStatus: Accepted\n## Decision\nPlain\n", encoding="utf-8")

    doc = parse_decision_document(file_path, temp_vault)
    # Ensure attributes like confidence, expiry_date, validity_date do not exist
    assert not hasattr(doc, "confidence")
    assert not hasattr(doc, "expiry_date")
    assert not hasattr(doc, "validity_date")


def test_conflicting_supersession_two_claimants(temp_vault: Path):
    """Multiple accepted documents claiming to supersede the same document are UNRESOLVED."""
    dir_adr = temp_vault / "docs" / "adr"
    (dir_adr / "0020-base.md").write_text("# 0020 — Base\nStatus: Accepted\n## Decision\nBase\n", encoding="utf-8")
    (dir_adr / "0021-branch-a.md").write_text("# 0021 — Branch A\nStatus: Accepted\nSupersedes: 0020-base\n## Decision\nA\n", encoding="utf-8")
    (dir_adr / "0022-branch-b.md").write_text("# 0022 — Branch B\nStatus: Accepted\nSupersedes: 0020-base\n## Decision\nB\n", encoding="utf-8")

    memory = DecisionMemory.from_vault(temp_vault)
    doc_base = memory.get_decision("0020-base")
    doc_a = memory.get_decision("0021-branch-a")
    doc_b = memory.get_decision("0022-branch-b")

    assert doc_base.status == DecisionStatus.UNRESOLVED
    assert doc_a.status == DecisionStatus.UNRESOLVED
    assert doc_b.status == DecisionStatus.UNRESOLVED
    assert any("Conflicting supersession" in r for r in doc_base.unresolved_reasons)
    assert any("Conflicting supersession" in r for r in doc_a.unresolved_reasons)
    assert any("Conflicting supersession" in r for r in doc_b.unresolved_reasons)


def test_indirect_supersession_cycle(temp_vault: Path):
    """Indirect supersession cycle A -> B -> C -> A is marked UNRESOLVED."""
    dir_adr = temp_vault / "docs" / "adr"
    (dir_adr / "0023-cycle-1.md").write_text("# 0023 — C1\nStatus: Accepted\nSupersedes: 0024-cycle-2\n## Decision\n1\n", encoding="utf-8")
    (dir_adr / "0024-cycle-2.md").write_text("# 0024 — C2\nStatus: Accepted\nSupersedes: 0025-cycle-3\n## Decision\n2\n", encoding="utf-8")
    (dir_adr / "0025-cycle-3.md").write_text("# 0025 — C3\nStatus: Accepted\nSupersedes: 0023-cycle-1\n## Decision\n3\n", encoding="utf-8")

    memory = DecisionMemory.from_vault(temp_vault)
    for cid in ["0023-cycle-1", "0024-cycle-2", "0025-cycle-3"]:
        doc = memory.get_decision(cid)
        assert doc.status == DecisionStatus.UNRESOLVED
        assert any("Supersession cycle" in r for r in doc.unresolved_reasons)


def test_self_supersession_cycle(temp_vault: Path):
    """Self-supersession cycle (A supersedes A) is marked UNRESOLVED."""
    dir_adr = temp_vault / "docs" / "adr"
    (dir_adr / "0026-self.md").write_text("# 0026 — Self\nStatus: Accepted\nSupersedes: 0026-self\n## Decision\nSelf\n", encoding="utf-8")

    memory = DecisionMemory.from_vault(temp_vault)
    doc = memory.get_decision("0026-self")
    assert doc.status == DecisionStatus.UNRESOLVED
    assert any("Supersession cycle" in r for r in doc.unresolved_reasons)


def test_path_confinement_symlink_escape(temp_vault: Path):
    """Symlink escaping outside the vault root is rejected."""
    with tempfile.TemporaryDirectory() as external_dir:
        outside_file = Path(external_dir) / "external_adr.md"
        outside_file.write_text("# External\nStatus: Accepted\n## Decision\nEscape\n", encoding="utf-8")

        symlink_path = temp_vault / "docs" / "adr" / "0027-symlink.md"
        symlink_path.symlink_to(outside_file)

        with pytest.raises(PathConfinementError):
            parse_decision_document(symlink_path, temp_vault)


def test_frontmatter_and_link_syntax_parsing(temp_vault: Path):
    """Parses frontmatter fields and complex wiki/markdown links."""
    dir_adr = temp_vault / "docs" / "adr"
    (dir_adr / "0028-prior.md").write_text("# 0028 — Prior\nStatus: Accepted\n## Decision\nPrior\n", encoding="utf-8")

    fm_file = dir_adr / "0029-fm-test.md"
    content = (
        "---\n"
        "status: accepted\n"
        "scope: global-systems\n"
        "supersedes:\n"
        "  - \"[[0028-prior|ADR-0028 Prior]]\"\n"
        "---\n"
        "# 0029 — FM Test\n\n"
        "## Context\n"
        "Context line.\n\n"
        "## Decision\n"
        "Decision from frontmatter file.\n"
    )
    fm_file.write_text(content, encoding="utf-8")

    memory = DecisionMemory.from_vault(temp_vault)
    doc_prior = memory.get_decision("0028-prior")
    doc_fm = memory.get_decision("0029-fm-test")

    assert doc_fm is not None
    assert doc_fm.status == DecisionStatus.ACCEPTED
    assert doc_fm.scope == "global-systems"
    assert doc_prior.status == DecisionStatus.SUPERSEDED
    assert "0029-fm-test" in doc_prior.superseded_by
