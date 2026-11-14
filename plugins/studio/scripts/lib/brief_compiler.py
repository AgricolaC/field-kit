"""Brief compiler for field-kit studio.

Compiles 6-slot art direction briefs into Option A production decks (Midjourney,
Kling/Runway kinetic vectors, ElevenLabs/MMAudio Foley, and ambient scoring cues).
"""
import re
from pathlib import Path
from typing import Optional

from contracts import (
    AcousticFoleyCue,
    ArtDirectionBrief,
    KineticVideoDirective,
    ProductionDeck,
    StyleMatrix,
)

# Known legacy anti-patterns that degrade modern DiT cross-attention
ANTI_PATTERNS = [
    r"\bmasterpiece\b",
    r"\bbest quality\b",
    r"\b8k\b",
    r"\b4k\b",
    r"\bphotorealistic\b",
    r"\bhyperrealistic\b",
    r"\bultra-detailed\b",
    r"\bhighly detailed\b",
    r"\boctane render\b",
    r"\bunreal engine(?: 5)?\b",
    r"\btrending on artstation\b",
]

ANTI_PATTERN_REGEX = re.compile(
    "|".join(ANTI_PATTERNS), re.IGNORECASE
)


REQUIRED_SLOTS = ["subject", "setting", "lighting", "composition"]


def validate_brief(brief: ArtDirectionBrief) -> None:
    """Fail-closed validation: ensure essential 6-slot fields are present."""
    for slot in REQUIRED_SLOTS:
        val = getattr(brief, slot, "")
        if not val or not val.strip():
            raise ValueError(
                f"Invalid ArtDirectionBrief: missing required 6-slot field '{slot}'."
            )


def strip_anti_patterns(text: str) -> str:
    """Strip legacy token salad (8k, masterpiece) and clean punctuation."""
    cleaned = ANTI_PATTERN_REGEX.sub("", text)
    # Collapse multiple commas, spaces
    cleaned = re.sub(r",\s*,+", ",", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = re.sub(r"\s*,\s*", ", ", cleaned)
    return cleaned.strip(" ,.")


def compile_midjourney(brief: ArtDirectionBrief) -> str:
    """Compile an ArtDirectionBrief into a Midjourney /imagine command string."""
    validate_brief(brief)

    # Concatenate 6 slots into a natural-language brief
    slot_elements = [
        brief.subject.strip(),
        brief.action.strip(),
        brief.setting.strip(),
        brief.lighting.strip(),
        brief.composition.strip(),
        brief.medium.strip(),
    ]
    prompt_prose = " ".join(e for e in slot_elements if e)
    prompt_prose = strip_anti_patterns(prompt_prose)

    if brief.in_image_text:
        cleaned_text = brief.in_image_text.strip(" \"'")
        if cleaned_text and cleaned_text.lower() not in ("none", "nil", "n/a"):
            prompt_prose += f' featuring the words "{cleaned_text}"'

    params = []
    
    # Resolve character references (single or multiple)
    crefs = []
    if brief.character_ref and brief.character_ref.strip():
        crefs.append(brief.character_ref.strip())
    if hasattr(brief, "character_refs") and brief.character_refs:
        for cr in brief.character_refs:
            if cr.strip() and cr.strip() not in crefs:
                crefs.append(cr.strip())

    if crefs:
        cw = max(0, min(100, brief.character_weight))
        params.append(f"--cref {' '.join(crefs)}")
        params.append(f"--cw {cw}")

    if brief.style_ref and brief.style_ref.strip():
        sw = max(0, min(1000, brief.style_weight))
        params.append(f"--sref {brief.style_ref.strip()}")
        params.append(f"--sw {sw}")

    if brief.personalization_code:
        params.append(f"--p {brief.personalization_code.strip()}")
    if brief.aspect_ratio:
        params.append(f"--ar {brief.aspect_ratio.strip()}")
    if brief.version:
        params.append(f"--v {brief.version.strip()}")

    # Inject negative constraints via --no if style_matrix is provided
    if brief.style_matrix and brief.style_matrix.negative_constraints:
        neg_clean = [
            re.sub(r"^no\s+", "", c.strip(), flags=re.IGNORECASE)
            for c in brief.style_matrix.negative_constraints
            if c.strip()
        ]
        if neg_clean:
            params.append(f"--no {', '.join(neg_clean)}")

    param_str = " ".join(params)
    if param_str:
        return f"/imagine prompt: {prompt_prose} {param_str}"
    return f"/imagine prompt: {prompt_prose}"


def compile_video_directive(video: KineticVideoDirective) -> str:
    """Compile a KineticVideoDirective into camera motion instructions."""
    lines = [
        f"Camera trajectory: {video.camera_motion.strip()}",
        f"Subject movement: {video.subject_action.strip()}",
        f"Atmospheric motion: {video.environmental_motion.strip()}",
        f"Specifications: {video.duration_seconds}s at {video.fps}fps, cinematic temporal coherence.",
    ]
    return "\n".join(lines)


def compile_foley_card(foley: AcousticFoleyCue) -> str:
    """Compile an AcousticFoleyCue into a 5-part physical acoustic Foley recipe."""
    lines = [
        f"Object: {foley.object_name.strip()}",
        f"Material: {foley.material.strip()}",
        f"Action: {foley.action.strip()}",
        f"Environment: {foley.acoustic_environment.strip()}",
        f"Duration: {foley.duration_seconds}s",
    ]
    return "\n".join(lines)


def compile_production_deck(
    brief: ArtDirectionBrief,
    video: Optional[KineticVideoDirective] = None,
    foley: Optional[AcousticFoleyCue] = None,
    ambient_score: Optional[str] = None,
) -> ProductionDeck:
    """Compile a full Option A Production Deck with Markdown formatting."""
    mj_command = compile_midjourney(brief)
    
    if video:
        video_prompt = compile_video_directive(video)
    else:
        video_prompt = f"Camera trajectory: Static tripod shot with subtle natural breathing.\nSubject movement: {brief.action}\nAtmospheric motion: Ambient particle drift."

    if foley:
        foley_card = compile_foley_card(foley)
    else:
        foley_card = f"Object: Scene elements\nMaterial: Natural environment\nAction: Ambient presence\nEnvironment: {brief.setting}\nDuration: 3.5s"

    score_prompt = ambient_score or "Textured cinematic drone bed, subtle sub-bass pulse, organic room tone, brooding."

    md_deck = f"""# Production Deck: {brief.title}

### 1. Midjourney Keyframe (Image)
```text
{mj_command}
```

### 2. Kling / Runway Gen-4 (Kinetic Video Motion)
```text
{video_prompt}
```

### 3. ElevenLabs / MMAudio (Acoustic Foley)
```text
{foley_card}
```

### 4. Udio / Suno (Ambient Scoring Bed)
```text
{score_prompt}
```
"""
    return ProductionDeck(
        title=brief.title,
        midjourney_command=mj_command,
        kinetic_video_prompt=video_prompt,
        acoustic_foley_card=foley_card,
        ambient_scoring_prompt=score_prompt,
        markdown_deck=md_deck,
    )


def parse_brief_markdown(file_path: str) -> ArtDirectionBrief:
    """Parse a Markdown brief into an ArtDirectionBrief dataclass."""
    text = Path(file_path).read_text(encoding="utf-8")
    
    # Extract title from H1 or first header
    title_match = re.search(r"^#\s+(?:Art Direction Brief:\s*)?(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else Path(file_path).stem

    def extract_field(name: str, default: str = "") -> str:
        # Match lines like "- Subject: ...", "* Subject: ...", or "Subject: ..."
        pattern = rf"(?:^|\n)[-\s*]*{re.escape(name)}:\s*(.+)"
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else default

    subject = extract_field("Subject")
    action = extract_field("Action")
    setting = extract_field("Setting")
    lighting = extract_field("Lighting")
    composition = extract_field("Composition")
    medium = extract_field("Medium")
    
    raw_in_image = extract_field("In-Image Text")
    if raw_in_image and raw_in_image.lower() not in ("none", "nil", "n/a"):
        in_image_text = raw_in_image
    else:
        in_image_text = None

    character_ref = extract_field("Character Ref") or None
    
    raw_cw = extract_field("Character Weight", "0")
    try:
        character_weight = int(raw_cw)
    except ValueError:
        character_weight = 0

    style_ref = extract_field("Style Ref") or None
    raw_sw = extract_field("Style Weight", "100")
    try:
        style_weight = int(raw_sw)
    except ValueError:
        style_weight = 100

    personalization_code = extract_field("Personalization Code") or extract_field("Personalization") or None
    aspect_ratio = extract_field("Aspect Ratio", "16:9")
    version = extract_field("Version", "7")

    return ArtDirectionBrief(
        title=title,
        subject=subject,
        action=action,
        setting=setting,
        lighting=lighting,
        composition=composition,
        medium=medium,
        in_image_text=in_image_text,
        character_ref=character_ref,
        character_weight=character_weight,
        style_ref=style_ref,
        style_weight=style_weight,
        personalization_code=personalization_code,
        aspect_ratio=aspect_ratio,
        version=version,
    )
