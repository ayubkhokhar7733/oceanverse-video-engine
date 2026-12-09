from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .planner import plan_paper_video
from .renderer import build_paper_episode, export_paper_short
from .script_gen import generate_script_with_groq


def _add_render_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--tts", choices=["edge", "groq", "gemini", "elevenlabs"], default="edge")
    p.add_argument("--voice", default="en-US-ChristopherNeural", help="Edge TTS voice name")
    p.add_argument("--media", choices=["auto", "wikimedia", "pexels", "pixabay", "cloudflare"], default="auto")
    p.add_argument("--format", choices=["16:9", "9:16", "both"], default="both")
    p.add_argument("--short", action="store_true", help="Alias for --format both")
    p.add_argument("--hook", default="OCEAN MYSTERIES · PART 1")
    p.add_argument("--channel-logo", default="", help="Channel logo text (empty disables)")
    p.add_argument("--channel-logo-pos", choices=["top-left", "top-right"], default="top-left")
    p.add_argument("--topic-logo", default="", help="Auto topic logo text (empty disables)")
    p.add_argument("--topic-logo-pos", choices=["top-left", "top-right"], default="top-right")
    p.add_argument("--subtitles", action="store_true", help="Enable standard bottom subtitles")
    p.add_argument("--no-music", action="store_true", help="Disable ambient music and SFX")
    p.add_argument("--no-thumbnail", action="store_true", help="Skip HTML/CSS thumbnail")
    p.add_argument("--thumb-headline", default="")
    p.add_argument("--thumb-highlight", default="")


def _opts_from_args(args: argparse.Namespace) -> dict:
    return {
        "edge_voice": args.voice,
        "channel_logo_enabled": bool(args.channel_logo),
        "channel_logo_text": args.channel_logo,
        "channel_logo_pos": args.channel_logo_pos,
        "topic_logo_enabled": bool(args.topic_logo),
        "topic_logo_text": args.topic_logo,
        "topic_logo_pos": args.topic_logo_pos,
        "subtitles_enabled": bool(args.subtitles),
        "music_enabled": not bool(args.no_music),
        "thumbnail_enabled": not bool(args.no_thumbnail),
        "thumbnail_headline": args.thumb_headline,
        "thumbnail_highlight": args.thumb_highlight,
    }


def main(argv: list[str] | None = None) -> int:
    root_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        prog="paper_engine",
        description="HTML/CSS/JS Paper-Cutout Documentary Video Engine (Oceanverse style).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Use Groq to convert script.txt into a paper-cutout video.yaml")
    p_plan.add_argument("episode_dir")
    p_plan.add_argument("--title", default=None)

    p_build = sub.add_parser("build", help="Render animated HTML/CSS/JS paper-cutout episode")
    p_build.add_argument("episode_dir")
    _add_render_flags(p_build)

    p_short = sub.add_parser("short", help="Convert an already-built episode.mp4 into a 9:16 Short")
    p_short.add_argument("episode_dir")
    p_short.add_argument("--hook", default="WHY ORCAS NEVER ATTACK US")

    p_run = sub.add_parser("run", help="All-in-one pipeline (Groq script gen OR custom script -> plan -> build)")
    p_run.add_argument("episode_dir")
    p_run.add_argument("--mode", choices=["generate", "script"], default="generate")
    p_run.add_argument("--topic", default="Mariana Trench")
    p_run.add_argument("--duration", type=float, default=0.5, help="Target script duration in minutes")
    p_run.add_argument("--language", default="English")
    p_run.add_argument("--title", default="")
    p_run.add_argument("--script-file", default="")
    _add_render_flags(p_run)

    args = parser.parse_args(argv)
    ep_dir = Path(args.episode_dir)
    if not ep_dir.is_absolute():
        ep_dir = root_dir / ep_dir
    ep_dir.mkdir(parents=True, exist_ok=True)

    if args.command == "plan":
        script_path = ep_dir / "script.txt"
        if not script_path.exists():
            print(f"ERROR: {script_path} not found.", file=sys.stderr)
            return 1
        out = plan_paper_video(script_path, ep_dir / "video.yaml", root_dir, title=args.title, language=getattr(args, "language", "French"))
        print(f"Planned paper-cutout video: {out}")
        return 0

    if args.command == "short":
        ep_mp4 = ep_dir / "build" / "episode.mp4"
        if not ep_mp4.exists():
            print(f"ERROR: {ep_mp4} not found. Run 'build' first.", file=sys.stderr)
            return 1
        out_short = export_paper_short(ep_mp4, ep_dir / "build" / "short.mp4", hook_text=args.hook)
        print(f"Exported vertical Short: {out_short}")
        return 0

    if args.command == "run":
        script_path = ep_dir / "script.txt"
        if args.mode == "generate":
            print(f"Generating {args.duration}m script about '{args.topic}' with Groq...", flush=True)
            generate_script_with_groq(
                topic=args.topic,
                duration_min=args.duration,
                out_path=script_path,
                root_dir=root_dir,
                language=args.language,
            )
        elif args.script_file:
            script_path.write_text(Path(args.script_file).read_text(encoding="utf-8"), encoding="utf-8")
        if not script_path.exists():
            print(f"ERROR: {script_path} not found.", file=sys.stderr)
            return 1
        plan_paper_video(script_path, ep_dir / "video.yaml", root_dir, title=args.title or args.topic, language=args.language)

    video_yaml = ep_dir / "video.yaml"
    if not video_yaml.exists():
        print(f"ERROR: {video_yaml} not found.", file=sys.stderr)
        return 1

    opts = _opts_from_args(args)
    if args.command == "run" and not opts["topic_logo_text"] and args.topic:
        opts["topic_logo_text"] = args.topic[:22]

    outputs = build_paper_episode(
        video_yaml=video_yaml,
        root_dir=root_dir,
        fps=args.fps,
        tts_provider=args.tts,
        media_source=args.media,
        options=opts,
    )
    want_short = args.short or args.format in ("9:16", "both")
    if want_short:
        outputs["short_mp4"] = export_paper_short(
            outputs["episode_mp4"],
            ep_dir / "build" / "short.mp4",
            hook_text=args.hook,
        )

    print("\nBuild complete! Outputs:")
    for k, v in outputs.items():
        print(f"  - {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
