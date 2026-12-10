from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import requests
import yaml
from dotenv import load_dotenv

_VALID_TEMPLATES = [
    "dynamic_scene",
    "swimmer_badges",
    "scale_diagram",
    "prey_grid",
    "visual_equation",
    "ocean_surface",
    "deep_water",
    "underwater_cliff",
    "roadmap",
    "medallions",
    "timeline",
    "photo_frame",
    "depth_meter",
    "comparison",
    "title_card",
]


def _split_script_into_beats(script_text: str, target_words: int = 16) -> list[str]:
    """Split a full script into crisp 4-7 second spoken beats (~12-20 words = 1-2 subtitle lines)."""
    clean = re.sub(r"\s+", " ", script_text.strip())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", clean) if s.strip()]
    beats: list[str] = []
    buf: list[str] = []
    wc = 0

    for sent in sentences:
        sw = len(sent.split())
        if buf and (wc + sw > target_words + 6 or wc >= target_words - 3):
            beats.append(" ".join(buf))
            buf = [sent]
            wc = sw
        else:
            buf.append(sent)
            wc += sw
    if buf:
        beats.append(" ".join(buf))
    return beats


def _plan_chunk_with_groq(
    api_key: str,
    beats_chunk: list[tuple[str, str]],
    language: str,
) -> list[dict[str, Any]]:
    payload_list = [{"id": bid, "narration": text} for bid, text in beats_chunk]
    prompt = (
        "You are the motion-graphics director for a French/international Oceanverse-style 2D paper-cutout documentary.\n"
        f"CRITICAL LANGUAGE RULE: ALL on-screen text (headline, label, tag, title, subtitle, caption, items) MUST be written in {language} (matching the narration). ONLY 'query' (for stock photo search) should be in English.\n"
        "CRITICAL CREATURE MATCHING: Always match the animal to the narration: cachalot/baleine -> 'whale', calmar/pieuvre -> 'squid', orque -> 'orca', requin -> 'shark', plongeur/humain -> 'diver'.\n"
        "CRITICAL SYNC RULE: Every second of the video MUST visually illustrate the exact words being spoken.\n"
        "Prefer 'dynamic_scene' for rich bespoke visual metaphors where 2-4 paper-cutout SVG objects & keyword tags pop in sequentially at 'enter_at_pct' (0.0 to 0.85) synced to the narration!\n"
        "CRITICAL VARIETY RULE: NEVER use the same 'template' twice in a row (except 'dynamic_scene' with completely different SVG visuals). Choose from:\n"
        "0. 'dynamic_scene': universal narration-synced SVG paper-cutout scene! Fields: bg_theme ('deep_ocean'|'abyss'|'surface'|'prehistoric'|'warm_paper'), elements: [{svg: '<svg viewBox=\"0 0 240 240\" width=\"240\" height=\"240\">...</svg>', x: 300..1620, y: 220..760, enter_at_pct: 0.0..0.75, motion: 'float'|'swim_right'|'swim_left'|'rise'}], tags: [{text: 'short 2-3 words in narration language', x: 350..1550, y: 150..820, enter_at_pct: 0.1..0.8, color: '#F4EDE0'|'#E04332'}]\n"
        "1. 'swimmer_badges': floating human swimmer + 2-3 circular cream badges popping above (fields: badges: subset of ['no_shell','low_speed','warning','sonar','brain'])\n"
        "2. 'scale_diagram': dashed measurement rulers comparing a giant marine animal vs a school bus (fields: giant ['whale'|'orca'|'shark'|'squid'], top_label, bottom_label)\n"
        "3. 'prey_grid': 2x5 torn-paper grid of 9 ocean prey + 1 highlighted cream human card (fields: highlight_label)\n"
        "4. 'visual_equation': orca facing human ≈ seal visual math (fields: symbol ['≈'|'>'|'≠'])\n"
        "5. 'ocean_surface': split-horizon paper ocean (fields: headline [short 2-4 words in narration language])\n"
        "2. 'deep_water': deep teal water + sunbeams + swimming animal + torn-paper keyword tag (fields: creature ['orca'|'shark'|'whale'|'squid'|'diver'], tag [2-3 words in narration language])\n"
        "3. 'underwater_cliff': textured paper underwater cliff + swaying kelp + swimming predator (fields: creature ['orca'|'shark'|'squid'], tag [2-3 words in narration language])\n"
        "4. 'roadmap': 5 numbered paper cards + wide banner (fields: active_index [1..5], banner [e.g. 'Raison 1 • ...' in narration language], cards [5 short 2-word labels in narration language])\n"
        "5. 'medallions': 3-4 round cream paper icon badges (fields: items: [{icon: 'lock'|'pod'|'fish'|'no_fish'|'brain'|'sonar'|'warning', label: str}])\n"
        "6. 'timeline': jagged horizontal paper timeline across sky (fields: start_year, end_year, highlight_year, label [in narration language])\n"
        "7. 'photo_frame': torn-paper photo/map frame over ocean (fields: query [short English stock query], caption [in narration language], sticker [''|'shark_ban'|'warning'|'sonar'|'skull'], tilt_deg [-2.5..2.5])\n"
        "8. 'depth_meter': animated ocean depth ruler (fields: start_depth_m, end_depth_m, label, subtitle [in narration language])\n"
        "9. 'comparison': animated stat bars (fields: title, items: [{label, value, display, color}])\n"
        "10. 'title_card': paper chapter card (fields: title, subtitle [in narration language])\n\n"
        "Return ONLY JSON: {\"scenes\": [{\"id\": str, \"template\": str, ...}]}. Do NOT omit any beat id.\n\n"
        f"Beats:\n{json.dumps(payload_list, ensure_ascii=False, indent=2)}"
    )

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "openai/gpt-oss-120b",
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.45,
        },
        timeout=90,
    )
    resp.raise_for_status()
    raw = (resp.json()["choices"][0]["message"]["content"] or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL)
    parsed = json.loads(raw).get("scenes") or []
    by_id = {s.get("id"): s for s in parsed if isinstance(s, dict) and s.get("id")}

    results: list[dict[str, Any]] = []
    for bid, text in beats_chunk:
        sc = by_id.get(bid, {"id": bid, "template": "deep_water", "creature": "orca", "tag": ""})
        sc["id"] = bid
        sc["narration"] = text
        if sc.get("template") not in _VALID_TEMPLATES:
            sc["template"] = "deep_water"
        results.append(sc)
    return results


def plan_paper_video(
    script_path: Path,
    out_yaml: Path,
    root_dir: Path,
    title: str | None = None,
    language: str = "French",
) -> Path:
    """Split script into 4-7s beats and plan varied Oceanverse paper-cutout scenes in chunks."""
    load_dotenv(root_dir / ".env")
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in .env")

    script_text = script_path.read_text(encoding="utf-8").strip()
    beat_texts = _split_script_into_beats(script_text, target_words=16)
    numbered = [(f"s{i + 1:03d}", t) for i, t in enumerate(beat_texts)]

    # Plan in chunks of 18 beats so even a 4,000-word (25-min) script plans cleanly
    all_scenes: list[dict[str, Any]] = []
    chunk_size = 18
    for start in range(0, len(numbered), chunk_size):
        chunk = numbered[start : start + chunk_size]
        print(f"  Planning visual beats {start + 1}-{start + len(chunk)} of {len(numbered)}...", flush=True)
        all_scenes.extend(_plan_chunk_with_groq(api_key, chunk, language=language))

    # Enforce strict anti-repeat rule for fixed templates (dynamic_scene is unique per beat)
    fallback_cycle = ["deep_water", "photo_frame", "underwater_cliff", "medallions", "ocean_surface"]
    for i in range(1, len(all_scenes)):
        cur_t = all_scenes[i].get("template")
        if cur_t != "dynamic_scene" and cur_t == all_scenes[i - 1].get("template"):
            alt = fallback_cycle[i % len(fallback_cycle)]
            if alt == all_scenes[i - 1].get("template"):
                alt = fallback_cycle[(i + 1) % len(fallback_cycle)]
            all_scenes[i]["template"] = alt
            if alt == "deep_water":
                all_scenes[i].setdefault("creature", "orca")
            elif alt == "underwater_cliff":
                all_scenes[i].setdefault("creature", "shark")
            elif alt == "photo_frame":
                all_scenes[i].setdefault("query", "deep ocean marine wildlife underwater")

    doc = {
        "title": title or script_path.parent.name,
        "language": language,
        "scenes": all_scenes,
    }
    out_yaml.parent.mkdir(parents=True, exist_ok=True)
    out_yaml.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )
    return out_yaml
