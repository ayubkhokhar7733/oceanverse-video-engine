from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .cards import (
    _load_font,
    _SANS_BOLD_CANDIDATES,
    apply_watermark,
    ensure_watermark,
    render_day_card,
    render_supply_card,
    render_thumbnail,
)
from .images import resolve_panel_image
from .schema import BeatSpec, ChannelConfig, EpisodeSpec, ReelSpec
from .tts import generate_silence, get_audio_duration, synthesize_beat_audio


@dataclass
class RenderedBeat:
    beat: BeatSpec
    chapter_title: str
    frame_path: Path
    audio_path: Path
    segment_path: Path
    start_sec: float
    duration_sec: float


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {res.stderr.strip()}")


def _pad_audio(src_wav: Path, dst_wav: Path, pad_sec: float) -> Path:
    if pad_sec <= 0.01:
        if src_wav != dst_wav:
            dst_wav.write_bytes(src_wav.read_bytes())
        return dst_wav
    _run_ffmpeg(
        [
            "-i",
            str(src_wav),
            "-af",
            f"apad=pad_dur={pad_sec:.3f}",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ]
    )
    return dst_wav


def _render_beat_segment(
    frame_png: Path,
    audio_wav: Path,
    out_mp4: Path,
    duration_sec: float,
    fps: int = 30,
) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-loop",
            "1",
            "-i",
            str(frame_png),
            "-i",
            str(audio_wav),
            "-c:v",
            "libx264",
            "-tune",
            "stillimage",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{duration_sec:.3f}",
            "-shortest",
            str(out_mp4),
        ]
    )
    return out_mp4


def _concat_segments(segments: list[Path], out_mp4: Path) -> Path:
    concat_file = out_mp4.with_suffix(".concat.txt")
    lines = []
    for seg in segments:
        escaped = str(seg.resolve()).replace("\\", "/").replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    concat_file.write_text("\n".join(lines), encoding="utf-8")

    _run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
    )
    return out_mp4


def _mix_ambient_bed(video_mp4: Path, ambient_audio: Path, volume: float, out_mp4: Path) -> Path:
    _run_ffmpeg(
        [
            "-i",
            str(video_mp4),
            "-stream_loop",
            "-1",
            "-i",
            str(ambient_audio),
            "-filter_complex",
            f"[1:a]volume={volume:.3f}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
    )
    return out_mp4


def _make_vertical_frame(
    src_16x9: Path,
    out_9x16: Path,
    hook_text: str = "",
    caption_text: str = "",
) -> Path:
    """Frame a 16:9 comic panel cleanly inside a 1080x1920 vertical YouTube Short / Reel."""
    import textwrap

    w, h = 1080, 1920
    src = Image.open(src_16x9).convert("RGB")

    # Blurred darkened background
    bg = src.resize((w, h), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=30))
    dark = Image.new("RGB", (w, h), (10, 11, 14))
    bg = Image.blend(bg, dark, alpha=0.72)

    # Sharp centered comic panel (full width 1080x608), shifted slightly up to leave room for captions
    panel_h = int(w * 9 / 16)
    panel = src.resize((w, panel_h), Image.Resampling.LANCZOS)
    y_pos = int(h * 0.27)
    bg.paste(panel, (0, y_pos))

    draw = ImageDraw.Draw(bg)
    # Crisp comic borders above and below panel
    draw.rectangle([0, y_pos - 6, w, y_pos], fill=(18, 18, 20))
    draw.rectangle([0, y_pos + panel_h, w, y_pos + panel_h + 6], fill=(18, 18, 20))

    # Top hook badge (auto-sized & vertically centered)
    if hook_text:
        text = hook_text.upper()
        font_size = 46
        font = _load_font(_SANS_BOLD_CANDIDATES, font_size)
        tb = draw.textbbox((0, 0), text, font=font)
        while (tb[2] - tb[0]) > (w - 140) and font_size > 26:
            font_size -= 2
            font = _load_font(_SANS_BOLD_CANDIDATES, font_size)
            tb = draw.textbbox((0, 0), text, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pad_x, pad_y = 32, 18
        bx0 = (w - (tw + 2 * pad_x)) // 2
        by0 = y_pos - (th + 2 * pad_y) - 48
        draw.rounded_rectangle(
            [bx0, by0, bx0 + tw + 2 * pad_x, by0 + th + 2 * pad_y],
            radius=16,
            fill=(217, 56, 41),
            outline=(15, 15, 18),
            width=5,
        )
        draw.text(
            (bx0 + pad_x - tb[0], by0 + pad_y - tb[1]),
            text,
            font=font,
            fill=(255, 255, 255),
        )

    # Bold centered Shorts/Reels captions below the comic panel (auto-sized so text never clips)
    if caption_text:
        cap_size = 50
        wrap_w = 30
        lines = textwrap.wrap(caption_text, width=wrap_w)
        while len(lines) > 4 and cap_size > 36:
            cap_size -= 4
            wrap_w += 3
            lines = textwrap.wrap(caption_text, width=wrap_w)
        cap_font = _load_font(_SANS_BOLD_CANDIDATES, cap_size)
        cy = y_pos + panel_h + 76
        for line in lines[:6]:
            lb = draw.textbbox((0, 0), line, font=cap_font)
            lw, lh = lb[2] - lb[0], lb[3] - lb[1]
            lx = (w - lw) // 2 - lb[0]
            draw.text((lx + 4, cy + 4), line, font=cap_font, fill=(0, 0, 0))
            draw.text(
                (lx, cy),
                line,
                font=cap_font,
                fill=(255, 255, 255),
                stroke_width=6,
                stroke_fill=(14, 14, 16),
            )
            cy += lh + 20

    out_9x16.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out_9x16, "PNG")
    return out_9x16


def _render_reel(
    reel: ReelSpec,
    rendered: list[RenderedBeat],
    reels_dir: Path,
    fps: int,
) -> Path | None:
    id_to_idx = {rb.beat.id: idx for idx, rb in enumerate(rendered)}
    if reel.start_beat not in id_to_idx or reel.end_beat not in id_to_idx:
        return None
    i0 = id_to_idx[reel.start_beat]
    i1 = id_to_idx[reel.end_beat]
    if i1 < i0:
        return None

    seg_paths: list[Path] = []
    work_dir = reels_dir / f"_{reel.name}_tmp"
    work_dir.mkdir(parents=True, exist_ok=True)

    for rb in rendered[i0 : i1 + 1]:
        v_frame = _make_vertical_frame(
            rb.frame_path,
            work_dir / f"{rb.beat.id}_vertical.png",
            hook_text=reel.hook_text,
            caption_text=rb.beat.narration,
        )
        v_seg = _render_beat_segment(
            v_frame,
            rb.audio_path,
            work_dir / f"{rb.beat.id}_vertical.mp4",
            rb.duration_sec,
            fps=fps,
        )
        seg_paths.append(v_seg)

    out_mp4 = reels_dir / f"{reel.name}.mp4"
    _concat_segments(seg_paths, out_mp4)
    return out_mp4


def _format_ts(seconds: float) -> str:
    total = int(round(seconds))
    m, s = divmod(total, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def build_episode(
    episode: EpisodeSpec,
    episode_dir: Path,
    cfg: ChannelConfig,
    root_dir: Path,
    tts_provider: str | None = None,
    image_provider: str | None = None,
    skip_reels: bool = False,
) -> dict[str, Path]:
    """Run the full Beanie-Survives-style video build for an episode directory."""
    build_dir = episode_dir / "build"
    frames_dir = build_dir / "frames"
    audio_dir = build_dir / "audio"
    segs_dir = build_dir / "segments"
    reels_dir = build_dir / "reels"

    for d in (frames_dir, audio_dir, segs_dir, reels_dir):
        d.mkdir(parents=True, exist_ok=True)

    watermark_path = ensure_watermark(cfg, root_dir)

    rendered: list[RenderedBeat] = []
    chapter_timestamps: list[tuple[float, str]] = []
    cursor_sec = 0.0
    first_panel_frame: Path | None = None

    for ch in episode.chapters:
        chapter_timestamps.append((cursor_sec, ch.title))
        for beat in ch.beats:
            raw_frame = frames_dir / f"{beat.id}_raw.png"
            final_frame = frames_dir / f"{beat.id}.png"

            if beat.kind == "day_card":
                render_day_card(
                    day_label=beat.day_label or ch.title,
                    subtitle=beat.subtitle,
                    out_path=final_frame,
                    width=cfg.width,
                    height=cfg.height,
                )
            elif beat.kind == "supply_card":
                render_supply_card(
                    title=beat.supply_title or "SUPPLIES",
                    supplies=beat.supplies,
                    out_path=final_frame,
                    width=cfg.width,
                    height=cfg.height,
                )
            else:
                resolve_panel_image(
                    beat=beat,
                    chapter_title=ch.title,
                    out_path=raw_frame,
                    cfg=cfg,
                    root_dir=root_dir,
                    episode_dir=episode_dir,
                    provider_override=image_provider,
                )
                apply_watermark(raw_frame, watermark_path, final_frame)
                if first_panel_frame is None:
                    first_panel_frame = raw_frame

            # Audio synthesis / timing
            raw_wav = audio_dir / f"{beat.id}_raw.wav"
            final_wav = audio_dir / f"{beat.id}.wav"

            if beat.narration:
                synthesize_beat_audio(beat.narration, raw_wav, cfg, provider_override=tts_provider)
                speech_dur = get_audio_duration(raw_wav)
                gap = beat.gap_after_sec if beat.gap_after_sec is not None else cfg.default_beat_gap_sec
                target_dur = speech_dur + gap
                if beat.kind == "supply_card":
                    target_dur = max(target_dur, cfg.supply_card_min_sec)
                if beat.duration_sec is not None:
                    target_dur = max(target_dur, float(beat.duration_sec))
                _pad_audio(raw_wav, final_wav, max(0.0, target_dur - speech_dur))
                dur = get_audio_duration(final_wav)
            else:
                default_dur = (
                    cfg.day_card_duration_sec
                    if beat.kind == "day_card"
                    else cfg.supply_card_min_sec
                    if beat.kind == "supply_card"
                    else 3.5
                )
                dur = float(beat.duration_sec) if beat.duration_sec is not None else default_dur
                generate_silence(final_wav, dur)

            seg_path = _render_beat_segment(
                frame_png=final_frame,
                audio_wav=final_wav,
                out_mp4=segs_dir / f"{beat.id}.mp4",
                duration_sec=dur,
                fps=cfg.fps,
            )

            rendered.append(
                RenderedBeat(
                    beat=beat,
                    chapter_title=ch.title,
                    frame_path=final_frame,
                    audio_path=final_wav,
                    segment_path=seg_path,
                    start_sec=cursor_sec,
                    duration_sec=dur,
                )
            )
            cursor_sec += dur

    # Assemble full 16:9 episode
    raw_episode_mp4 = build_dir / "episode_raw.mp4"
    episode_mp4 = build_dir / "episode.mp4"
    _concat_segments([rb.segment_path for rb in rendered], raw_episode_mp4)

    ambient_path = (root_dir / cfg.ambient_audio_path) if cfg.ambient_audio_path else None
    if ambient_path and ambient_path.is_file():
        _mix_ambient_bed(raw_episode_mp4, ambient_path, cfg.ambient_volume, episode_mp4)
        raw_episode_mp4.unlink(missing_ok=True)
    else:
        raw_episode_mp4.replace(episode_mp4)

    # Render YouTube Thumbnail
    thumb_bg = None
    if episode.thumbnail.background_image:
        for cand in [
            episode_dir / episode.thumbnail.background_image,
            root_dir / episode.thumbnail.background_image,
            Path(episode.thumbnail.background_image),
        ]:
            if cand.exists():
                thumb_bg = cand
                break
    if thumb_bg is None:
        thumb_bg = first_panel_frame or rendered[0].frame_path

    thumbnail_png = render_thumbnail(
        spec=episode.thumbnail,
        bg_path=thumb_bg,
        out_path=build_dir / "thumbnail.png",
    )

    # Write YouTube description + timestamps
    chapters_lines = [f"{_format_ts(ts)} {title}" for ts, title in chapter_timestamps]
    desc_parts = [episode.title, ""]
    if episode.description:
        desc_parts.extend([episode.description, ""])
    desc_parts.append("Chapters:")
    desc_parts.extend(chapters_lines)
    if episode.sources:
        desc_parts.extend(["", "Survival Sources:"])
        desc_parts.extend(f"- {s}" for s in episode.sources)
    if episode.tags:
        desc_parts.extend(["", " ".join(f"#{t.lstrip('#')}" for t in episode.tags)])

    youtube_txt = build_dir / "youtube_description.txt"
    youtube_txt.write_text("\n".join(desc_parts) + "\n", encoding="utf-8")

    # Write machine-readable timeline.json
    timeline_json = build_dir / "timeline.json"
    timeline_json.write_text(
        json.dumps(
            {
                "episode_id": episode.id,
                "title": episode.title,
                "total_duration_sec": round(cursor_sec, 3),
                "beat_count": len(rendered),
                "chapters": [{"start_sec": round(ts, 2), "title": t} for ts, t in chapter_timestamps],
                "beats": [
                    {
                        "id": rb.beat.id,
                        "kind": rb.beat.kind,
                        "chapter": rb.chapter_title,
                        "start_sec": round(rb.start_sec, 2),
                        "duration_sec": round(rb.duration_sec, 2),
                        "narration": rb.beat.narration,
                    }
                    for rb in rendered
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    outputs: dict[str, Path] = {
        "episode_mp4": episode_mp4,
        "thumbnail_png": thumbnail_png,
        "youtube_description": youtube_txt,
        "timeline_json": timeline_json,
    }

    # Render 9:16 Reels / Shorts teasers
    if not skip_reels and episode.reels:
        for reel in episode.reels:
            reel_mp4 = _render_reel(reel, rendered, reels_dir, fps=cfg.fps)
            if reel_mp4:
                outputs[f"reel:{reel.name}"] = reel_mp4

    return outputs
