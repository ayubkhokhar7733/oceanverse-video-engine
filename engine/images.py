from __future__ import annotations

import base64
import hashlib
import mimetypes
import os
from pathlib import Path

from PIL import Image

from .cards import render_placeholder_panel
from .schema import BeatSpec, ChannelConfig


def _fit_to_canvas(src: Path, dst: Path, width: int, height: int) -> Path:
    """Center-crop and resize any image to exact 16:9 canvas dimensions."""
    img = Image.open(src).convert("RGB")
    target_ratio = width / height
    cur_ratio = img.width / img.height
    if cur_ratio > target_ratio:
        new_w = int(img.height * target_ratio)
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    elif cur_ratio < target_ratio:
        new_h = int(img.width / target_ratio)
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))
    img = img.resize((width, height), Image.Resampling.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst, "PNG")
    return dst


def build_panel_prompt(beat: BeatSpec, cfg: ChannelConfig) -> str:
    parts = [cfg.base_prompt, cfg.character_style]
    if beat.characters:
        char_lines = []
        for cid in beat.characters:
            c = cfg.characters.get(cid)
            if c:
                char_lines.append(f"- {c.name}: {c.description}")
        if char_lines:
            parts.append("Characters in this panel:\n" + "\n".join(char_lines))
    parts.append(f"Scene: {beat.prompt or beat.narration}")
    return "\n\n".join(p for p in parts if p)


def _collect_reference_images(
    beat: BeatSpec,
    cfg: ChannelConfig,
    root_dir: Path,
    episode_dir: Path,
) -> list[Path]:
    refs: list[Path] = []
    for cid in beat.characters:
        c = cfg.characters.get(cid)
        if c and c.reference_image:
            p = root_dir / c.reference_image
            if p.exists():
                refs.append(p)
    if beat.room_ref:
        for candidate in [episode_dir / beat.room_ref, root_dir / beat.room_ref]:
            if candidate.exists():
                refs.append(candidate)
                break
    return refs[:6]


def _generate_with_gemini(
    prompt: str,
    ref_images: list[Path],
    out_path: Path,
    cfg: ChannelConfig,
) -> Path:
    from google import genai

    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")

    model = cfg.image_config.get("gemini_model", "gemini-nano-banana-2.1")
    aspect_ratio = cfg.image_config.get("aspect_ratio", "16:9")
    image_size = cfg.image_config.get("image_size", "1K")

    client = genai.Client()

    if ref_images:
        contents: list[dict[str, str]] = [
            {
                "type": "text",
                "text": (
                    "Match the exact character designs, line weight, and room geometry from the attached reference images.\n\n"
                    + prompt
                ),
            }
        ]
        for ref in ref_images:
            mime = mimetypes.guess_type(ref)[0] or "image/png"
            contents.append(
                {
                    "type": "image",
                    "data": base64.b64encode(ref.read_bytes()).decode("utf-8"),
                    "mime_type": mime,
                }
            )
        inp = contents
    else:
        inp = prompt

    interaction = client.interactions.create(
        model=model,
        input=inp,
        response_format={
            "type": "image",
            "aspect_ratio": aspect_ratio,
            "image_size": image_size,
        },
    )

    if not interaction.output_image or not interaction.output_image.data:
        raise RuntimeError("Gemini image generation returned no image data.")

    tmp_path = out_path.with_suffix(".raw.png")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.write_bytes(base64.b64decode(interaction.output_image.data))
    _fit_to_canvas(tmp_path, out_path, cfg.width, cfg.height)
    tmp_path.unlink(missing_ok=True)
    return out_path


def _generate_with_cloudflare(
    prompt: str,
    seed: int,
    out_path: Path,
    cfg: ChannelConfig,
) -> Path:
    import requests

    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account_id:
        raise RuntimeError("CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID must be set in .env")

    model = cfg.image_config.get("cloudflare_model", "@cf/black-forest-labs/flux-1-schnell")
    steps = int(cfg.image_config.get("cloudflare_steps", 6))
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"

    payload: dict[str, object] = {
        "prompt": " ".join(prompt.split())[:1800],
        "steps": steps,
    }
    if "flux" not in model.lower():
        payload["width"] = 1280
        payload["height"] = 720
        payload["seed"] = seed

    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=payload,
        timeout=90,
    )
    if not resp.ok:
        raise RuntimeError(f"Cloudflare Workers AI error ({resp.status_code}): {resp.text[:300]}")

    ctype = resp.headers.get("content-type", "")
    if ctype.startswith("image/"):
        img_bytes = resp.content
    else:
        data = resp.json()
        b64 = (data.get("result") or {}).get("image")
        if not b64:
            raise RuntimeError(f"Cloudflare Workers AI returned no image: {str(data)[:300]}")
        img_bytes = base64.b64decode(b64)

    tmp_path = out_path.with_suffix(".raw.img")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.write_bytes(img_bytes)
    _fit_to_canvas(tmp_path, out_path, cfg.width, cfg.height)
    tmp_path.unlink(missing_ok=True)
    return out_path


def _generate_with_pollinations(
    prompt: str,
    seed: int,
    out_path: Path,
    cfg: ChannelConfig,
) -> Path:
    import time
    from urllib.parse import quote
    import requests

    model = cfg.image_config.get("pollinations_model", "flux")
    compact = " ".join(prompt.split())[:850]
    url = (
        f"https://image.pollinations.ai/prompt/{quote(compact, safe='')}"
        f"?width=1280&height=720&nologo=true&model={quote(model)}&seed={seed}"
    )

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.get(url, timeout=90)
            if resp.ok and resp.headers.get("content-type", "").startswith("image/") and len(resp.content) > 5000:
                tmp_path = out_path.with_suffix(".raw.img")
                tmp_path.parent.mkdir(parents=True, exist_ok=True)
                tmp_path.write_bytes(resp.content)
                _fit_to_canvas(tmp_path, out_path, cfg.width, cfg.height)
                tmp_path.unlink(missing_ok=True)
                return out_path
            last_err = RuntimeError(f"Pollinations HTTP {resp.status_code}")
        except Exception as exc:
            last_err = exc
        time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"Pollinations image generation failed: {last_err}")


def resolve_panel_image(
    beat: BeatSpec,
    chapter_title: str,
    out_path: Path,
    cfg: ChannelConfig,
    root_dir: Path,
    episode_dir: Path,
    provider_override: str | None = None,
) -> Path:
    """Resolve a 16:9 comic panel: explicit image -> panels/<id>.png -> AI provider -> storyboard placeholder."""
    # 1. Explicit image path on beat
    if beat.image:
        for cand in [episode_dir / beat.image, root_dir / beat.image, Path(beat.image)]:
            if cand.exists():
                return _fit_to_canvas(cand, out_path, cfg.width, cfg.height)

    # 2. Convention path: episodes/<ep>/panels/<beat.id>.png
    local_panel = episode_dir / "panels" / f"{beat.id}.png"
    if local_panel.exists():
        return _fit_to_canvas(local_panel, out_path, cfg.width, cfg.height)

    provider = (provider_override or cfg.image_config.get("provider", "manual")).lower()
    full_prompt = build_panel_prompt(beat, cfg)
    cache_key = hashlib.sha256(f"{provider}|{full_prompt}".encode("utf-8")).hexdigest()[:16]
    hash_file = out_path.with_suffix(".hash")

    if out_path.exists() and hash_file.exists() and hash_file.read_text(encoding="utf-8").strip() == cache_key:
        return out_path

    if provider == "gemini":
        refs = _collect_reference_images(beat, cfg, root_dir, episode_dir)
        _generate_with_gemini(full_prompt, refs, out_path, cfg)
    elif provider == "cloudflare":
        seed = int(cache_key[:8], 16) % 1_000_000
        _generate_with_cloudflare(full_prompt, seed, out_path, cfg)
    elif provider == "pollinations":
        seed = int(cache_key[:8], 16) % 1_000_000
        _generate_with_pollinations(full_prompt, seed, out_path, cfg)
    else:
        render_placeholder_panel(
            beat_id=beat.id,
            chapter_title=chapter_title,
            prompt=beat.prompt or beat.narration,
            narration=beat.narration,
            characters=beat.characters,
            out_path=out_path,
            width=cfg.width,
            height=cfg.height,
        )

    hash_file.write_text(cache_key, encoding="utf-8")
    return out_path
