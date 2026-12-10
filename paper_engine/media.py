from __future__ import annotations

import base64
import hashlib
import os
from pathlib import Path

import requests
from PIL import Image

_HEADERS = {"User-Agent": "PaperCutoutVideoEngine/1.0 (local documentary renderer)"}


def _save_clean_jpeg(raw_bytes: bytes, out_path: Path, max_w: int = 1600) -> Path:
    from io import BytesIO

    img = Image.open(BytesIO(raw_bytes)).convert("RGB")
    if img.width > max_w:
        ratio = max_w / img.width
        img = img.resize((max_w, int(img.height * ratio)), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=92)
    return out_path


def _fetch_pexels(query: str, out_path: Path) -> Path | None:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    resp = requests.get(
        "https://api.pexels.com/v1/search",
        headers={"Authorization": key, **_HEADERS},
        params={"query": query, "orientation": "landscape", "per_page": 5},
        timeout=20,
    )
    if not resp.ok:
        return None
    photos = resp.json().get("photos") or []
    for p in photos:
        url = (p.get("src") or {}).get("large2x") or (p.get("src") or {}).get("large")
        if url:
            img_r = requests.get(url, headers=_HEADERS, timeout=30)
            if img_r.ok and len(img_r.content) > 8000:
                return _save_clean_jpeg(img_r.content, out_path)
    return None


def _fetch_pixabay(query: str, out_path: Path) -> Path | None:
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    resp = requests.get(
        "https://pixabay.com/api/",
        headers=_HEADERS,
        params={
            "key": key,
            "q": query,
            "image_type": "photo",
            "orientation": "horizontal",
            "safesearch": "true",
            "per_page": 5,
        },
        timeout=20,
    )
    if not resp.ok:
        return None
    hits = resp.json().get("hits") or []
    for h in hits:
        url = h.get("largeImageURL") or h.get("webformatURL")
        if url:
            img_r = requests.get(url, headers=_HEADERS, timeout=30)
            if img_r.ok and len(img_r.content) > 8000:
                return _save_clean_jpeg(img_r.content, out_path)
    return None


def _fetch_wikimedia(query: str, out_path: Path) -> Path | None:
    """Free, zero-API-key high-res stock photo search via Wikimedia Commons."""
    resp = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        headers=_HEADERS,
        params={
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrnamespace": 6,
            "gsrlimit": 10,
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": 1400,
            "format": "json",
        },
        timeout=20,
    )
    if not resp.ok:
        return None

    pages = (resp.json().get("query") or {}).get("pages") or {}
    candidates: list[tuple[int, str]] = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = (info.get("mime") or "").lower()
        w = int(info.get("width") or 0)
        h = int(info.get("height") or 0)
        url = info.get("thumburl") or info.get("url")
        if mime in ("image/jpeg", "image/png") and w >= 600 and h >= 400 and url:
            # Prefer landscape images
            score = (2000 if w >= h else 0) + min(w, 2000)
            candidates.append((score, url))

    candidates.sort(reverse=True)
    for _, url in candidates[:4]:
        try:
            img_r = requests.get(url, headers=_HEADERS, timeout=30)
            if img_r.ok and len(img_r.content) > 8000:
                return _save_clean_jpeg(img_r.content, out_path)
        except Exception:
            continue
    return None


def _fetch_cloudflare_ai(prompt: str, out_path: Path) -> Path | None:
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account_id:
        return None
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"prompt": prompt, "steps": 4},
        timeout=90,
    )
    if not resp.ok:
        return None
    ctype = resp.headers.get("content-type", "")
    if ctype.startswith("image/"):
        raw = resp.content
    else:
        b64 = (resp.json().get("result") or {}).get("image")
        if not b64:
            return None
        raw = base64.b64decode(b64)
    return _save_clean_jpeg(raw, out_path)


def fetch_scene_media(
    query: str,
    cache_dir: Path,
    source: str = "auto",
    local_image: str = "",
    episode_dir: Path | None = None,
) -> Path | None:
    """Resolve a scene photo: local file -> Pexels -> Pixabay -> Wikimedia -> Cloudflare AI."""
    if local_image:
        cands = [Path(local_image)]
        if episode_dir:
            cands.insert(0, episode_dir / local_image)
        for c in cands:
            if c.exists():
                return c

    if not query:
        return None

    key = hashlib.sha256(f"{source}|{query}".encode("utf-8")).hexdigest()[:14]
    out_path = cache_dir / f"{key}.jpg"
    if out_path.exists() and out_path.stat().st_size > 5000:
        return out_path

    src = source.lower()
    if src == "cloudflare":
        return _fetch_cloudflare_ai(query, out_path)
    if src == "pexels":
        return _fetch_pexels(query, out_path) or _fetch_wikimedia(query, out_path)
    if src == "pixabay":
        return _fetch_pixabay(query, out_path) or _fetch_wikimedia(query, out_path)
    if src == "wikimedia":
        return _fetch_wikimedia(query, out_path)

    # Auto cascade: Pexels -> Pixabay -> Cloudflare Flux AI (clean ocean art, no random Wikimedia paintings)
    for fn in (_fetch_pexels, _fetch_pixabay, _fetch_cloudflare_ai, _fetch_wikimedia):
        try:
            res = fn(query, out_path)
            if res:
                return res
        except Exception:
            continue
    return None
