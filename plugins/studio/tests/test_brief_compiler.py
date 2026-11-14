"""Unit tests for studio brief compiler and domain contracts."""
import pytest
from pathlib import Path
import sys

# Add scripts/lib to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lib"))

from contracts import (
    ArtDirectionBrief,
    KineticVideoDirective,
    AcousticFoleyCue,
    StyleMatrix,
    ProductionDeck,
)
from brief_compiler import (
    strip_anti_patterns,
    compile_midjourney,
    compile_video_directive,
    compile_foley_card,
    compile_production_deck,
    parse_brief_markdown,
)


def test_strip_anti_patterns():
    raw = "A knight in tarnished armor, masterpiece, 8k, photorealistic, ultra-detailed, sitting by a campfire"
    cleaned = strip_anti_patterns(raw)
    assert "masterpiece" not in cleaned.lower()
    assert "8k" not in cleaned.lower()
    assert "photorealistic" not in cleaned.lower()
    assert "ultra-detailed" not in cleaned.lower()
    assert "knight in tarnished armor" in cleaned
    assert "sitting by a campfire" in cleaned


def test_compile_midjourney_with_references():
    brief = ArtDirectionBrief(
        title="Shot 01",
        subject="A lone wanderer in a saffron hooded cloak",
        action="standing motionless at the ridge",
        setting="windswept turquoise sand dunes under a lavender sky",
        lighting="soft diffused dawn sunlight with long faint shadows",
        composition="wide establishing shot, low-angle perspective, deep focus",
        medium="1970s graphic novel illustration, ligne claire, matte gouache",
        character_ref="https://example.com/portrait.png",
        character_weight=0,
        style_ref="https://example.com/moebius_palette.png",
        style_weight=250,
        personalization_code="p1234",
        aspect_ratio="16:9",
        version="7",
    )
    cmd = compile_midjourney(brief)
    assert cmd.startswith("/imagine prompt:")
    assert "A lone wanderer in a saffron hooded cloak standing motionless at the ridge" in cmd
    assert "--cref https://example.com/portrait.png" in cmd
    assert "--cw 0" in cmd
    assert "--sref https://example.com/moebius_palette.png" in cmd
    assert "--sw 250" in cmd
    assert "--p p1234" in cmd
    assert "--ar 16:9" in cmd
    assert "--v 7" in cmd


def test_compile_midjourney_with_quoted_text():
    brief = ArtDirectionBrief(
        title="Shot 02",
        subject="An antique wooden storefront sign",
        action="hanging from iron chains",
        setting="foggy cobblestone alley",
        lighting="warm tungsten lantern light",
        composition="medium close-up",
        medium="35mm film photograph",
        in_image_text="THE ODYSSEY",
    )
    cmd = compile_midjourney(brief)
    assert '"THE ODYSSEY"' in cmd
    # Should not include references if None
    assert "--cref" not in cmd
    assert "--sref" not in cmd


def test_compile_video_directive():
    video = KineticVideoDirective(
        camera_motion="Slow forward pedestal tracking shot rising 1 meter",
        subject_action="Wind ripples the cloak fabric gently",
        environmental_motion="Fine sand granules drift across the dune crest",
        duration_seconds=3.5,
        fps=24,
    )
    res = compile_video_directive(video)
    assert "Camera trajectory: Slow forward pedestal tracking shot rising 1 meter" in res
    assert "Subject movement: Wind ripples the cloak fabric gently" in res
    assert "Atmospheric motion: Fine sand granules drift across the dune crest" in res
    assert "3.5s at 24fps" in res


def test_compile_foley_card():
    foley = AcousticFoleyCue(
        object_name="Heavy oak cathedral door",
        material="Dense weathered timber and rusted iron hinges",
        action="Creaking open slowly with high-pitched metal screech",
        acoustic_environment="Cavernous stone crypt with 3.0s natural reverb decay",
        duration_seconds=4.0,
    )
    card = compile_foley_card(foley)
    assert "Object: Heavy oak cathedral door" in card
    assert "Material: Dense weathered timber and rusted iron hinges" in card
    assert "Action: Creaking open slowly with high-pitched metal screech" in card
    assert "Environment: Cavernous stone crypt with 3.0s natural reverb decay" in card
    assert "Duration: 4.0s" in card


def test_compile_production_deck():
    brief = ArtDirectionBrief(
        title="Scene 01 Shot 01",
        subject="A cyborg ronin",
        action="sheathing an obsidian katana",
        setting="neon-drenched rainy alley in Neo-Kyoto",
        lighting="cyan and magenta rim lights, wet pavement reflections",
        composition="medium close-up, Dutch angle",
        medium="anamorphic 35mm cinematic still",
    )
    video = KineticVideoDirective(
        camera_motion="Slow pan right",
        subject_action="Katana clicks into scabbard",
        environmental_motion="Heavy rain cascading off roof tiles",
        duration_seconds=3.0,
    )
    foley = AcousticFoleyCue(
        object_name="Obsidian katana and scabbard",
        material="Metallic composite and carbon fiber",
        action="Sharp blade slide ending in crisp mechanical latch",
        acoustic_environment="Narrow wet brick alleyway",
        duration_seconds=3.0,
    )
    deck = compile_production_deck(brief, video, foley, ambient_score="Cyberpunk dark synth drone")
    assert isinstance(deck, ProductionDeck)
    assert "### 1. Midjourney Keyframe (Image)" in deck.markdown_deck
    assert "### 2. Kling / Runway Gen-4 (Kinetic Video Motion)" in deck.markdown_deck
    assert "### 3. ElevenLabs / MMAudio (Acoustic Foley)" in deck.markdown_deck
    assert "### 4. Udio / Suno (Ambient Scoring Bed)" in deck.markdown_deck


def test_parse_brief_markdown(tmp_path):
    md_content = """# Art Direction Brief: The Crypt Knight

- Subject: A weary knight in tarnished steel armor
- Action: resting hands on the pommel of a notched greatsword
- Setting: flooded gothic crypt with black standing water
- Lighting: single overhead candle chandelier, deep chiaroscuro
- Composition: low-angle medium shot, 50mm lens
- Medium: 35mm black and white Eastman double-X film
- In-Image Text: SOLITUDE
- Character Ref: https://example.com/knight.png
- Character Weight: 0
- Style Ref: https://example.com/dark_fantasy.png
- Style Weight: 300
- Aspect Ratio: 2.39:1
- Version: 7
"""
    file_path = tmp_path / "brief.md"
    file_path.write_text(md_content)

    brief = parse_brief_markdown(str(file_path))
    assert brief.title == "The Crypt Knight"
    assert brief.subject == "A weary knight in tarnished steel armor"
    assert brief.action == "resting hands on the pommel of a notched greatsword"
    assert brief.setting == "flooded gothic crypt with black standing water"
    assert brief.lighting == "single overhead candle chandelier, deep chiaroscuro"
    assert brief.in_image_text == "SOLITUDE"
    assert brief.character_ref == "https://example.com/knight.png"
    assert brief.character_weight == 0
    assert brief.style_weight == 300
    assert brief.aspect_ratio == "2.39:1"


def test_cli_execution(tmp_path):
    import subprocess
    md_content = """# Brief: CLI Test
- Subject: An astronaut
- Action: floating
- Setting: orbit
- Lighting: solar backlight
- Composition: wide
- Medium: 70mm
"""
    brief_file = tmp_path / "cli_brief.md"
    brief_file.write_text(md_content)
    output_file = tmp_path / "cli_deck.md"
    
    cli_path = Path(__file__).resolve().parents[1] / "scripts" / "compile-brief"
    result = subprocess.run(
        [sys.executable, str(cli_path), str(brief_file), "--output", str(output_file)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert output_file.is_file()
    content = output_file.read_text()
    assert "/imagine prompt:" in content
    assert "astronaut" in content


def test_validate_brief_missing_slot():
    invalid_brief = ArtDirectionBrief(
        title="Invalid",
        subject="",  # Missing required subject
        action="sitting",
        setting="room",
        lighting="lamp",
        composition="close up",
        medium="oil painting",
    )
    with pytest.raises(ValueError, match="missing required 6-slot field 'subject'"):
        compile_midjourney(invalid_brief)


def test_compile_midjourney_with_style_matrix_negative_constraints():
    matrix = StyleMatrix(
        movement="Ligne Claire",
        negative_constraints=["no plastic 3D gloss", "no airbrush"],
    )
    brief = ArtDirectionBrief(
        title="Valid with Matrix",
        subject="A desert wanderer",
        action="walking",
        setting="sand dunes",
        lighting="morning light",
        composition="wide panoramic",
        medium="gouache illustration",
        style_matrix=matrix,
    )
    cmd = compile_midjourney(brief)
    assert "--no plastic 3D gloss, airbrush" in cmd


def test_quote_sanitization():
    brief = ArtDirectionBrief(
        title="Sanitize Quotes",
        subject="A cyberpunk storefront",
        action="glowing in the rain",
        setting="alley",
        lighting="neon",
        composition="medium",
        medium="digital painting",
        in_image_text='"HYPERDRIVE"',  # Raw input already has quotes
    )
    cmd = compile_midjourney(brief)
    assert 'featuring the words "HYPERDRIVE"' in cmd
    assert '""HYPERDRIVE""' not in cmd


def test_parameter_bounds_clamping():
    brief = ArtDirectionBrief(
        title="Clamping Test",
        subject="A warrior",
        action="standing",
        setting="field",
        lighting="sun",
        composition="portrait",
        medium="photo",
        character_ref="https://example.com/face.png",
        character_weight=150,  # Over max 100
        style_ref="https://example.com/style.png",
        style_weight=2500,     # Over max 1000
    )
    cmd = compile_midjourney(brief)
    assert "--cw 100" in cmd
    assert "--sw 1000" in cmd


def test_multi_character_references():
    brief = ArtDirectionBrief(
        title="Two Characters",
        subject="Two wizards dueling",
        action="casting spells",
        setting="ruins",
        lighting="magical sparks",
        composition="wide two-shot",
        medium="oil painting",
        character_refs=["https://example.com/wizard1.png", "https://example.com/wizard2.png"],
        character_weight=0,
    )
    cmd = compile_midjourney(brief)
    assert "--cref https://example.com/wizard1.png https://example.com/wizard2.png" in cmd
    assert "--cw 0" in cmd



