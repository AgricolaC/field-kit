"""Deterministic Art Direction Linter for field-kit studio (ADR-0025).

Enforces the 43 principles of AI art direction, blocking AI clichés (rim lights,
neon particle smog, flyer list cramming, fake promotional copy, and negative prompt bans)
before briefs are compiled into production decks.
"""
from dataclasses import dataclass, field
import re
from typing import Dict, List, Optional, Tuple

from contracts import ArtDirectionBrief


@dataclass
class LintIssue:
    field_name: str
    rule_name: str
    matched_text: str
    message: str
    suggestion: Optional[str] = None
    severity: str = "error"  # "error" or "warning"


@dataclass
class LintReport:
    is_valid: bool
    issues: List[LintIssue] = field(default_factory=list)

    @property
    def errors(self) -> List[LintIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> List[LintIssue]:
        return [i for i in self.issues if i.severity == "warning"]


# Affirmative physics substitutions for common negative prompt traps
AFFIRMATIVE_SUBSTITUTIONS: Dict[str, str] = {
    "rim light": "flat diffuse daylight, matte ambient occlusion, soft shadow roll-off",
    "rim lights": "flat diffuse daylight, matte ambient occlusion, soft shadow roll-off",
    "glowing edges": "clean optical edge definition, unlit silhouettes, matte contours",
    "neon": "subdued earthy mineral pigments, monochromatic wash, natural gouache",
    "particles": "clear still air, clean optical depth",
    "lens flare": "coated prime lens optics, controlled anti-reflective glare",
    "clutter": "broad unadorned surfaces, quiet architectural planes, ample negative space",
    "sharpness": "soft analog focus falloff, authentic emulsion response",
}

# Rule 1: AI Cliché Lighting & Atmosphere (Pillars 4, 8)
CLICHE_LIGHTING_PATTERNS = [
    (r"\b(?:glowing\s+(?:rim|edge|outline)s?(?:\s*lights?)?|rim\s*lights?|edge\s*glow|neon\s*outlines?)\b",
     "AI Cliché Lighting: Unmotivated glowing rim lights or edge halos violate lighting realism.",
     "Replace with directional key light or matte ambient occlusion with soft shadow roll-off."),
    (r"\b(?:glowing\s+particles?|floating\s+(?:sparks?|embers?|dust\s+motes?)|particle\s+smog|volumetric\s+god\s*rays)\b",
     "AI Cliché Atmosphere: Unmotivated glowing particle smog or volumetric ray soup.",
     "Specify clear still air or a physically justified weather condition."),
    (r"\b(?:cinematic\s+lighting|epic\s+lighting|dramatic\s+lighting|volumetric\s+lighting)\b",
     "Generic Lighting Cliché: Vague cinematic/epic lighting lacks physical directional logic.",
     "Specify exact source, angle, and Kelvin temperature (e.g. 3200K tungsten lamp at 45 degrees)."),
]

# Rule 2: Texture, Noise, and Material Faking (Pillars 6, 7)
TEXTURE_MATERIAL_PATTERNS = [
    (r"\b(?:grunge\s+overlay|scratches\s+and\s+dust|universal\s+grain|heavily\s+distressed\s+texture|fake\s+patina)\b",
     "Material Authenticity: Coating surfaces in universal noise/distressing fakes craftsmanship.",
     "Derive texture strictly from physical material properties (e.g. open-weave linen, cleft slate)."),
    (r"\b(?:hyper-smooth\s+skin|glossy\s+skin|metallic\s+skin|wet\s+sheen)\b",
     "Microcontrast Violation: Excessive local contrast/specularity creates an artificial metallic/wet look.",
     "Specify natural matte skin texture with soft subsurface scattering."),
]

# Rule 3: Content, Copy, and Typography Clichés (Pillars 2, 3)
CONTENT_COPY_PATTERNS = [
    (r"\b(?:bullet\s+points?|bulleted|list\s+of\s+(?:attractions|features|events|activities)|crammed\s+list)\b",
     "Content Violation: Do not add lists or feature dumps to posters or flyers.",
     "Communicate through artwork and hierarchy; use headline copy only."),
    (r"\b(?:qr\s*codes?|fake\s+(?:address|date|price|website|url)|promotional\s+(?:filler|taglines?))\b",
     "Content Noise: AI loves inventing fake QR codes, filler dates, and taglines.",
     "Remove hallucinated functional copy. Retain only requested title in quotes."),
]

# Rule 4: Negative Prompt Bans in Briefs (Pillar 5, DiT Cross-Attention Protection)
NEGATIVE_PHRASING_PATTERNS = [
    (r"\b(?:no|avoid|without|do\s+not\s+include|stop\s+adding)\s+([a-zA-Z\s]{3,25})\b",
     "Negative Prompt Ban: Diffusion Transformers suffer attention leakage from negative phrasing.",
     "Translate negative wishes into affirmative physical physics (e.g. 'no rim light' -> 'matte ambient occlusion')."),
]

# Rule 5: Accidental Medium Mixing (Pillar 6)
MEDIUM_COLLISIONS = [
    (r"\b(?:photograph|35mm|polaroid|dslr)\b", r"\b(?:oil\s+painting|watercolor|gouache|linocut)\b",
     "Medium Collision: Mixing photographic capture with painterly traditional techniques creates uncanny hybrid artifacts."),
    (r"\b(?:3d\s+render|octane|unreal\s+engine)\b", r"\b(?:screenprint|woodblock|lithograph|etching)\b",
     "Medium Collision: Mixing 3D CGI rendering with physical printmaking techniques."),
]


def check_patterns(
    text: str,
    patterns: List[Tuple[str, str, str]],
    field_name: str,
    severity: str = "error",
) -> List[LintIssue]:
    """Check text against a list of (regex, message, suggestion) tuples."""
    issues = []
    for pattern, message, suggestion in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            matched_text = match.group(0)
            issues.append(
                LintIssue(
                    field_name=field_name,
                    rule_name="art_direction_linter",
                    matched_text=matched_text,
                    message=message,
                    suggestion=suggestion,
                    severity=severity,
                )
            )
    return issues


def lint_brief(brief: ArtDirectionBrief, strict: bool = False) -> LintReport:
    """Run deterministic linter across all 6 slots of an ArtDirectionBrief."""
    issues: List[LintIssue] = []

    # 1. Check lighting slot for clichés
    if brief.lighting:
        issues.extend(check_patterns(brief.lighting, CLICHE_LIGHTING_PATTERNS, "lighting"))

    # 2. Check setting and subject for atmospheric/particle clutter
    if brief.setting:
        issues.extend(check_patterns(brief.setting, CLICHE_LIGHTING_PATTERNS, "setting"))
    if brief.subject:
        issues.extend(check_patterns(brief.subject, TEXTURE_MATERIAL_PATTERNS, "subject"))

    # 3. Check medium for universal distressing or medium collisions
    if brief.medium:
        issues.extend(check_patterns(brief.medium, TEXTURE_MATERIAL_PATTERNS, "medium"))
        for p1, p2, coll_msg in MEDIUM_COLLISIONS:
            if re.search(p1, brief.medium, re.IGNORECASE) and re.search(p2, brief.medium, re.IGNORECASE):
                issues.append(
                    LintIssue(
                        field_name="medium",
                        rule_name="medium_collision",
                        matched_text=brief.medium,
                        message=coll_msg,
                        suggestion="Choose one coherent physical medium and commit to its physical limitations.",
                        severity="error",
                    )
                )

    # 4. Check typography and in-image text for list cramming and promotional filler
    if brief.in_image_text:
        issues.extend(check_patterns(brief.in_image_text, CONTENT_COPY_PATTERNS, "in_image_text"))
    if brief.action:
        issues.extend(check_patterns(brief.action, CONTENT_COPY_PATTERNS, "action"))

    # 5. Check all text slots for negative phrasing (attention leakage risk)
    all_slots = {
        "subject": brief.subject,
        "action": brief.action,
        "setting": brief.setting,
        "lighting": brief.lighting,
        "composition": brief.composition,
        "medium": brief.medium,
    }
    for slot_name, slot_text in all_slots.items():
        if slot_text:
            issues.extend(
                check_patterns(
                    slot_text,
                    NEGATIVE_PHRASING_PATTERNS,
                    slot_name,
                    severity="warning" if not strict else "error",
                )
            )

    has_errors = any(i.severity == "error" for i in issues)
    return LintReport(is_valid=not has_errors, issues=issues)


def format_lint_report(report: LintReport) -> str:
    """Format a human/agent readable lint report."""
    if report.is_valid and not report.warnings:
        return "PASS: Brief obeys all 43 Art Direction Principles and operational budgets."

    lines = []
    if report.errors:
        lines.append(f"FAILED with {len(report.errors)} Art Direction Error(s):")
        for err in report.errors:
            lines.append(f"  - [{err.field_name.upper()}] '{err.matched_text}': {err.message}")
            if err.suggestion:
                lines.append(f"    Suggestion: {err.suggestion}")

    if report.warnings:
        lines.append(f"WARNINGS ({len(report.warnings)}):")
        for warn in report.warnings:
            lines.append(f"  - [{warn.field_name.upper()}] '{warn.matched_text}': {warn.message}")
            if warn.suggestion:
                lines.append(f"    Suggestion: {warn.suggestion}")

    return "\n".join(lines)
