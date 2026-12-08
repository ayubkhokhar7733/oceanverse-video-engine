from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv


def generate_script_with_groq(
    topic: str,
    duration_min: float,
    out_path: Path,
    root_dir: Path,
    language: str = "English",
    tone: str = "suspenseful documentary",
) -> Path:
    """Generate an original Oceanverse-style documentary script calibrated to target length."""
    load_dotenv(root_dir / ".env")
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in environment or .env")

    target_words = max(60, int(round(duration_min * 145)))
    prompt = (
        f"Write an original, high-retention {language} YouTube documentary script about: {topic}.\n"
        f"Tone: {tone}. Target length: approximately {target_words} words (~{duration_min:.1f} minutes).\n"
        "Rules:\n"
        "- Open immediately with a vivid second-person hook ('Imagine...' or 'You...'). No 'Hey guys' or intro fluff.\n"
        "- Use short, punchy, spoken sentences with real scientific facts, depths, sizes, or numbers.\n"
        "- Write plain spoken narration paragraphs only—no stage directions, no timestamps, no markdown headers.\n"
        "- End on a memorable, thought-provoking closing line (no 'like and subscribe')."
    )

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "openai/gpt-oss-120b",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
        },
        timeout=90,
    )
    resp.raise_for_status()
    script_text = (resp.json()["choices"][0]["message"]["content"] or "").strip()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(script_text + "\n", encoding="utf-8")
    return out_path
