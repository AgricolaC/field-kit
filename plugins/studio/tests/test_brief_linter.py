"""Unit tests for the 43 Principles Art Direction Linter (ADR-0025)."""
import pytest
from pathlib import Path
import sys

# Add scripts/lib to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))

from contracts import ArtDirectionBrief
from brief_linter import (
    lint_brief,
    format_lint_report,
)


@pytest.fixture
def clean_brief():
    return ArtDirectionBrief(
        title="The Cartographer",
        subject="A 34-year-old cartographer with braided hair in an oiled canvas jacket",
        action="carefully unrolling a star chart across a solid oak desk",
        setting="inside a quiet stone observatory at dawn, vast unadorned walls with open window",
        lighting="soft 3200K morning daylight from the east casting long diffuse shadows with matte occlusion",
        composition="captured on an 85mm prime lens at f/2.0, single dominant focal point on the subject with ample negative space",
        medium="35mm Kodak Tri-X 400 black and white film with natural grain structure and soft tonal roll-off",
        aspect_ratio="16:9",
        version="7",
    )


def test_clean_brief_passes_lint(clean_brief):
    report = lint_brief(clean_brief)
    assert report.is_valid
    assert len(report.errors) == 0
    assert len(report.warnings) == 0
    assert "PASS" in format_lint_report(report)


def test_rim_light_cliche_rejected(clean_brief):
    clean_brief.lighting = "dramatic lighting with glowing rim lights outlining the subject and edge glow"
    report = lint_brief(clean_brief)
    assert not report.is_valid
    assert any("rim light" in err.matched_text.lower() for err in report.errors)
    assert any("glowing rim" in err.message.lower() for err in report.errors)


def test_particle_smog_rejected(clean_brief):
    clean_brief.setting = "inside an ancient hall with floating dust motes and glowing particles in volumetric god rays"
    report = lint_brief(clean_brief)
    assert not report.is_valid
    assert any("glowing particle" in err.matched_text.lower() for err in report.errors)


def test_medium_collision_rejected(clean_brief):
    clean_brief.medium = "35mm photograph blended with oil painting and octane render"
    report = lint_brief(clean_brief)
    assert not report.is_valid
    assert any("medium_collision" == err.rule_name for err in report.errors)


def test_content_list_and_qr_code_rejected(clean_brief):
    clean_brief.action = "holding a flyer featuring a bulleted list of attractions and a fake qr code"
    clean_brief.in_image_text = "FESTIVAL 2026 WITH LIST OF EVENTS"
    report = lint_brief(clean_brief)
    assert not report.is_valid
    assert any("Content Violation" in err.message for err in report.errors)


def test_negative_phrasing_warning(clean_brief):
    # Pure negative phrasing without triggering other error rules
    clean_brief.lighting = "soft daylight from window, avoid harsh glare and no dark shadows"
    # In non-strict mode, negative phrasing is a warning to alert about DiT attention leakage
    report = lint_brief(clean_brief, strict=False)
    assert report.is_valid  # Warnings don't invalidate non-strict mode
    assert len(report.warnings) > 0
    assert any("Negative Prompt Ban" in w.message for w in report.warnings)

    # In strict mode, warnings become errors
    report_strict = lint_brief(clean_brief, strict=True)
    assert not report_strict.is_valid
    assert len(report_strict.errors) > 0


def test_universal_grunge_distressing_rejected(clean_brief):
    clean_brief.medium = "heavily distressed texture with grunge overlay and scratches and dust"
    report = lint_brief(clean_brief)
    assert not report.is_valid
    assert any("Material Authenticity" in err.message for err in report.errors)
