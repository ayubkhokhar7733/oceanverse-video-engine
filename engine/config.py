from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from .schema import (
    BeatSpec,
    ChannelConfig,
    ChapterSpec,
    CharacterConfig,
    EpisodeSpec,
    ReelSpec,
    SupplyMetric,
    ThumbnailSpec,
)


def load_channel_config(root_dir: Path, config_path: Path | None = None) -> ChannelConfig:
    load_dotenv(root_dir / ".env")
    path = config_path or (root_dir / "channel.yaml")
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    ch = data.get("channel", {})
    vid = data.get("video", {})
    style = data.get("visual_style", {})
    prov = data.get("providers", {})

    chars: dict[str, CharacterConfig] = {}
    for cid, cdata in (data.get("characters") or {}).items():
        chars[cid] = CharacterConfig(
            id=cid,
            name=cdata.get("name", cid),
            description=cdata.get("description", ""),
            reference_image=cdata.get("reference_image", ""),
        )

    return ChannelConfig(
        name=ch.get("name", "Survival Channel"),
        tagline=ch.get("tagline", ""),
        watermark_path=ch.get("watermark_path", "assets/watermark.png"),
        watermark_color=ch.get("watermark_color", "#1CA3B5"),
        watermark_label=ch.get("watermark_label", "SC"),
        width=int(vid.get("width", 1920)),
        height=int(vid.get("height", 1080)),
        fps=int(vid.get("fps", 30)),
        default_beat_gap_sec=float(vid.get("default_beat_gap_sec", 0.18)),
        day_card_duration_sec=float(vid.get("day_card_duration_sec", 1.6)),
        supply_card_min_sec=float(vid.get("supply_card_min_sec", 3.2)),
        ambient_audio_path=vid.get("ambient_audio_path", ""),
        ambient_volume=float(vid.get("ambient_volume", 0.12)),
        burn_subtitles=bool(vid.get("burn_subtitles", False)),
        base_prompt=(style.get("base_prompt") or "").strip(),
        character_style=(style.get("character_style") or "").strip(),
        characters=chars,
        tts_config=prov.get("tts", {}),
        image_config=prov.get("image", {}),
        planner_config=prov.get("planner", {}),
    )


def load_episode_spec(episode_yaml: Path) -> EpisodeSpec:
    data: dict[str, Any] = yaml.safe_load(episode_yaml.read_text(encoding="utf-8")) or {}

    thumb_raw = data.get("thumbnail") or {}
    thumbnail = ThumbnailSpec(
        headline=thumb_raw.get("headline", data.get("title", "DAY 1")),
        badge_text=thumb_raw.get("badge_text", "DAY 1"),
        badge_color=thumb_raw.get("badge_color", "#D93829"),
        background_image=thumb_raw.get("background_image", ""),
        prompt=thumb_raw.get("prompt", ""),
    )

    chapters: list[ChapterSpec] = []
    beat_counter = 1
    for ch_raw in data.get("chapters") or []:
        beats: list[BeatSpec] = []
        for b_raw in ch_raw.get("beats") or []:
            bid = b_raw.get("id") or f"b{beat_counter:03d}"
            beat_counter += 1
            supplies = [
                SupplyMetric(
                    label=s.get("label", "Item"),
                    value=str(s.get("value", "")),
                    icon=s.get("icon", "water"),
                    total_icons=int(s.get("total_icons", 10)),
                    remaining_icons=int(s.get("remaining_icons", 10)),
                )
                for s in (b_raw.get("supplies") or [])
            ]
            beats.append(
                BeatSpec(
                    id=bid,
                    kind=b_raw.get("kind", "panel"),
                    narration=(b_raw.get("narration") or "").strip(),
                    prompt=(b_raw.get("prompt") or "").strip(),
                    image=b_raw.get("image", ""),
                    characters=list(b_raw.get("characters") or []),
                    room_ref=b_raw.get("room_ref", ""),
                    day_label=b_raw.get("day_label", ""),
                    subtitle=b_raw.get("subtitle", ""),
                    supply_title=b_raw.get("supply_title", ""),
                    supplies=supplies,
                    duration_sec=b_raw.get("duration_sec"),
                    gap_after_sec=b_raw.get("gap_after_sec"),
                )
            )
        chapters.append(ChapterSpec(title=ch_raw.get("title", "Chapter"), beats=beats))

    reels = [
        ReelSpec(
            name=r.get("name", f"reel_{idx + 1:02d}"),
            start_beat=r.get("start_beat", ""),
            end_beat=r.get("end_beat", ""),
            hook_text=r.get("hook_text", ""),
        )
        for idx, r in enumerate(data.get("reels") or [])
    ]

    return EpisodeSpec(
        id=data.get("id", episode_yaml.parent.name),
        title=data.get("title", episode_yaml.parent.name),
        description=(data.get("description") or "").strip(),
        tags=list(data.get("tags") or []),
        sources=list(data.get("sources") or []),
        thumbnail=thumbnail,
        chapters=chapters,
        reels=reels,
    )
