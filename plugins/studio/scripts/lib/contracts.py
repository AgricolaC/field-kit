"""Domain contracts and data shapes for field-kit studio."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class StyleMatrix:
    """Aesthetic rules extracted from an overdrive art movement manifesto."""
    movement: str
    palette_primary: List[str] = field(default_factory=list)
    palette_accent: List[str] = field(default_factory=list)
    contrast_curve: str = ""
    medium: str = ""
    paper_or_texture: str = ""
    linework_or_render: str = ""
    lens_optics: str = ""
    lighting_doctrine: str = ""
    negative_constraints: List[str] = field(default_factory=list)


@dataclass
class ArtDirectionBrief:
    """The canonical 2026 6-slot art direction brief."""
    title: str
    subject: str
    action: str
    setting: str
    lighting: str
    composition: str
    medium: str
    in_image_text: Optional[str] = None
    character_ref: Optional[str] = None
    character_refs: List[str] = field(default_factory=list)  # Supports multi-character scenes
    character_weight: int = 0  # 0 for face-only (standard for wardrobe independence), 100 for full
    style_ref: Optional[str] = None
    style_weight: int = 100
    personalization_code: Optional[str] = None
    aspect_ratio: str = "16:9"
    version: str = "7"
    style_matrix: Optional[StyleMatrix] = None


@dataclass
class KineticVideoDirective:
    """Cinematic camera vectors and physical motion directives for video engines."""
    camera_motion: str
    subject_action: str
    environmental_motion: str
    duration_seconds: float = 3.5
    fps: int = 24


@dataclass
class AcousticFoleyCue:
    """Physical acoustic recipe for Foley generators (ElevenLabs / MMAudio)."""
    object_name: str
    material: str
    action: str
    acoustic_environment: str
    duration_seconds: float = 3.5


@dataclass
class ProductionDeck:
    """Consolidated Option A output deck containing formatted cards for web interfaces."""
    title: str
    midjourney_command: str
    kinetic_video_prompt: str
    acoustic_foley_card: str
    ambient_scoring_prompt: str
    markdown_deck: str
