from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .schema import ChannelConfig, SupplyMetric, ThumbnailSpec

# Font candidates on Windows / Linux / macOS
_BOLD_FONT_CANDIDATES = [
    "C:/Windows/Fonts/impact.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

_SANS_BOLD_CANDIDATES = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

_SANS_REG_CANDIDATES = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def render_day_card(
    day_label: str,
    out_path: Path,
    subtitle: str = "",
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Render a Beanie-Survives-style solid black DAY transition card."""
    img = Image.new("RGB", (width, height), (11, 11, 13))
    draw = ImageDraw.Draw(img)

    title_font = _load_font(_SANS_BOLD_CANDIDATES, int(height * 0.115))
    sub_font = _load_font(_SANS_REG_CANDIDATES, int(height * 0.042))

    label = day_label.upper().strip() or "DAY 1"
    tb = draw.textbbox((0, 0), label, font=title_font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    center_y = height // 2 - (int(height * 0.03) if subtitle else 0)
    draw.text(
        ((width - tw) // 2, center_y - th // 2),
        label,
        font=title_font,
        fill=(245, 240, 230),
    )

    if subtitle:
        sub_text = subtitle.upper().strip()
        sb = draw.textbbox((0, 0), sub_text, font=sub_font)
        sw = sb[2] - sb[0]
        draw.text(
            ((width - sw) // 2, center_y + th // 2 + int(height * 0.035)),
            sub_text,
            font=sub_font,
            fill=(155, 150, 142),
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def _draw_supply_icon(
    draw: ImageDraw.ImageDraw,
    icon_type: str,
    x: int,
    y: int,
    size: int,
    active: bool,
) -> None:
    """Draw crisp hand-inked comic-style supply icons that fade when depleted."""
    outline = (35, 34, 32) if active else (190, 185, 175)
    stroke = max(3, size // 16)

    if icon_type == "water":
        fill = (62, 148, 214) if active else (218, 214, 205)
        cap_fill = (35, 95, 150) if active else (196, 192, 184)
        # Jug body
        draw.rounded_rectangle(
            [x + size * 0.14, y + size * 0.24, x + size * 0.86, y + size * 0.94],
            radius=int(size * 0.14),
            fill=fill,
            outline=outline,
            width=stroke,
        )
        # Cap
        draw.rounded_rectangle(
            [x + size * 0.34, y + size * 0.08, x + size * 0.66, y + size * 0.26],
            radius=int(size * 0.05),
            fill=cap_fill,
            outline=outline,
            width=stroke,
        )
        # Handle cutout
        draw.rounded_rectangle(
            [x + size * 0.56, y + size * 0.36, x + size * 0.74, y + size * 0.62],
            radius=int(size * 0.06),
            fill=(245, 240, 230),
            outline=outline,
            width=max(2, stroke - 1),
        )
    elif icon_type == "food":
        fill = (224, 118, 52) if active else (218, 214, 205)
        band = (245, 226, 184) if active else (204, 200, 192)
        draw.rounded_rectangle(
            [x + size * 0.18, y + size * 0.16, x + size * 0.82, y + size * 0.92],
            radius=int(size * 0.10),
            fill=fill,
            outline=outline,
            width=stroke,
        )
        draw.rectangle(
            [x + size * 0.20, y + size * 0.38, x + size * 0.80, y + size * 0.70],
            fill=band,
            outline=outline,
            width=max(2, stroke - 1),
        )
    elif icon_type == "power":
        fill = (232, 186, 48) if active else (218, 214, 205)
        draw.rounded_rectangle(
            [x + size * 0.22, y + size * 0.20, x + size * 0.78, y + size * 0.92],
            radius=int(size * 0.08),
            fill=fill,
            outline=outline,
            width=stroke,
        )
        draw.rectangle(
            [x + size * 0.38, y + size * 0.08, x + size * 0.62, y + size * 0.20],
            fill=outline,
        )
    elif icon_type == "meds":
        fill = (212, 68, 62) if active else (218, 214, 205)
        draw.rounded_rectangle(
            [x + size * 0.12, y + size * 0.22, x + size * 0.88, y + size * 0.90],
            radius=int(size * 0.12),
            fill=fill,
            outline=outline,
            width=stroke,
        )
        cross_fill = (245, 240, 230) if active else (200, 195, 186)
        draw.rectangle(
            [x + size * 0.43, y + size * 0.36, x + size * 0.57, y + size * 0.76],
            fill=cross_fill,
        )
        draw.rectangle(
            [x + size * 0.30, y + size * 0.49, x + size * 0.70, y + size * 0.63],
            fill=cross_fill,
        )
    else:  # fuel / generic
        fill = (196, 78, 58) if active else (218, 214, 205)
        draw.rounded_rectangle(
            [x + size * 0.16, y + size * 0.20, x + size * 0.84, y + size * 0.92],
            radius=int(size * 0.10),
            fill=fill,
            outline=outline,
            width=stroke,
        )
        draw.line(
            [x + size * 0.26, y + size * 0.32, x + size * 0.74, y + size * 0.80],
            fill=outline,
            width=stroke,
        )
        draw.line(
            [x + size * 0.74, y + size * 0.32, x + size * 0.26, y + size * 0.80],
            fill=outline,
            width=stroke,
        )


def render_supply_card(
    title: str,
    supplies: list[SupplyMetric],
    out_path: Path,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Render a Beanie-Survives-style warm-cream SUPPLIES HUD infographic card."""
    bg = (245, 240, 230)  # #F5F0E6
    ink = (30, 29, 27)
    muted = (118, 114, 106)
    divider = (212, 205, 192)

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)

    margin_x = int(width * 0.12)
    margin_top = int(height * 0.11)
    content_w = width - 2 * margin_x

    title_font = _load_font(_SANS_BOLD_CANDIDATES, int(height * 0.062))
    label_font = _load_font(_SANS_REG_CANDIDATES, int(height * 0.044))
    val_font = _load_font(_SANS_BOLD_CANDIDATES, int(height * 0.048))

    header_text = (title or "SUPPLIES").upper()
    draw.text((margin_x, margin_top), header_text, font=title_font, fill=ink)

    line_y = margin_top + int(height * 0.095)
    draw.line([(margin_x, line_y), (width - margin_x, line_y)], fill=divider, width=4)

    rows = supplies or []
    available_h = height - line_y - int(height * 0.12)
    row_h = max(160, min(280, available_h // max(1, len(rows))))
    cur_y = line_y + int(height * 0.055)

    for item in rows:
        # Left label
        draw.text((margin_x, cur_y), item.label, font=label_font, fill=muted)
        # Right value
        vb = draw.textbbox((0, 0), item.value, font=val_font)
        vw = vb[2] - vb[0]
        draw.text((width - margin_x - vw, cur_y - 4), item.value, font=val_font, fill=ink)

        # Icon row
        total = max(1, min(20, item.total_icons))
        remaining = max(0, min(total, item.remaining_icons))
        gap = 16
        icon_size = min(84, (content_w - gap * (total - 1)) // total)
        icon_y = cur_y + int(height * 0.065)

        for idx in range(total):
            ix = margin_x + idx * (icon_size + gap)
            _draw_supply_icon(draw, item.icon, ix, icon_y, icon_size, active=(idx < remaining))

        cur_y += row_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def ensure_watermark(cfg: ChannelConfig, root_dir: Path) -> Path:
    """Create a clean circular channel watermark PNG if one does not exist yet."""
    wm_path = root_dir / cfg.watermark_path
    if wm_path.exists():
        return wm_path

    wm_path.parent.mkdir(parents=True, exist_ok=True)
    size = 128
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    rgb = _hex_to_rgb(cfg.watermark_color)
    draw.ellipse(
        [6, 6, size - 6, size - 6],
        fill=(*rgb, 225),
        outline=(20, 20, 22, 240),
        width=6,
    )
    font = _load_font(_SANS_BOLD_CANDIDATES, 48)
    label = (cfg.watermark_label or "SC")[:3].upper()
    tb = draw.textbbox((0, 0), label, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text(
        ((size - tw) // 2, (size - th) // 2 - 4),
        label,
        font=font,
        fill=(250, 250, 248, 245),
    )
    img.save(wm_path, "PNG")
    return wm_path


def apply_watermark(frame_path: Path, watermark_path: Path, out_path: Path) -> Path:
    """Composite the circular watermark onto the bottom-right corner of a 16:9 frame."""
    base = Image.open(frame_path).convert("RGBA")
    wm = Image.open(watermark_path).convert("RGBA")
    wm_size = max(64, int(base.height * 0.085))
    wm = wm.resize((wm_size, wm_size), Image.Resampling.LANCZOS)
    pad = int(base.height * 0.032)
    base.alpha_composite(wm, (base.width - wm_size - pad, base.height - wm_size - pad))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(out_path, "PNG")
    return out_path


def render_placeholder_panel(
    beat_id: str,
    chapter_title: str,
    prompt: str,
    narration: str,
    characters: list[str],
    out_path: Path,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Render a clean comic-framed storyboard panel when AI art is not yet generated."""
    img = Image.new("RGB", (width, height), (229, 225, 216))
    draw = ImageDraw.Draw(img)

    # Subtle comic frame border
    pad = 42
    draw.rectangle(
        [pad, pad, width - pad, height - pad],
        fill=(238, 234, 225),
        outline=(28, 28, 30),
        width=8,
    )

    # Header bar
    draw.rectangle(
        [pad, pad, width - pad, pad + 90],
        fill=(32, 34, 38),
    )

    hdr_font = _load_font(_SANS_BOLD_CANDIDATES, 36)
    body_font = _load_font(_SANS_BOLD_CANDIDATES, 40)
    sub_font = _load_font(_SANS_REG_CANDIDATES, 32)

    cast_str = ", ".join(characters) if characters else "Environment"
    draw.text(
        (pad + 32, pad + 22),
        f"{beat_id.upper()}  |  {chapter_title.upper()}  |  CAST: {cast_str.upper()}",
        font=hdr_font,
        fill=(245, 240, 230),
    )

    # Visual prompt description
    prompt_lines = textwrap.wrap(prompt or "(No visual prompt specified)", width=54)[:7]
    y = pad + 150
    draw.text((pad + 56, y), "SCENE PANEL:", font=sub_font, fill=(145, 58, 42))
    y += 52
    for line in prompt_lines:
        draw.text((pad + 56, y), line, font=body_font, fill=(28, 28, 30))
        y += 54

    # Narration excerpt at bottom
    if narration:
        narr_lines = textwrap.wrap(f'"{narration}"', width=68)[:4]
        ny = height - pad - 54 * len(narr_lines) - 48
        draw.line([(pad + 56, ny - 24), (width - pad - 56, ny - 24)], fill=(185, 179, 168), width=3)
        for line in narr_lines:
            draw.text((pad + 56, ny), line, font=sub_font, fill=(85, 82, 76))
            ny += 46

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def render_thumbnail(
    spec: ThumbnailSpec,
    bg_path: Path,
    out_path: Path,
    width: int = 1280,
    height: int = 720,
) -> Path:
    """Render a Beanie-Survives-style YouTube thumbnail (heavy white headline + colored badge)."""
    img = Image.open(bg_path).convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)

    # Smooth top-left readability vignette (fades both horizontally and vertically)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    max_x = int(width * 0.68)
    max_y = int(height * 0.72)
    step = 4
    for y in range(0, max_y, step):
        fy = 1.0 - (y / max_y)
        for x in range(0, max_x, step):
            fx = 1.0 - (x / max_x)
            alpha = int(175 * (fx * fy))
            if alpha > 0:
                odraw.rectangle([x, y, x + step, y + step], fill=(10, 12, 16, alpha))
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    headline_font = _load_font(_BOLD_FONT_CANDIDATES, 122)
    badge_font = _load_font(_SANS_BOLD_CANDIDATES, 54)

    # Headline (top-left, max 2 lines)
    lines = textwrap.wrap(spec.headline.upper(), width=12)[:2]
    x0, y0 = 54, 42
    for line in lines:
        # Drop shadow
        draw.text((x0 + 8, y0 + 8), line, font=headline_font, fill=(0, 0, 0, 220))
        # Thick black outline + white fill
        draw.text(
            (x0, y0),
            line,
            font=headline_font,
            fill=(255, 255, 255, 255),
            stroke_width=10,
            stroke_fill=(15, 15, 18, 255),
        )
        y0 += 126

    # Colored badge directly beneath headline
    if spec.badge_text:
        badge_str = spec.badge_text.upper()
        bb = draw.textbbox((0, 0), badge_str, font=badge_font)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        pad_x, pad_y = 28, 16
        bx0, by0 = x0, y0 + 14
        bx1, by1 = bx0 + bw + 2 * pad_x, by0 + bh + 2 * pad_y
        badge_rgb = _hex_to_rgb(spec.badge_color or "#D93829")
        draw.rounded_rectangle(
            [bx0 + 6, by0 + 6, bx1 + 6, by1 + 6],
            radius=12,
            fill=(0, 0, 0, 180),
        )
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=12,
            fill=(*badge_rgb, 255),
            outline=(18, 18, 20, 255),
            width=5,
        )
        draw.text(
            (bx0 + pad_x - bb[0], by0 + pad_y - bb[1]),
            badge_str,
            font=badge_font,
            fill=(255, 255, 255, 255),
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "PNG")
    return out_path
