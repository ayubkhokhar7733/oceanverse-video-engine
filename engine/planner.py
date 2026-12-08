from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import yaml

from .schema import ChannelConfig

_DAY_RE = re.compile(r"^\[DAY:\s*([^|\]]+?)(?:\s*\|\s*([^\]]+))?\]$", re.IGNORECASE)
_SUPPLY_RE = re.compile(r"^\[SUPPLIES:\s*([^\]]+)\]$", re.IGNORECASE)
_SUPPLY_ITEM_RE = re.compile(
    r"^(?P<label>[^:]+):\s*(?P<value>[^(]+?)\s*\((?P<icon>\w+)\s*,\s*(?P<rem>\d+)\s*/\s*(?P<tot>\d+)\)$"
)


def _split_into_visual_beats(text: str, target_words: int = 18) -> list[str]:
    """Split narration paragraph into ~4-7 second visual beats (~14-22 words each)."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    beats: list[str] = []
    buf: list[str] = []
    word_count = 0

    for sent in sentences:
        sw = len(sent.split())
        if buf and (word_count + sw > target_words + 6 or word_count >= target_words - 4):
            beats.append(" ".join(buf))
            buf = [sent]
            word_count = sw
        else:
            buf.append(sent)
            word_count += sw

    if buf:
        beats.append(" ".join(buf))
    return beats


def _parse_supply_directive(body: str) -> tuple[str, list[dict[str, Any]]]:
    parts = [p.strip() for p in body.split("|") if p.strip()]
    title = parts[0] if parts else "SUPPLIES"
    items: list[dict[str, Any]] = []
    for raw in parts[1:]:
        m = _SUPPLY_ITEM_RE.match(raw)
        if m:
            items.append(
                {
                    "label": m.group("label").strip(),
                    "value": m.group("value").strip(),
                    "icon": m.group("icon").strip().lower(),
                    "remaining_icons": int(m.group("rem")),
                    "total_icons": int(m.group("tot")),
                }
            )
    return title, items


def _enrich_prompts_with_llm(
    chapters: list[dict[str, Any]],
    cfg: ChannelConfig,
) -> list[dict[str, Any]]:
    """Use Groq (openai/gpt-oss-120b) or Gemini (gemini-3.8-flash) to write 2D comic panel prompts."""
    import requests

    panel_beats = []
    for ch in chapters:
        for b in ch["beats"]:
            if b["kind"] == "panel":
                panel_beats.append({"id": b["id"], "chapter": ch["title"], "narration": b["narration"]})

    if not panel_beats:
        return chapters

    cast_desc = "\n".join(f"- {cid}: {c.name} ({c.description})" for cid, c in cfg.characters.items())
    prompt = (
        "You are a storyboard director for a 2D static-comic survival YouTube channel.\n"
        "For each narration beat below, write a concise, concrete single-frame visual scene prompt "
        "(camera angle, lighting, character pose, environment props) and list which character IDs appear.\n"
        f"Available character IDs:\n{cast_desc}\n\n"
        "Return ONLY a JSON object mapping beat id -> {\"prompt\": str, \"characters\": [str]}.\n\n"
        f"Beats:\n{json.dumps(panel_beats, indent=2)}"
    )

    provider = (cfg.planner_config.get("provider") or "groq").lower()
    raw = ""

    if (provider == "groq" or not os.environ.get("GEMINI_API_KEY")) and os.environ.get("GROQ_API_KEY"):
        model = cfg.planner_config.get("groq_model", "openai/gpt-oss-120b")
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "temperature": 0.4,
            },
            timeout=60,
        )
        resp.raise_for_status()
        raw = (resp.json()["choices"][0]["message"]["content"] or "").strip()
    elif os.environ.get("GEMINI_API_KEY"):
        from google import genai

        client = genai.Client()
        model = cfg.planner_config.get("gemini_model", "gemini-3.8-flash")
        interaction = client.interactions.create(model=model, input=prompt)
        raw = (interaction.output_text or "").strip()
    else:
        return chapters

    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL)
    mapping = json.loads(raw)

    for ch in chapters:
        for b in ch["beats"]:
            if b["id"] in mapping:
                b["prompt"] = mapping[b["id"]].get("prompt", b["prompt"])
                b["characters"] = mapping[b["id"]].get("characters", b["characters"])
    return chapters


def plan_episode_from_script(
    script_path: Path,
    out_yaml: Path,
    cfg: ChannelConfig,
    title: str | None = None,
    use_ai: bool = False,
) -> Path:
    """Convert a plain-text script with # chapters and [DAY:]/[SUPPLIES:] tags into episode.yaml."""
    lines = script_path.read_text(encoding="utf-8").splitlines()
    chapters: list[dict[str, Any]] = []
    current_chapter: dict[str, Any] = {"title": "Day 0: Opening", "beats": []}
    beat_idx = 1

    def _next_id() -> str:
        nonlocal beat_idx
        bid = f"b{beat_idx:03d}"
        beat_idx += 1
        return bid

    para_buf: list[str] = []

    def _flush_para() -> None:
        if not para_buf:
            return
        text = " ".join(para_buf).strip()
        para_buf.clear()
        for chunk in _split_into_visual_beats(text):
            current_chapter["beats"].append(
                {
                    "id": _next_id(),
                    "kind": "panel",
                    "narration": chunk,
                    "prompt": f"2D survival comic panel illustrating: {chunk}",
                    "characters": ["protagonist"],
                }
            )

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            _flush_para()
            continue

        if line.startswith("# "):
            _flush_para()
            if current_chapter["beats"]:
                chapters.append(current_chapter)
            current_chapter = {"title": line[2:].strip(), "beats": []}
            continue

        m_day = _DAY_RE.match(line)
        if m_day:
            _flush_para()
            current_chapter["beats"].append(
                {
                    "id": _next_id(),
                    "kind": "day_card",
                    "day_label": m_day.group(1).strip(),
                    "subtitle": (m_day.group(2) or "").strip(),
                }
            )
            continue

        m_sup = _SUPPLY_RE.match(line)
        if m_sup:
            _flush_para()
            sup_title, sup_items = _parse_supply_directive(m_sup.group(1))
            current_chapter["beats"].append(
                {
                    "id": _next_id(),
                    "kind": "supply_card",
                    "supply_title": sup_title,
                    "supplies": sup_items,
                }
            )
            continue

        para_buf.append(line)

    _flush_para()
    if current_chapter["beats"]:
        chapters.append(current_chapter)

    if use_ai:
        chapters = _enrich_prompts_with_llm(chapters, cfg)

    ep_id = script_path.parent.name
    first_beat = chapters[0]["beats"][0]["id"] if chapters and chapters[0]["beats"] else "b001"
    all_beats = [b["id"] for ch in chapters for b in ch["beats"]]
    reel_end = all_beats[min(5, len(all_beats) - 1)] if all_beats else first_beat

    doc = {
        "id": ep_id,
        "title": title or ep_id.replace("_", " ").title(),
        "description": "Write your 3-sentence YouTube hook here.\n\nPart 2 is coming.",
        "tags": ["survival", "apocalypse", "story"],
        "sources": [],
        "thumbnail": {
            "headline": "30 DAYS",
            "badge_text": "DAY 1",
            "badge_color": "#D93829",
            "prompt": "Dramatic survival thumbnail showing protagonist in foreground looking alarmed with disaster behind them",
        },
        "reels": [
            {
                "name": "reel_01_hook",
                "start_beat": first_beat,
                "end_beat": reel_end,
                "hook_text": "PART 1 — FULL EPISODE ON YOUTUBE",
            }
        ],
        "chapters": chapters,
    }

    out_yaml.parent.mkdir(parents=True, exist_ok=True)
    out_yaml.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )
    return out_yaml
