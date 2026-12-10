from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from engine.config import load_channel_config
from engine.tts import generate_silence, get_audio_duration, synthesize_beat_audio

from .audio_fx import generate_ambient_music_bed, generate_sfx_pack, mix_music_and_sfx
from .media import fetch_scene_media
from .templates import build_scene_html, build_thumbnail_html


def _launch_browser(p: Any) -> Any:
    """Use pre-installed Edge on Windows if present; otherwise standard Playwright Chromium (Linux/GitHub Actions)."""
    import platform

    if platform.system() == "Windows" and Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe").exists():
        return p.chromium.launch(channel="msedge", headless=True)
    return p.chromium.launch(headless=True)


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {res.stderr.strip()}")


def _render_scene_video(
    page: Any,
    html_path: Path,
    audio_wav: Path,
    out_mp4: Path,
    duration_sec: float,
    fps: int = 24,
) -> Path:
    """Step window.__setTime(t) frame-by-frame in headless Edge and pipe JPEG frames directly to FFmpeg."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    page.goto(html_path.resolve().as_uri(), wait_until="load")

    total_frames = max(1, int(round(duration_sec * fps)))
    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(audio_wav),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for i in range(total_frames):
            t = i / fps
            page.evaluate("([t, d]) => window.__setTime && window.__setTime(t, d)", [t, duration_sec])
            frame_bytes = page.screenshot(type="jpeg", quality=90)
            proc.stdin.write(frame_bytes)
    finally:
        proc.stdin.close()

    stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg pipe render failed: {stderr}")
    return out_mp4


def build_paper_episode(
    video_yaml: Path,
    root_dir: Path,
    fps: int = 24,
    tts_provider: str | None = None,
    media_source: str = "auto",
    options: dict[str, Any] | None = None,
) -> dict[str, Path]:
    """Render an entire HTML/CSS/JS paper-cutout documentary episode to 1080p MP4 + HTML thumbnail."""
    load_dotenv(root_dir / ".env")
    cfg = load_channel_config(root_dir)
    opts = options or {}
    if opts.get("edge_voice"):
        cfg.tts_config["edge_voice"] = opts["edge_voice"]
    data: dict[str, Any] = yaml.safe_load(video_yaml.read_text(encoding="utf-8")) or {}

    ep_dir = video_yaml.parent
    build_dir = ep_dir / "build"
    html_dir = build_dir / "html"
    media_dir = build_dir / "media"
    audio_dir = build_dir / "audio"
    segs_dir = build_dir / "segments"
    for d in (html_dir, media_dir, audio_dir, segs_dir):
        d.mkdir(parents=True, exist_ok=True)

    scenes: list[dict[str, Any]] = data.get("scenes") or []
    prepared: list[tuple[dict[str, Any], Path, Path, float]] = []

    for idx, sc in enumerate(scenes):
        sid = sc.get("id") or f"s{idx + 1:03d}"
        narration = (sc.get("narration") or "").strip()
        audio_wav = audio_dir / f"{sid}.wav"

        if narration:
            synthesize_beat_audio(narration, audio_wav, cfg, provider_override=tts_provider)
            dur = get_audio_duration(audio_wav) + float(sc.get("gap_after_sec", 0.25))
            # Pad small gap onto wav
            padded = audio_dir / f"{sid}_pad.wav"
            _run_ffmpeg(
                [
                    "-i",
                    str(audio_wav),
                    "-af",
                    f"apad=pad_dur={float(sc.get('gap_after_sec', 0.25)):.3f}",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-c:a",
                    "pcm_s16le",
                    str(padded),
                ]
            )
            audio_wav = padded
            dur = get_audio_duration(audio_wav)
        else:
            dur = float(sc.get("duration_sec", 3.0))
            generate_silence(audio_wav, dur)

        photo_path = None
        if (sc.get("template") or "photo_frame").lower() == "photo_frame":
            photo_path = fetch_scene_media(
                query=sc.get("query", ""),
                cache_dir=media_dir,
                source=sc.get("source", media_source),
                local_image=sc.get("image", ""),
                episode_dir=ep_dir,
            )

        html_str = build_scene_html(sc, photo_path=photo_path, options=opts)
        html_path = html_dir / f"{sid}.html"
        html_path.write_text(html_str, encoding="utf-8")
        prepared.append((sc, html_path, audio_wav, dur))

    # Generate a dedicated dramatic hero illustration for thumbnail.png (Cloudflare Flux) or fallback to media
    hero_photo: Path | None = None
    if opts.get("thumbnail_enabled", True):
        thumb_prompt = (
            f"Dramatic cinematic 2D stylized deep ocean documentary thumbnail artwork about {data.get('title', 'deep sea predator')}, "
            "giant marine creature glowing in deep abyssal blue water on the right side, dark open water on the left side for title text, "
            "high contrast, vibrant teal and deep navy colors, no text, no letters, no watermark"
        )
        hero_photo = fetch_scene_media(thumb_prompt, media_dir, source="cloudflare")
    if hero_photo is None:
        for f in sorted(media_dir.glob("*.jpg")):
            hero_photo = f
            break

    seg_paths: list[Path] = []
    thumbnail_png = build_dir / "thumbnail.png"
    with sync_playwright() as p:
        browser = _launch_browser(p)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        try:
            for idx, (sc, html_path, audio_wav, dur) in enumerate(prepared):
                sid = sc.get("id") or f"s{idx + 1:03d}"
                seg_mp4 = segs_dir / f"{sid}.mp4"
                print(f"  Rendering {sid} ({sc.get('template', 'photo_frame')}, {dur:.1f}s @ {fps}fps)...", flush=True)
                _render_scene_video(page, html_path, audio_wav, seg_mp4, dur, fps=fps)
                page.evaluate("([t, d]) => window.__setTime && window.__setTime(t, d)", [dur * 0.55, dur])
                page.screenshot(path=str(build_dir / f"preview_{sid}.png"))
                seg_paths.append(seg_mp4)

            # Render HTML/CSS YouTube Thumbnail (1280x720)
            if opts.get("thumbnail_enabled", True):
                thumb_html = build_thumbnail_html(
                    headline=opts.get("thumbnail_headline") or data.get("title", "THE DEEP OCEAN")[:28],
                    highlight=opts.get("thumbnail_highlight", ""),
                    topic_badge=opts.get("topic_logo_text", ""),
                    photo_path=hero_photo,
                )
                thumb_html_path = html_dir / "thumbnail.html"
                thumb_html_path.write_text(thumb_html, encoding="utf-8")
                tpage = browser.new_page(viewport={"width": 1280, "height": 720})
                tpage.goto(thumb_html_path.resolve().as_uri(), wait_until="networkidle")
                tpage.screenshot(path=str(thumbnail_png))
                tpage.close()
        finally:
            browser.close()

    # Concatenate all segments cleanly
    concat_file = build_dir / "concat.txt"
    concat_lines = [
        f"file '{str(s.resolve()).replace(chr(92), '/')}'"
        for s in seg_paths
    ]
    concat_file.write_text("\n".join(concat_lines), encoding="utf-8")

    raw_episode_mp4 = build_dir / "episode_raw.mp4"
    episode_mp4 = build_dir / "episode.mp4"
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
            str(raw_episode_mp4),
        ]
    )

    # Mix 100% copyright-free ambient music bed + scene-synced SFX
    total_dur = sum(d for _, _, _, d in prepared)
    sfx_pack = generate_sfx_pack(root_dir / "assets" / "sfx")
    custom_music = root_dir / "assets" / "audio" / "music.mp3"
    music_bed = custom_music if custom_music.exists() else generate_ambient_music_bed(build_dir / "music_bed.wav", total_dur + 1.0)

    sfx_events: list[tuple[float, Path, float]] = []
    cursor = 0.0
    for sc, _, _, dur in prepared:
        tpl = (sc.get("template") or "photo_frame").lower()
        if tpl == "ocean_surface":
            sfx_events.append((cursor, sfx_pack["wave"], 0.45))
        elif tpl == "photo_frame":
            sfx_events.append((cursor + 0.05, sfx_pack["paper_whoosh"], 0.50))
            if sc.get("sticker"):
                sfx_events.append((cursor + 0.45, sfx_pack["pop"], 0.45))
        elif tpl == "depth_meter":
            sfx_events.append((cursor + 0.15, sfx_pack["sonar"], 0.42))
        elif tpl == "comparison":
            sfx_events.append((cursor + 0.08, sfx_pack["pop"], 0.40))
        else:
            sfx_events.append((cursor + 0.05, sfx_pack["paper_whoosh"], 0.45))
        cursor += dur

    if opts.get("music_enabled", True):
        mix_music_and_sfx(
            video_mp4=raw_episode_mp4,
            out_mp4=episode_mp4,
            music_wav=music_bed,
            sfx_events=sfx_events,
            music_volume=0.30,
        )
        raw_episode_mp4.unlink(missing_ok=True)
    else:
        raw_episode_mp4.replace(episode_mp4)

    result: dict[str, Path] = {"episode_mp4": episode_mp4}
    if thumbnail_png.exists():
        result["thumbnail_png"] = thumbnail_png
    return result


def export_paper_short(
    episode_mp4: Path,
    out_short_mp4: Path,
    hook_text: str = "OCEAN MYSTERIES · PART 1",
) -> Path:
    """Wrap a 16:9 paper-cutout episode into a 1080x1920 vertical YouTube Short / Reel."""
    out_short_mp4.parent.mkdir(parents=True, exist_ok=True)
    safe_hook = hook_text.upper().replace(":", r"\:").replace("'", r"\'")
    import platform

    if platform.system() == "Windows":
        font_opt = "fontfile='C\\:/Windows/Fonts/segoeuib.ttf':"
    else:
        font_opt = "fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf':"
    vf = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        "boxblur=28:4,eq=brightness=-0.22[bg];"
        "[0:v]scale=1080:608:flags=lanczos[fg];"
        "[bg][fg]overlay=0:(H-h)/2,"
        f"drawbox=x=90:y=510:w=900:h=96:color=#D93829@0.96:t=fill,"
        f"drawtext={font_opt}text='{safe_hook}':"
        "fontcolor=white:fontsize=40:x=(w-text_w)/2:y=536"
    )
    _run_ffmpeg(
        [
            "-i",
            str(episode_mp4),
            "-filter_complex",
            vf,
            "-map",
            "0:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out_short_mp4),
        ]
    )
    return out_short_mp4
