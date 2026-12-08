from __future__ import annotations

import json
import os
import re
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv


def plan_paper_video(script_path: Path, out_yaml: Path, root_dir: Path, title: str | None = None) -> Path:
    """Use Groq (openai/gpt-oss-120b) to convert a raw documentary script into paper-cutout scenes."""
    load_dotenv(root_dir / ".env")
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in .env")

    script_text = script_path.read_text(encoding="utf-8").strip()
    prompt = (
        "You are a documentary motion-graphics director for a paper-cutout ocean/science YouTube channel.\n"
        "Split the script below into 5-8 second visual scenes. For each scene choose one template:\n"
        "- 'ocean_surface': animated paper sky/sun/waves (fields: headline)\n"
        "- 'photo_frame': torn-paper photo frame over ocean backdrop (fields: query [short English stock photo query], caption, sticker ['' | 'shark_ban' | 'warning' | 'sonar' | 'skull'], tilt_deg [-2.5..2.5])\n"
        "- 'depth_meter': animated ocean depth ruler (fields: start_depth_m, end_depth_m, label, subtitle)\n"
        "- 'comparison': animated horizontal stat bars (fields: title, items: [{label, value, display, color}])\n"
        "- 'title_card': paper chapter card (fields: title, subtitle)\n\n"
        "Return ONLY valid JSON: {\"title\": str, \"scenes\": [{\"id\": \"s001\", \"template\": ..., \"narration\": str, ...}]}.\n\n"
        f"Script:\n{script_text}"
    )

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "openai/gpt-oss-120b",
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
        },
        timeout=60,
    )
    resp.raise_for_status()
    raw = (resp.json()["choices"][0]["message"]["content"] or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL)
    doc = json.loads(raw)
    if title:
        doc["title"] = title

    out_yaml.parent.mkdir(parents=True, exist_ok=True)
    out_yaml.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )
    return out_yaml
