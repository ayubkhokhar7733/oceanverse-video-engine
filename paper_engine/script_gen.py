from __future__ import annotations

import json
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv


def _groq_chat(api_key: str, prompt: str, json_mode: bool = False, temperature: float = 0.7) -> str:
    body: dict = {
        "model": "openai/gpt-oss-120b",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=body,
        timeout=90,
    )
    resp.raise_for_status()
    return (resp.json()["choices"][0]["message"]["content"] or "").strip()


def generate_script_with_groq(
    topic: str,
    duration_min: float,
    out_path: Path,
    root_dir: Path,
    language: str = "French",
    tone: str = "suspenseful documentary",
) -> Path:
    """Generate an original Oceanverse-style documentary script calibrated to target duration.

    For videos > 3 minutes, generates a multi-chapter outline first and writes each chapter
    separately (~450-550 words/chapter) so 10-27 minute videos hit their true word count.
    """
    load_dotenv(root_dir / ".env")
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in environment or .env")

    target_words = max(80, int(round(duration_min * 145)))

    # Short scripts (<= 3 min): single focused call
    if duration_min <= 3.0:
        prompt = (
            f"Write an original, high-retention {language} YouTube documentary script about: {topic}.\n"
            f"Tone: {tone}. Target length: strictly around {target_words} words (~{duration_min:.1f} minutes).\n"
            "Rules:\n"
            "- Open immediately with a vivid second-person cold open (e.g., 'Vous venez de tomber...' / 'You just fell...'). Zero intro fluff.\n"
            "- Short, punchy spoken sentences with concrete numbers, depths, sizes, and real marine science.\n"
            "- Plain spoken narration paragraphs ONLY (no markdown headers, no stage directions, no timestamps).\n"
            "- End with a memorable closing thought."
        )
        text = _groq_chat(api_key, prompt, temperature=0.7)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        return out_path

    # Long-form scripts (> 3 min): Outline -> Multi-chapter generation
    num_chapters = max(3, min(10, int(round(target_words / 460))))
    words_per_chapter = max(300, target_words // num_chapters)

    outline_prompt = (
        f"Create a {num_chapters}-part documentary outline in {language} for a {duration_min:.0f}-minute YouTube video about: {topic}.\n"
        "Follow the proven deep-ocean explainer structure: Part 1 = cold 2nd-person hook & premise, "
        "middle parts = escalating scientific reasons / real-world case studies / surprising twists, "
        "final part = unsettling or philosophical conclusion.\n"
        "Return ONLY JSON: {\"sections\": [{\"title\": str, \"focus\": str}]}."
    )
    raw_outline = _groq_chat(api_key, outline_prompt, json_mode=True, temperature=0.5)
    raw_outline = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_outline, flags=re.DOTALL)
    sections = (json.loads(raw_outline).get("sections") or [])[:num_chapters]
    if not sections:
        sections = [{"title": f"Partie {i + 1}", "focus": topic} for i in range(num_chapters)]

    full_parts: list[str] = []
    for idx, sec in enumerate(sections):
        sec_title = sec.get("title", f"Part {idx + 1}")
        sec_focus = sec.get("focus", topic)
        is_first = idx == 0
        is_last = idx == len(sections) - 1
        print(f"  Generating script section {idx + 1}/{len(sections)}: {sec_title} (~{words_per_chapter} words)...", flush=True)

        sec_prompt = (
            f"Write Section {idx + 1} of {len(sections)} in {language} for a documentary about: {topic}.\n"
            f"Section title: {sec_title}\nSection focus: {sec_focus}\n"
            f"Target length for THIS section: approximately {words_per_chapter} words.\n"
            f"Tone: {tone}, conversational yet scientific, dry wit, short spoken sentences.\n"
            + ("Open cold in second person with immediate tension.\n" if is_first else "Continue smoothly from the previous section without re-introducing the video.\n")
            + ("Close with a memorable final thought.\n" if is_last else "End with a smooth hook leading into the next section.\n")
            + "Output plain spoken narration paragraphs ONLY. No markdown headers, no bullet points, no stage directions."
        )
        part_text = _groq_chat(api_key, sec_prompt, temperature=0.7)
        full_parts.append(part_text.strip())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n".join(full_parts) + "\n", encoding="utf-8")
    return out_path
