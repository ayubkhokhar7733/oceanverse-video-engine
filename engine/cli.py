from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_channel_config, load_episode_spec
from .planner import plan_episode_from_script
from .video import build_episode

_SCRIPT_TEMPLATE = """# Day 0: The Alert
[DAY: DAY 0 | THE ALERT]
You live on the 14th floor. Until tonight, the broken elevator was your biggest problem.
At 10:15 PM, every phone in the block screams at once. Stay inside. Lock your doors.
Fourteen floors down, headlights stop in the middle of the intersection. Nobody gets back into their car.

# Day 1: Counting Supplies
[SUPPLIES: SUPPLIES · DAY 1 | Water: 35 gal (water, 10/10) | Food, rationed: 20 days (food, 10/10) | Power: 100% (power, 10/10)]
First problem: water. High-rise buildings pump water upward with electricity. When the grid drops, upper floors lose pressure first.
You fill the bathtub, every pot, and every bottle before the pipes cough dry. One person needs one gallon a day.

# Day 3: The Blackout
[DAY: DAY 3 | NO POWER]
The lights click off at noon. Your closed freezer will stay cold for about forty-eight hours if you do not open it.
[SUPPLIES: SUPPLIES · DAY 3 | Water: 31 gal (water, 9/10) | Food, rationed: 18 days (food, 9/10) | Power: 0% (power, 0/10)]
Then you hear heavy footsteps coming up the concrete stairwell. Slow. Steady. Stopping at floor twelve.
"""


def cmd_init(args: argparse.Namespace, root_dir: Path) -> int:
    ep_dir = root_dir / "episodes" / args.name
    ep_dir.mkdir(parents=True, exist_ok=True)
    (ep_dir / "panels").mkdir(exist_ok=True)
    script_path = ep_dir / "script.txt"
    if not script_path.exists():
        script_path.write_text(_SCRIPT_TEMPLATE, encoding="utf-8")
    print(f"Created episode folder: {ep_dir}")
    print(f"Edit {script_path}, then run:")
    print(f"  python -m engine plan episodes/{args.name}")
    print(f"  python -m engine build episodes/{args.name}")
    return 0


def cmd_plan(args: argparse.Namespace, root_dir: Path) -> int:
    ep_dir = Path(args.episode_dir)
    if not ep_dir.is_absolute():
        ep_dir = root_dir / ep_dir
    script_path = ep_dir / "script.txt"
    if not script_path.exists():
        print(f"ERROR: {script_path} not found.", file=sys.stderr)
        return 1

    cfg = load_channel_config(root_dir)
    out_yaml = ep_dir / "episode.yaml"
    plan_episode_from_script(
        script_path=script_path,
        out_yaml=out_yaml,
        cfg=cfg,
        title=args.title,
        use_ai=args.ai,
    )
    print(f"Generated shotlist: {out_yaml}")
    return 0


def cmd_build(args: argparse.Namespace, root_dir: Path) -> int:
    ep_dir = Path(args.episode_dir)
    if not ep_dir.is_absolute():
        ep_dir = root_dir / ep_dir
    ep_yaml = ep_dir / "episode.yaml"
    if not ep_yaml.exists():
        script_path = ep_dir / "script.txt"
        if script_path.exists():
            print("No episode.yaml found; auto-planning from script.txt...")
            cfg = load_channel_config(root_dir)
            plan_episode_from_script(script_path, ep_yaml, cfg)
        else:
            print(f"ERROR: Neither {ep_yaml} nor {script_path} found.", file=sys.stderr)
            return 1

    cfg = load_channel_config(root_dir)
    episode = load_episode_spec(ep_yaml)
    print(f"Building episode '{episode.title}' ({ep_dir})...")
    outputs = build_episode(
        episode=episode,
        episode_dir=ep_dir,
        cfg=cfg,
        root_dir=root_dir,
        tts_provider=args.tts,
        image_provider=args.images,
        skip_reels=args.no_reels,
    )
    print("\nBuild complete! Outputs:")
    for key, path in outputs.items():
        print(f"  - {key}: {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    root_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        prog="engine",
        description="Survival Video Engine — static 2D comic panel YouTube & Reels generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new episode folder with a starter script.txt")
    p_init.add_argument("name", help="Episode folder name (e.g. s1e1_blackout)")
    p_init.set_defaults(func=cmd_init)

    p_plan = sub.add_parser("plan", help="Convert script.txt into a beat-by-beat episode.yaml")
    p_plan.add_argument("episode_dir", help="Path to episode folder (e.g. episodes/s1e1_demo)")
    p_plan.add_argument("--title", default=None, help="Episode title")
    p_plan.add_argument("--ai", action="store_true", help="Use Groq or Gemini LLM to enrich panel prompts")
    p_plan.set_defaults(func=cmd_plan)

    p_build = sub.add_parser("build", help="Render audio, panels, cards, 16:9 MP4, thumbnail, and 9:16 Reels")
    p_build.add_argument("episode_dir", help="Path to episode folder (e.g. episodes/s1e1_demo)")
    p_build.add_argument("--tts", choices=["edge", "groq", "gemini", "elevenlabs"], default=None)
    p_build.add_argument("--images", choices=["manual", "cloudflare", "pollinations", "gemini"], default=None)
    p_build.add_argument("--no-reels", action="store_true", help="Skip 9:16 vertical Reel exports")
    p_build.set_defaults(func=cmd_build)

    args = parser.parse_args(argv)
    return args.func(args, root_dir)


if __name__ == "__main__":
    raise SystemExit(main())
