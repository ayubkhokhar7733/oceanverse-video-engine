from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class CharacterConfig:
    id: str
    name: str
    description: str
    reference_image: str = ""


@dataclass
class ChannelConfig:
    name: str
    tagline: str
    watermark_path: str
    watermark_color: str
    watermark_label: str
    width: int = 1920
    height: int = 1080
    fps: int = 30
    default_beat_gap_sec: float = 0.18
    day_card_duration_sec: float = 1.6
    supply_card_min_sec: float = 3.2
    ambient_audio_path: str = ""
    ambient_volume: float = 0.12
    burn_subtitles: bool = False
    base_prompt: str = ""
    character_style: str = ""
    characters: dict[str, CharacterConfig] = field(default_factory=dict)
    tts_config: dict[str, Any] = field(default_factory=dict)
    image_config: dict[str, Any] = field(default_factory=dict)
    planner_config: dict[str, Any] = field(default_factory=dict)


@dataclass
class SupplyMetric:
    label: str
    value: str
    icon: Literal["water", "food", "power", "meds", "fuel"] = "water"
    total_icons: int = 10
    remaining_icons: int = 10


@dataclass
class BeatSpec:
    id: str
    kind: Literal["panel", "day_card", "supply_card"] = "panel"
    narration: str = ""
    # For panel beats
    prompt: str = ""
    image: str = ""
    characters: list[str] = field(default_factory=list)
    room_ref: str = ""
    # For day_card beats
    day_label: str = ""
    subtitle: str = ""
    # For supply_card beats
    supply_title: str = ""
    supplies: list[SupplyMetric] = field(default_factory=list)
    # Timing overrides
    duration_sec: float | None = None
    gap_after_sec: float | None = None


@dataclass
class ChapterSpec:
    title: str
    beats: list[BeatSpec] = field(default_factory=list)


@dataclass
class ThumbnailSpec:
    headline: str = "30 DAYS"
    badge_text: str = "DAY 1"
    badge_color: str = "#D93829"
    background_image: str = ""
    prompt: str = ""


@dataclass
class ReelSpec:
    name: str
    start_beat: str
    end_beat: str
    hook_text: str = ""


@dataclass
class EpisodeSpec:
    id: str
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    thumbnail: ThumbnailSpec = field(default_factory=ThumbnailSpec)
    chapters: list[ChapterSpec] = field(default_factory=list)
    reels: list[ReelSpec] = field(default_factory=list)
