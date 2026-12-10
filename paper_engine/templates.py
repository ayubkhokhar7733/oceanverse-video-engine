from __future__ import annotations

import base64
import html
import json
from pathlib import Path
from typing import Any

_STICKERS: dict[str, str] = {
    "shark_ban": """
      <svg viewBox="0 0 180 120" width="200" height="134">
        <path d="M22,68 C48,46 88,42 128,54 L154,36 L146,62 L162,78 L132,74 C96,86 52,84 22,68 Z" fill="#6E7C85" stroke="#222" stroke-width="3"/>
        <path d="M74,47 L92,20 L102,49 Z" fill="#6E7C85" stroke="#222" stroke-width="3"/>
        <circle cx="44" cy="63" r="3.5" fill="#111"/>
        <line x1="34" y1="16" x2="146" y2="104" stroke="#E04332" stroke-width="11" stroke-linecap="round"/>
      </svg>
    """,
    "warning": """
      <svg viewBox="0 0 140 140" width="150" height="150">
        <polygon points="70,14 128,120 12,120" fill="#F2B830" stroke="#1E1E20" stroke-width="7" stroke-linejoin="round"/>
        <rect x="64" y="48" width="12" height="40" rx="5" fill="#1E1E20"/>
        <circle cx="70" cy="103" r="7" fill="#1E1E20"/>
      </svg>
    """,
    "sonar": """
      <svg viewBox="0 0 160 140" width="175" height="154">
        <circle cx="34" cy="70" r="14" fill="#1E3F5A"/>
        <path d="M58,42 A38,38 0 0,1 58,98" fill="none" stroke="#36C2E8" stroke-width="8" stroke-linecap="round"/>
        <path d="M78,26 A60,60 0 0,1 78,114" fill="none" stroke="#36C2E8" stroke-width="8" stroke-linecap="round" opacity="0.78"/>
        <path d="M98,12 A82,82 0 0,1 98,128" fill="none" stroke="#36C2E8" stroke-width="8" stroke-linecap="round" opacity="0.5"/>
      </svg>
    """,
    "skull": """
      <svg viewBox="0 0 140 140" width="145" height="145">
        <path d="M70,16 C38,16 22,38 22,64 C22,82 32,94 42,100 L42,118 L98,118 L98,100 C108,94 118,82 118,64 C118,38 102,16 70,16 Z" fill="#F4EFE6" stroke="#222" stroke-width="6"/>
        <circle cx="51" cy="66" r="12" fill="#222"/>
        <circle cx="89" cy="66" r="12" fill="#222"/>
        <polygon points="70,76 62,92 78,92" fill="#222"/>
        <line x1="56" y1="104" x2="56" y2="118" stroke="#222" stroke-width="5"/>
        <line x1="70" y1="104" x2="70" y2="118" stroke="#222" stroke-width="5"/>
        <line x1="84" y1="104" x2="84" y2="118" stroke="#222" stroke-width="5"/>
      </svg>
    """,
}


def _img_to_data_uri(img_path: Path | None) -> str:
    if not img_path or not img_path.exists():
        return ""
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    mime = "image/png" if img_path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


def _base_html(body: str, script: str, extra_css: str = "", overlays: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    font-family: 'Segoe UI', Arial, sans-serif;
    background: #082332;
  }}
  #stage {{
    position: relative;
    width: 1920px;
    height: 1080px;
    overflow: hidden;
  }}
  .paper-grain {{
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0.14;
    mix-blend-mode: overlay;
    background-image: radial-gradient(rgba(255,255,255,0.18) 1px, transparent 0),
                      radial-gradient(rgba(0,0,0,0.22) 1px, transparent 0);
    background-size: 18px 18px;
    background-position: 0 0, 9px 9px;
  }}
  .particle {{
    position: absolute;
    border-radius: 50%;
    background: rgba(210, 245, 255, 0.35);
    pointer-events: none;
  }}
  {extra_css}
</style>
</head>
<body>
<div id="stage">
  {body}
  <div class="paper-grain"></div>
  {overlays}
</div>
<script>
  function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, v)); }}
  function easeOutBack(x) {{
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  }}
  function easeOutCubic(x) {{ return 1 - Math.pow(1 - x, 3); }}
  {script}
</script>
</body>
</html>
"""


def _build_overlays_html(options: dict[str, Any] | None, narration: str = "") -> str:
    """Build optional Channel Logo, Auto Topic Logo, and standard bottom Subtitles HTML."""
    opts = options or {}
    parts: list[str] = []

    # 1. Channel Logo badge (top-left or top-right)
    if opts.get("channel_logo_enabled"):
        pos = "left:44px;" if opts.get("channel_logo_pos", "top-left") == "top-left" else "right:44px;"
        label = html.escape((opts.get("channel_logo_text") or "OCEANVERSE").upper()[:18])
        parts.append(f"""
        <div style="position:absolute;top:36px;{pos}z-index:40;display:flex;align-items:center;gap:14px;background:rgba(8,24,34,0.82);border:2px solid rgba(102,203,230,0.45);padding:10px 20px 10px 12px;border-radius:999px;box-shadow:0 10px 24px rgba(0,0,0,0.45);backdrop-filter:blur(6px);">
          <div style="width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,#1CA3B5,#0E5470);border:3px solid #F4EDE0;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:18px;color:#FFF;">{label[:2]}</div>
          <span style="color:#F5EFE4;font-size:22px;font-weight:900;letter-spacing:1.5px;">{label}</span>
        </div>
        """)

    # 2. Auto Topic Logo badge (top-right or top-left)
    if opts.get("topic_logo_enabled"):
        pos = "right:44px;" if opts.get("topic_logo_pos", "top-right") == "top-right" else "left:44px;"
        t_label = html.escape((opts.get("topic_logo_text") or "DEEP OCEAN").upper()[:22])
        parts.append(f"""
        <div style="position:absolute;top:36px;{pos}z-index:40;display:flex;align-items:center;gap:12px;background:rgba(224,67,50,0.92);border:2px solid #F5EFE4;padding:10px 22px;border-radius:12px;box-shadow:0 10px 24px rgba(0,0,0,0.45);">
          <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#FFF" stroke-width="2.5" stroke-linecap="round"><path d="M2 12c2-3 4-3 6 0s4 3 6 0 4-3 6 0"/><path d="M2 17c2-3 4-3 6 0s4 3 6 0 4-3 6 0"/></svg>
          <span style="color:#FFF;font-size:22px;font-weight:900;letter-spacing:1.6px;">{t_label}</span>
        </div>
        """)

    # 3. Standard bottom subtitles (clean 1-2 line translucent pill + bold white text)
    if opts.get("subtitles_enabled") and narration.strip():
        safe_sub = html.escape(narration.strip())
        parts.append(f"""
        <div style="position:absolute;left:180px;right:180px;bottom:42px;z-index:50;display:flex;justify-content:center;">
          <div style="background:rgba(6,12,18,0.84);color:#FFFFFF;font-size:34px;font-weight:800;line-height:1.28;text-align:center;padding:14px 28px;border-radius:14px;box-shadow:0 10px 26px rgba(0,0,0,0.55);text-shadow:0 2px 5px rgba(0,0,0,0.85);max-width:1480px;">
            {safe_sub}
          </div>
        </div>
        """)

    return "\n".join(parts)


def build_thumbnail_html(
    headline: str,
    highlight: str = "",
    topic_badge: str = "",
    photo_path: Path | None = None,
) -> str:
    """Render a high-CTR 1280x720 Oceanverse-style HTML/CSS YouTube thumbnail."""
    data_uri = _img_to_data_uri(photo_path)
    safe_hl = html.escape((headline or "THE DEEP OCEAN").upper())
    safe_hi = html.escape((highlight or "").upper())
    safe_badge = html.escape((topic_badge or "").upper())

    bg_layer = (
        f'<img src="{data_uri}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:contrast(1.12) saturate(1.18);" />'
        if data_uri
        else '<div style="position:absolute;inset:0;background:radial-gradient(circle at 70% 45%,#186A87 0%,#082536 65%,#020C14 100%);"></div>'
    )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Montserrat:wght@900&display=swap" rel="stylesheet" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; font-family: 'Anton', 'Montserrat', Impact, 'DejaVu Sans', sans-serif; font-weight: 900; background: #04131D; }}
</style>
</head>
<body>
<div style="position:relative;width:1280px;height:720px;overflow:hidden;">
  {bg_layer}
  <!-- Dramatic left-side dark gradient for instant text readability -->
  <div style="position:absolute;inset:0;background:linear-gradient(95deg,rgba(3,12,20,0.92) 0%,rgba(4,16,26,0.72) 48%,rgba(4,16,26,0.12) 100%);"></div>
  <!-- Subtle comic frame border -->
  <div style="position:absolute;inset:0;border:10px solid rgba(255,255,255,0.12);pointer-events:none;"></div>

  <div style="position:absolute;left:56px;top:64px;max-width:740px;z-index:10;">
    {f'<div style="display:inline-block;background:#E04332;color:#FFF;font-family:Segoe UI,Arial,sans-serif;font-size:30px;font-weight:900;letter-spacing:2px;padding:10px 24px;border-radius:10px;margin-bottom:24px;box-shadow:0 10px 24px rgba(0,0,0,0.55);border:3px solid #FFF;">{safe_badge}</div>' if safe_badge else ''}
    <div style="font-size:112px;line-height:0.98;color:#FFFFFF;letter-spacing:2px;text-shadow:0 8px 0 #000, 0 14px 32px rgba(0,0,0,0.85);-webkit-text-stroke:3px #000;">{safe_hl}</div>
    {f'<div style="margin-top:14px;font-size:96px;line-height:0.98;color:#FF3B2F;letter-spacing:2px;text-shadow:0 8px 0 #000, 0 14px 32px rgba(0,0,0,0.85);-webkit-text-stroke:3px #000;">{safe_hi}</div>' if safe_hi else ''}
  </div>
</div>
</body>
</html>
"""


_CREATURES: dict[str, str] = {
    "orca": """
      <svg viewBox="0 0 360 170" width="520" height="245">
        <path d="M24,96 C72,42 178,34 268,70 L328,36 L306,86 L340,124 L274,104 C202,138 92,136 24,96 Z" fill="#101820" stroke="#070B0F" stroke-width="4"/>
        <path d="M138,48 L178,4 L198,54 Z" fill="#101820"/>
        <ellipse cx="82" cy="78" rx="22" ry="11" fill="#F4EFE6" transform="rotate(-10 82 78)"/>
        <path d="M84,116 C135,126 196,120 238,100 C196,104 140,104 84,116 Z" fill="#F4EFE6"/>
        <ellipse cx="204" cy="64" rx="24" ry="8" fill="#B8C4CC" opacity="0.55"/>
      </svg>
    """,
    "shark": """
      <svg viewBox="0 0 360 170" width="500" height="236">
        <path d="M22,94 C78,52 176,48 266,76 L332,36 L306,88 L338,128 L268,104 C186,128 90,126 22,94 Z" fill="#637480" stroke="#222C33" stroke-width="4"/>
        <path d="M144,54 L182,12 L202,58 Z" fill="#637480"/>
        <path d="M36,98 C100,118 188,118 256,100 C194,104 114,104 36,98 Z" fill="#DCE3E8"/>
        <circle cx="62" cy="84" r="5" fill="#111"/>
      </svg>
    """,
    "whale": """
      <svg viewBox="0 0 400 180" width="560" height="252">
        <path d="M28,72 C28,44 76,36 168,42 C240,46 292,66 336,84 L384,54 L368,94 L390,132 L334,106 C268,132 146,136 62,122 C36,118 28,98 28,72 Z" fill="#283B4A" stroke="#121E26" stroke-width="4"/>
        <circle cx="96" cy="96" r="5" fill="#E6EEF2"/>
        <path d="M40,106 L140,114" stroke="#121E26" stroke-width="4"/>
      </svg>
    """,
    "squid": """
      <svg viewBox="0 0 360 170" width="480" height="226">
        <path d="M36,84 C74,42 152,38 206,66 L206,102 C152,130 74,126 36,84 Z" fill="#C94A38" stroke="#6B2016" stroke-width="4"/>
        <circle cx="192" cy="84" r="18" fill="#F5EFE4" stroke="#222" stroke-width="4"/>
        <circle cx="196" cy="84" r="8" fill="#111"/>
        <path d="M206,68 C252,50 296,54 342,40 M206,78 C258,74 304,70 350,74 M206,90 C258,96 302,106 346,100 M206,100 C250,120 296,124 338,134" fill="none" stroke="#C94A38" stroke-width="9" stroke-linecap="round"/>
      </svg>
    """,
    "diver": """
      <svg viewBox="0 0 260 140" width="340" height="184">
        <ellipse cx="140" cy="64" rx="54" ry="18" fill="#1E2832"/>
        <circle cx="196" cy="62" r="16" fill="#E8C2A0"/>
        <rect x="192" y="54" width="16" height="10" rx="3" fill="#46C4E6"/>
        <rect x="116" y="38" width="44" height="14" rx="6" fill="#F2B830"/>
        <path d="M88,62 L38,48 L44,64 L88,72 Z M88,70 L34,88 L42,102 L92,78 Z" fill="#1E2832"/>
      </svg>
    """,
}

_MEDALLION_ICONS: dict[str, str] = {
    "lock": '<svg viewBox="0 0 80 80" width="74" height="74"><rect x="20" y="36" width="40" height="32" rx="6" fill="#2A3F4D"/><path d="M28,36 V26 A12,12 0 0,1 52,26 V36" fill="none" stroke="#2A3F4D" stroke-width="7"/><circle cx="40" cy="52" r="5" fill="#F4EDE0"/></svg>',
    "pod": '<svg viewBox="0 0 80 80" width="74" height="74"><path d="M10,36 C26,22 48,22 68,36 C48,46 26,46 10,36 Z" fill="#14232E"/><path d="M18,56 C32,46 50,46 66,56 C50,64 32,64 18,56 Z" fill="#1E5D75"/></svg>',
    "fish": '<svg viewBox="0 0 80 80" width="74" height="74"><path d="M14,40 C28,22 48,22 60,40 L72,26 L70,54 L60,40 C48,58 28,58 14,40 Z" fill="#2A9BB0"/><circle cx="64" cy="18" r="8" fill="#2ECC71"/></svg>',
    "no_fish": '<svg viewBox="0 0 80 80" width="74" height="74"><path d="M14,40 C28,22 48,22 60,40 L72,26 L70,54 L60,40 C48,58 28,58 14,40 Z" fill="#6E7C85"/><line x1="16" y1="16" x2="64" y2="64" stroke="#E04332" stroke-width="8" stroke-linecap="round"/></svg>',
    "brain": '<svg viewBox="0 0 80 80" width="74" height="74"><circle cx="32" cy="36" r="18" fill="#E88B9C"/><circle cx="48" cy="36" r="18" fill="#E88B9C"/><circle cx="36" cy="50" r="14" fill="#E88B9C"/><circle cx="46" cy="50" r="14" fill="#E88B9C"/></svg>',
    "sonar": '<svg viewBox="0 0 80 80" width="74" height="74"><circle cx="22" cy="40" r="8" fill="#14232E"/><path d="M36,24 A22,22 0 0,1 36,56 M48,14 A34,34 0 0,1 48,66" fill="none" stroke="#1CA3B5" stroke-width="6" stroke-linecap="round"/></svg>',
    "warning": '<svg viewBox="0 0 80 80" width="74" height="74"><polygon points="40,12 70,66 10,66" fill="#F2B830" stroke="#1E1E20" stroke-width="4"/><rect x="37" y="30" width="6" height="18" fill="#1E1E20"/><circle cx="40" cy="56" r="4" fill="#1E1E20"/></svg>',
    "no_shell": '<svg viewBox="0 0 80 80" width="74" height="74"><path d="M14,52 C18,26 62,26 66,52 Z" fill="#6C9A52" stroke="#3B5C2B" stroke-width="4"/><line x1="14" y1="14" x2="66" y2="66" stroke="#E04332" stroke-width="8" stroke-linecap="round"/></svg>',
    "low_speed": '<svg viewBox="0 0 80 80" width="74" height="74"><path d="M14,54 A28,28 0 0,1 66,54" fill="none" stroke="#2A9BB0" stroke-width="8" stroke-linecap="round"/><path d="M52,32 A28,28 0 0,1 66,54" fill="none" stroke="#E04332" stroke-width="8" stroke-linecap="round"/><line x1="40" y1="54" x2="22" y2="46" stroke="#14232E" stroke-width="5" stroke-linecap="round"/><circle cx="40" cy="54" r="5" fill="#14232E"/></svg>',
}

_HUMAN_SVG = """
<svg viewBox="0 0 120 220" width="130" height="238">
  <circle cx="60" cy="34" r="22" fill="#E8B896"/>
  <path d="M38,28 C40,10 80,10 82,28 Z" fill="#3B2518"/>
  <circle cx="52" cy="34" r="3" fill="#111"/><circle cx="68" cy="34" r="3" fill="#111"/>
  <rect x="38" y="60" width="44" height="62" rx="10" fill="#E85A34"/>
  <path d="M38,68 L14,108 L26,116 L44,82 Z" fill="#E8B896"/>
  <path d="M82,68 L106,108 L94,116 L76,82 Z" fill="#E8B896"/>
  <rect x="40" y="120" width="40" height="36" rx="6" fill="#1C3147"/>
  <rect x="42" y="154" width="14" height="46" rx="7" fill="#E8B896"/>
  <rect x="64" y="154" width="14" height="46" rx="7" fill="#E8B896"/>
</svg>
"""

_BUS_SVG = """
<svg viewBox="0 0 320 130" width="380" height="154">
  <rect x="14" y="18" width="292" height="84" rx="14" fill="#F2B830"/>
  <rect x="14" y="76" width="292" height="16" fill="#D99B1E"/>
  <rect x="30" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="70" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="110" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="150" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="190" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="230" y="30" width="32" height="32" rx="4" fill="#BCE3F0"/>
  <rect x="270" y="30" width="28" height="44" rx="4" fill="#BCE3F0"/>
  <circle cx="76" cy="104" r="18" fill="#1E242B"/><circle cx="76" cy="104" r="8" fill="#7D8A96"/>
  <circle cx="244" cy="104" r="18" fill="#1E242B"/><circle cx="244" cy="104" r="8" fill="#7D8A96"/>
</svg>
"""

_SEAL_SVG = """
<svg viewBox="0 0 180 90" width="190" height="95">
  <path d="M16,52 C34,26 102,24 146,44 L172,34 L164,52 L174,66 L142,58 C100,72 38,70 16,52 Z" fill="#6F7478"/>
  <circle cx="38" cy="46" r="3.5" fill="#111"/>
</svg>
"""


def build_scene_html(
    scene: dict[str, Any],
    photo_path: Path | None = None,
    options: dict[str, Any] | None = None,
) -> str:
    """Render an Oceanverse-style animated HTML/CSS/SVG paper-cutout scene."""
    tpl = (scene.get("template") or "photo_frame").lower()
    overlays = _build_overlays_html(options, scene.get("narration", ""))

    if tpl == "dynamic_scene":
        # Universal narration-synced paper-cutout scene: every element & keyword tag enters
        # at its exact enter_at_pct (0.0..1.0) matching when those words are spoken!
        bg_theme = (scene.get("bg_theme") or "deep_ocean").lower()
        bg_map = {
            "deep_ocean": "linear-gradient(180deg,#166D86 0%,#0A3D54 55%,#041B29 100%)",
            "abyss": "linear-gradient(180deg,#0A2C40 0%,#041522 60%,#020910 100%)",
            "surface": "linear-gradient(180deg,#EDE4D3 0%,#DFD2BC 48%,#1C7792 48%,#0A3347 100%)",
            "prehistoric": "linear-gradient(180deg,#2C4A52 0%,#143038 55%,#08191F 100%)",
            "warm_paper": "linear-gradient(180deg,#F2E9DA 0%,#E3D6C0 100%)",
        }
        bg_css = bg_map.get(bg_theme, bg_map["deep_ocean"])
        elements = scene.get("elements") or []
        tags = scene.get("tags") or []

        elems_html = ""
        for idx, el in enumerate(elements[:6]):
            ex = int(el.get("x", 960))
            ey = int(el.get("y", 480))
            enter_pct = float(el.get("enter_at_pct", idx * 0.18))
            motion = html.escape(str(el.get("motion", "float")))
            svg_raw = str(el.get("svg", "")).strip()
            # Basic safety: only allow <svg ...>...</svg> without <script>
            if "<script" in svg_raw.lower() or not svg_raw.lower().startswith("<svg"):
                svg_raw = _MEDALLION_ICONS["warning"]
            elems_html += f"""
            <div class="dyn-el" data-enter="{enter_pct:.2f}" data-motion="{motion}" style="position:absolute;left:{ex}px;top:{ey}px;transform:translate(-50%,-50%);filter:drop-shadow(0 18px 28px rgba(0,0,0,0.45));opacity:0;">
              {svg_raw}
            </div>
            """

        tags_html = ""
        for idx, tg in enumerate(tags[:4]):
            tx = int(tg.get("x", 960))
            ty = int(tg.get("y", 180 + idx * 120))
            enter_pct = float(tg.get("enter_at_pct", 0.15 + idx * 0.25))
            txt = html.escape(str(tg.get("text", "")))
            accent = html.escape(str(tg.get("color", "#F4EDE0")))
            fg = "#FFFFFF" if accent.upper() in ("#E04332", "#C93626", "#142834") else "#142834"
            tags_html += f"""
            <div class="dyn-tag" data-enter="{enter_pct:.2f}" style="position:absolute;left:{tx}px;top:{ty}px;transform:translate(-50%,-50%);background:{accent};color:{fg};font-size:38px;font-weight:900;padding:14px 32px;letter-spacing:1.2px;box-shadow:0 14px 28px rgba(0,0,0,0.48);opacity:0;white-space:nowrap;">
              {txt}
            </div>
            """

        pts = json.dumps([{"x": (i * 149) % 1920, "y": (i * 83) % 1080, "r": 3 + (i % 5), "sp": 12 + (i % 22)} for i in range(26)])
        body = f"""
        <div style="position:absolute;inset:0;background:{bg_css};"></div>
        <div style="position:absolute;inset:0;background:linear-gradient(114deg,rgba(190,240,255,0.12) 0%,transparent 35%,rgba(190,240,255,0.08) 58%,transparent 80%);"></div>
        <div id="particles"></div>
        {elems_html}
        {tags_html}
        """
        script = f"""
        const pts = {pts};
        const pWrap = document.getElementById('particles');
        const pEls = pts.map(p => {{ const d = document.createElement('div'); d.className='particle'; d.style.width=p.r+'px'; d.style.height=p.r+'px'; pWrap.appendChild(d); return d; }});
        window.__setTime = function(t, dur) {{
          const pct = clamp(t / Math.max(0.5, dur), 0, 1);
          pts.forEach((p, i) => {{
            pEls[i].style.transform = `translate(${{p.x + Math.sin(t+i)*10}}px, ${{(p.y - t*p.sp + 10800)%1080}}px)`;
          }});
          document.querySelectorAll('.dyn-el').forEach((el, i) => {{
            const ent = parseFloat(el.dataset.enter || '0');
            const mot = el.dataset.motion || 'float';
            const local = clamp((pct - ent) / 0.18, 0, 1);
            const e = easeOutBack(local);
            el.style.opacity = clamp((pct - ent) / 0.10, 0, 1);
            let dx = 0, dy = Math.sin(t * 2.0 + i) * 10;
            if (mot === 'swim_right') dx = -120 + pct * 240;
            else if (mot === 'swim_left') dx = 120 - pct * 240;
            else if (mot === 'rise') dy = (1 - e) * 90 + Math.sin(t * 2 + i) * 8;
            el.style.transform = `translate(calc(-50% + ${{dx}}px), calc(-50% + ${{dy}}px)) scale(${{0.65 + 0.35 * e}})`;
          }});
          document.querySelectorAll('.dyn-tag').forEach((el, i) => {{
            const ent = parseFloat(el.dataset.enter || '0.1');
            const local = clamp((pct - ent) / 0.16, 0, 1);
            const e = easeOutBack(local);
            el.style.opacity = clamp((pct - ent) / 0.08, 0, 1);
            const rot = (i % 2 === 0 ? -1.4 : 1.4);
            el.style.transform = `translate(-50%, calc(-50% + ${{(1 - e) * 36}}px)) scale(${{0.7 + 0.3 * e}}) rotate(${{rot}}deg)`;
          }});
        }};
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "swimmer_badges":
        badges = (scene.get("badges") or ["no_shell", "low_speed"])[:3]
        b_positions = [(540, 220), (890, 110), (1220, 220)]
        b_html = ""
        for idx, bkey in enumerate(badges):
            ico = _MEDALLION_ICONS.get(str(bkey).lower(), _MEDALLION_ICONS["warning"])
            bx, by = b_positions[idx % len(b_positions)]
            b_html += f"""
            <div class="sbadge" data-idx="{idx}" style="position:absolute;left:{bx}px;top:{by}px;width:168px;height:168px;border-radius:50%;background:#F4EDE0;border:6px solid #E2D7C3;display:flex;align-items:center;justify-content:center;box-shadow:0 18px 34px rgba(0,0,0,0.45);">
              {ico}
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#1A7A91 0%,#0E516B 55%,#062A3C 100%);"></div>
        <div style="position:absolute;inset:0;background:linear-gradient(112deg,rgba(190,240,255,0.14) 0%,transparent 32%,rgba(190,240,255,0.10) 54%,transparent 76%);"></div>
        <div id="swimmer" style="position:absolute;left:895px;top:370px;filter:drop-shadow(0 20px 26px rgba(0,0,0,0.4));">{_HUMAN_SVG}</div>
        {b_html}
        """
        script = """
        window.__setTime = function(t, dur) {
          document.getElementById('swimmer').style.transform = `translateY(${Math.sin(t * 2.2) * 16}px) rotate(${Math.cos(t * 1.6) * 3}deg)`;
          document.querySelectorAll('.sbadge').forEach(el => {
            const idx = parseInt(el.dataset.idx, 10);
            const e = easeOutBack(clamp((t - idx * 0.35) / 0.5, 0, 1));
            el.style.opacity = clamp((t - idx * 0.3) / 0.25, 0, 1);
            el.style.transform = `scale(${0.4 + 0.6 * e})`;
          });
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "scale_diagram":
        giant = (scene.get("giant") or "whale").lower()
        giant_svg = _CREATURES.get(giant, _CREATURES["whale"])
        top_label = html.escape(scene.get("top_label", "18 MÈTRES"))
        bot_label = html.escape(scene.get("bottom_label", "AUTOBUS · 12 MÈTRES"))
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#166D86 0%,#0B435A 55%,#052232 100%);"></div>
        <div style="position:absolute;inset:0;background:linear-gradient(112deg,rgba(190,240,255,0.12) 0%,transparent 34%,rgba(190,240,255,0.09) 58%,transparent 80%);"></div>
        <!-- Top dashed ruler -->
        <div style="position:absolute;left:500px;top:160px;width:920px;display:flex;flex-direction:column;align-items:center;">
          <div style="color:#F4EDE0;font-size:32px;font-weight:900;letter-spacing:2px;margin-bottom:10px;">{top_label}</div>
          <div style="width:100%;height:0;border-top:5px dashed #F4EDE0;position:relative;">
            <div style="position:absolute;left:0;top:-16px;width:5px;height:28px;background:#F4EDE0;"></div>
            <div style="position:absolute;right:0;top:-16px;width:5px;height:28px;background:#F4EDE0;"></div>
          </div>
        </div>
        <div id="giant" style="position:absolute;left:670px;top:250px;filter:drop-shadow(0 24px 36px rgba(0,0,0,0.48));transform:scale(1.45);">{giant_svg}</div>
        <!-- Bottom bus + ruler -->
        <div id="refObj" style="position:absolute;left:770px;top:635px;filter:drop-shadow(0 18px 28px rgba(0,0,0,0.48));">{_BUS_SVG}</div>
        <div style="position:absolute;left:770px;top:810px;width:380px;display:flex;flex-direction:column;align-items:center;">
          <div style="width:100%;height:0;border-top:5px dashed #F4EDE0;position:relative;">
            <div style="position:absolute;left:0;top:-14px;width:5px;height:24px;background:#F4EDE0;"></div>
            <div style="position:absolute;right:0;top:-14px;width:5px;height:24px;background:#F4EDE0;"></div>
          </div>
          <div style="color:#F5C25C;font-size:28px;font-weight:900;letter-spacing:2px;margin-top:12px;">{bot_label}</div>
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          const e = easeOutCubic(clamp(t / 0.7, 0, 1));
          document.getElementById('giant').style.transform = `translateX(${(1 - e) * -120}px) scale(1.45)`;
          document.getElementById('refObj').style.transform = `translateY(${(1 - e) * 60}px)`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "prey_grid":
        highlight_lbl = html.escape(scene.get("highlight_label", "HUMAIN"))
        prey_labels = ["PHOQUE", "MANCHOT", "REQUIN", "DAUPHIN", "BALEINE", "CALMAR", "TORTUE", "POISSON", "OISEAU"]
        cards_html = ""
        for idx, pl in enumerate(prey_labels):
            cards_html += f"""
            <div class="pcard" data-idx="{idx}" style="position:relative;width:255px;height:245px;background:#8A98A0;box-shadow:0 16px 30px rgba(0,0,0,0.42);display:flex;flex-direction:column;align-items:center;justify-content:center;clip-path:polygon(1% 2%,15% 0%,38% 2%,62% 0%,86% 2%,99% 0%,100% 24%,98% 58%,100% 96%,82% 100%,48% 98%,14% 100%,0% 97%,2% 54%,0% 18%);">
              <div style="position:absolute;top:0;right:0;width:0;height:0;border-top:52px solid #9E382A;border-left:52px solid transparent;"></div>
              <div style="font-size:26px;font-weight:900;color:#1D2A33;letter-spacing:1.5px;">{pl}</div>
            </div>
            """
        cards_html += f"""
        <div id="heroCard" style="position:relative;width:265px;height:255px;background:#F4EDE0;border:7px dashed #F2C94C;box-shadow:0 24px 44px rgba(0,0,0,0.58);display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:10px;">
          <div style="transform:scale(0.58);margin-top:-10px;">{_HUMAN_SVG}</div>
          <div style="font-size:24px;font-weight:900;color:#E04332;margin-top:-36px;letter-spacing:1.5px;">{highlight_lbl}</div>
        </div>
        """
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#166C84 0%,#0B4158 60%,#052130 100%);"></div>
        <div style="position:absolute;left:220px;right:220px;top:175px;display:grid;grid-template-columns:repeat(5,1fr);gap:34px;align-items:center;justify-items:center;">
          {cards_html}
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          document.querySelectorAll('.pcard').forEach(el => {
            const idx = parseInt(el.dataset.idx, 10);
            const e = easeOutBack(clamp((t - idx * 0.06) / 0.4, 0, 1));
            el.style.opacity = clamp((t - idx * 0.05) / 0.2, 0, 1);
            el.style.transform = `scale(${0.7 + 0.3 * e})`;
          });
          const hc = document.getElementById('heroCard');
          const he = easeOutBack(clamp((t - 0.65) / 0.5, 0, 1));
          hc.style.transform = `scale(${0.8 + 0.26 * he})`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "visual_equation":
        symbol = html.escape(scene.get("symbol", "≈"))
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#18738C 0%,#0C4860 58%,#052434 100%);"></div>
        <div style="position:absolute;inset:0;background:linear-gradient(112deg,rgba(190,240,255,0.14) 0%,transparent 35%,rgba(190,240,255,0.10) 58%,transparent 80%);"></div>
        <div id="leftPred" style="position:absolute;left:260px;top:360px;filter:drop-shadow(0 22px 32px rgba(0,0,0,0.48));">{_CREATURES['orca']}</div>
        <div id="midHuman" style="position:absolute;left:980px;top:375px;filter:drop-shadow(0 18px 24px rgba(0,0,0,0.45));">{_HUMAN_SVG}</div>
        <div id="eqSym" style="position:absolute;left:1150px;top:430px;font-size:120px;font-weight:900;color:#F4EDE0;text-shadow:0 10px 22px rgba(0,0,0,0.5);">{symbol}</div>
        <div id="rightPrey" style="position:absolute;left:1280px;top:445px;filter:drop-shadow(0 18px 26px rgba(0,0,0,0.45));">{_SEAL_SVG}</div>
        """
        script = """
        window.__setTime = function(t, dur) {
          const e = easeOutBack(clamp(t / 0.7, 0, 1));
          document.getElementById('leftPred').style.transform = `translateX(${(1 - e) * -140}px) translateY(${Math.sin(t * 2) * 10}px)`;
          document.getElementById('midHuman').style.transform = `translateY(${Math.cos(t * 2) * 12}px)`;
          document.getElementById('rightPrey').style.transform = `translateX(${(1 - e) * 100}px) translateY(${Math.sin(t * 2.2) * 10}px)`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "deep_water":
        creature_svg = _CREATURES.get((scene.get("creature") or "orca").lower(), _CREATURES["orca"])
        tag = html.escape(scene.get("tag", ""))
        pts = json.dumps([{"x": (i * 151) % 1920, "y": (i * 97) % 1080, "r": 3 + (i % 6), "sp": 14 + (i % 24)} for i in range(30)])
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#156982 0%,#0B3F56 48%,#041C2A 100%);"></div>
        <!-- Sunbeams from surface -->
        <div style="position:absolute;inset:0;background:linear-gradient(115deg,rgba(170,235,255,0.14) 0%,transparent 35%,rgba(170,235,255,0.10) 55%,transparent 78%);"></div>
        <div id="particles"></div>
        <div id="creature" style="position:absolute;left:560px;top:370px;filter:drop-shadow(0 22px 32px rgba(0,0,0,0.48));">{creature_svg}</div>
        {f'<div id="tag" style="position:absolute;left:50%;top:175px;transform:translateX(-50%);background:#F4EDE0;color:#142834;font-size:44px;font-weight:900;padding:16px 40px;letter-spacing:1.5px;filter:drop-shadow(0 16px 26px rgba(0,0,0,0.48));clip-path:polygon(1% 4%,18% 0%,42% 5%,68% 0%,92% 4%,100% 14%,98% 88%,82% 100%,54% 96%,24% 100%,2% 95%,0% 20%);">{tag}</div>' if tag else ''}
        """
        script = f"""
        const pts = {pts};
        const pWrap = document.getElementById('particles');
        const pEls = pts.map(p => {{ const d = document.createElement('div'); d.className='particle'; d.style.width=p.r+'px'; d.style.height=p.r+'px'; pWrap.appendChild(d); return d; }});
        window.__setTime = function(t, dur) {{
          pts.forEach((p, i) => {{
            pEls[i].style.transform = `translate(${{p.x + Math.sin(t+i)*12}}px, ${{(p.y - t*p.sp + 10800)%1080}}px)`;
          }});
          const pct = clamp(t / Math.max(1, dur), 0, 1);
          document.getElementById('creature').style.transform = `translate(${{-220 + pct * 440}}px, ${{Math.sin(t * 2.1) * 18}}px) scaleX(-1) rotate(${{Math.cos(t * 2.1) * 2.2}}deg)`;
          const tg = document.getElementById('tag');
          if (tg) {{
            const e = easeOutBack(clamp(t / 0.55, 0, 1));
            tg.style.transform = `translateX(-50%) scale(${{0.7 + 0.3 * e}}) rotate(-1.5deg)`;
          }}
        }};
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "underwater_cliff":
        creature_svg = _CREATURES.get((scene.get("creature") or "shark").lower(), _CREATURES["shark"])
        tag = html.escape(scene.get("tag", ""))
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#11556E 0%,#083145 55%,#031622 100%);"></div>
        <!-- Paper-cutout underwater cliff ledge -->
        <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0;width:1920px;height:1080px;">
          <path d="M0,780 L280,690 L560,740 L840,650 L1180,760 L1520,690 L1920,760 L1920,1080 L0,1080 Z" fill="#1D4454" filter="drop-shadow(0 -14px 20px rgba(0,0,0,0.4))"/>
          <path d="M0,890 L380,810 L760,870 L1220,820 L1640,880 L1920,840 L1920,1080 L0,1080 Z" fill="#102C38" filter="drop-shadow(0 -14px 22px rgba(0,0,0,0.5))"/>
          <g id="kelp" stroke="#2D8C6E" stroke-width="14" stroke-linecap="round" fill="none">
            <path d="M220,1080 Q190,940 230,820 Q260,720 220,620"/>
            <path d="M280,1080 Q310,950 270,840 Q245,760 285,680"/>
            <path d="M1620,1080 Q1590,930 1630,810 Q1660,710 1615,610"/>
            <path d="M1690,1080 Q1720,960 1680,860 Q1655,780 1695,700"/>
          </g>
        </svg>
        <div id="creature" style="position:absolute;left:640px;top:270px;filter:drop-shadow(0 24px 32px rgba(0,0,0,0.52));">{creature_svg}</div>
        {f'<div id="tag" style="position:absolute;left:50%;top:150px;transform:translateX(-50%);background:#F4EDE0;color:#142834;font-size:42px;font-weight:900;padding:14px 36px;filter:drop-shadow(0 14px 24px rgba(0,0,0,0.45));">{tag}</div>' if tag else ''}
        """
        script = """
        window.__setTime = function(t, dur) {
          const pct = clamp(t / Math.max(1, dur), 0, 1);
          document.getElementById('creature').style.transform = `translate(${240 - pct * 480}px, ${Math.sin(t * 1.8) * 16}px)`;
          document.getElementById('kelp').style.transform = `skewX(${Math.sin(t * 1.4) * 3}deg)`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "roadmap":
        active_idx = int(scene.get("active_index", 1))
        banner = html.escape(scene.get("banner", "Raison 1"))
        cards = scene.get("cards") or ["Repas", "Culture", "Sonar", "Cerveau", "Mémoire"]
        cards_html = ""
        for idx, lbl in enumerate(cards[:5], start=1):
            is_act = idx == active_idx
            bg = "#F4EDE0" if is_act else "#243B4A"
            fg = "#142834" if is_act else "#B8CDD9"
            scale = "scale(1.08)" if is_act else "scale(0.95)"
            border = "border:5px solid #E04332;" if is_act else "border:3px solid rgba(255,255,255,0.16);"
            cards_html += f"""
            <div class="rcard" data-idx="{idx}" style="width:270px;height:310px;background:{bg};color:{fg};{border}border-radius:12px;padding:28px 20px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;box-shadow:0 22px 40px rgba(0,0,0,0.5);transform:{scale};">
              <div style="width:68px;height:68px;border-radius:50%;background:{'#E04332' if is_act else '#122734'};color:#FFF;font-size:36px;font-weight:900;display:flex;align-items:center;justify-content:center;margin-bottom:22px;">{idx}</div>
              <div style="font-size:28px;font-weight:900;line-height:1.25;">{html.escape(str(lbl))}</div>
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 35%,#145B73 0%,#072838 65%,#03131C 100%);"></div>
        <div style="position:absolute;left:120px;right:120px;top:210px;display:flex;justify-content:space-between;align-items:center;">
          {cards_html}
        </div>
        <div id="banner" style="position:absolute;left:50%;top:620px;transform:translateX(-50%);background:#F4EDE0;color:#142834;font-size:48px;font-weight:900;padding:22px 54px;border-left:14px solid #E04332;box-shadow:0 20px 40px rgba(0,0,0,0.55);white-space:nowrap;">
          {banner}
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          document.querySelectorAll('.rcard').forEach(el => {
            const idx = parseInt(el.dataset.idx, 10);
            const e = easeOutBack(clamp((t - idx * 0.08) / 0.45, 0, 1));
            el.style.opacity = clamp((t - idx * 0.06) / 0.25, 0, 1);
            el.style.marginTop = ((1 - e) * 60) + 'px';
          });
          const b = document.getElementById('banner');
          const be = easeOutBack(clamp((t - 0.35) / 0.5, 0, 1));
          b.style.transform = `translateX(-50%) scale(${0.85 + 0.15 * be})`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "medallions":
        items = (scene.get("items") or [
            {"icon": "lock", "label": "Verrouillé"},
            {"icon": "pod", "label": "La matriarche"},
            {"icon": "fish", "label": "Nourriture"},
            {"icon": "no_fish", "label": "Hors menu"},
        ])[:4]
        med_html = ""
        for idx, it in enumerate(items):
            ico = _MEDALLION_ICONS.get((it.get("icon") or "lock").lower(), _MEDALLION_ICONS["lock"])
            lbl = html.escape(str(it.get("label", "")))
            med_html += f"""
            <div class="med" data-idx="{idx}" style="display:flex;flex-direction:column;align-items:center;width:340px;">
              <div style="width:210px;height:210px;border-radius:50%;background:#F4EDE0;display:flex;align-items:center;justify-content:center;box-shadow:0 22px 42px rgba(0,0,0,0.52);border:6px solid #E4DAC8;">
                {ico}
              </div>
              <div style="margin-top:28px;background:#F4EDE0;color:#142834;font-size:32px;font-weight:900;padding:12px 28px;box-shadow:0 12px 24px rgba(0,0,0,0.45);transform:rotate({-1.5 if idx % 2 == 0 else 1.5}deg);">
                {lbl}
              </div>
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 40%,#13566E 0%,#072737 68%,#03121B 100%);"></div>
        <div style="position:absolute;left:120px;right:120px;top:310px;display:flex;justify-content:space-around;align-items:flex-start;">
          {med_html}
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          document.querySelectorAll('.med').forEach(el => {
            const idx = parseInt(el.dataset.idx, 10);
            const e = easeOutBack(clamp((t - idx * 0.22) / 0.5, 0, 1));
            el.style.opacity = clamp((t - idx * 0.2) / 0.25, 0, 1);
            el.style.transform = `translateY(${(1 - e) * 70}px) scale(${0.8 + 0.2 * e})`;
          });
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "timeline":
        y0 = int(scene.get("start_year", 1800))
        y1 = int(scene.get("end_year", 2025))
        yh = int(scene.get("highlight_year", 1970))
        lbl = html.escape(scene.get("label", "Chasse commerciale"))
        pct = max(5.0, min(95.0, ((yh - y0) / max(1, y1 - y0)) * 100.0))
        body = f"""
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,#EAE1D0 0%,#DDD1BC 56%,#16657D 56%,#072838 100%);"></div>
        <!-- Jagged horizontal paper timeline ruler -->
        <div style="position:absolute;left:140px;right:140px;top:250px;height:130px;background:#F7F2E8;box-shadow:0 18px 36px rgba(0,0,0,0.32);display:flex;align-items:center;padding:0 54px;">
          <div style="position:relative;width:100%;height:8px;background:#1A303D;border-radius:4px;">
            <div id="tbar" style="width:0%;height:100%;background:#E04332;border-radius:4px;"></div>
            <div style="position:absolute;left:0;top:22px;font-size:32px;font-weight:900;color:#1A303D;">{y0}</div>
            <div style="position:absolute;right:0;top:22px;font-size:32px;font-weight:900;color:#1A303D;">{y1}</div>
            <div id="pin" style="position:absolute;left:{pct:.1f}%;top:-54px;transform:translateX(-50%);background:#E04332;color:#FFF;font-size:30px;font-weight:900;padding:8px 20px;border-radius:8px;box-shadow:0 8px 18px rgba(0,0,0,0.35);">{yh}</div>
          </div>
        </div>
        <div style="position:absolute;left:50%;top:450px;transform:translateX(-50%);background:#142834;color:#F5EFE4;font-size:44px;font-weight:900;padding:16px 40px;border-radius:10px;box-shadow:0 14px 28px rgba(0,0,0,0.45);">{lbl}</div>
        <div id="whale" style="position:absolute;left:640px;top:670px;filter:drop-shadow(0 18px 28px rgba(0,0,0,0.5));">{_CREATURES['whale']}</div>
        """
        script = f"""
        window.__setTime = function(t, dur) {{
          const p = easeOutCubic(clamp(t / Math.max(0.6, dur * 0.65), 0, 1));
          document.getElementById('tbar').style.width = ({pct:.1f} * p) + '%';
          document.getElementById('whale').style.transform = `translateX(${{-120 + p * 240}}px) scaleX(-1)`;
        }};
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "ocean_surface":
        headline = html.escape(scene.get("headline", ""))
        body = f"""
        <div id="sky" style="position:absolute;inset:0;background:linear-gradient(180deg,#EDE4D3 0%,#F5ECDC 58%,#DFD2BC 100%);"></div>
        <!-- Layered paper sun -->
        <svg id="sun" viewBox="0 0 400 400" style="position:absolute;left:1340px;top:70px;width:360px;height:360px;filter:drop-shadow(0 14px 20px rgba(0,0,0,0.22));">
          <circle cx="200" cy="200" r="165" fill="#F29B4B"/>
          <circle cx="200" cy="200" r="126" fill="#F5B35C"/>
          <circle cx="200" cy="200" r="88" fill="#F9CE73"/>
        </svg>
        <!-- Layered paper clouds -->
        <svg id="cloud1" viewBox="0 0 420 140" style="position:absolute;left:140px;top:110px;width:420px;filter:drop-shadow(0 12px 14px rgba(0,0,0,0.14));">
          <path d="M40,110 C20,110 10,92 22,76 C32,62 50,62 62,66 C74,34 114,18 152,28 C180,10 232,12 258,42 C288,36 322,52 330,76 C356,74 380,88 378,108 Z" fill="#FAF6EE"/>
        </svg>
        <svg id="cloud2" viewBox="0 0 360 120" style="position:absolute;left:820px;top:165px;width:340px;filter:drop-shadow(0 10px 12px rgba(0,0,0,0.12));">
          <path d="M30,96 C14,96 10,78 24,66 C38,54 58,58 72,62 C88,32 132,22 170,38 C198,20 248,28 266,58 C294,56 322,70 318,96 Z" fill="#F4EDE0"/>
        </svg>
        <!-- 4 layered paper ocean waves -->
        <svg id="wave1" viewBox="0 0 2200 460" style="position:absolute;left:-140px;top:520px;width:2200px;filter:drop-shadow(0 -12px 18px rgba(0,0,0,0.22));">
          <path d="M0,120 Q180,50 360,110 T720,110 T1080,110 T1440,110 T1800,110 T2200,110 L2200,460 L0,460 Z" fill="#2A9BB0"/>
        </svg>
        <svg id="wave2" viewBox="0 0 2200 460" style="position:absolute;left:-160px;top:630px;width:2200px;filter:drop-shadow(0 -14px 20px rgba(0,0,0,0.28));">
          <path d="M0,100 Q200,30 400,95 T800,95 T1200,95 T1600,95 T2000,95 T2200,95 L2200,460 L0,460 Z" fill="#1C7792"/>
        </svg>
        <svg id="wave3" viewBox="0 0 2200 460" style="position:absolute;left:-120px;top:745px;width:2200px;filter:drop-shadow(0 -14px 22px rgba(0,0,0,0.34));">
          <path d="M0,90 Q170,20 340,85 T680,85 T1020,85 T1360,85 T1700,85 T2200,85 L2200,460 L0,460 Z" fill="#10506B"/>
        </svg>
        <svg id="wave4" viewBox="0 0 2200 420" style="position:absolute;left:-150px;top:870px;width:2200px;filter:drop-shadow(0 -14px 22px rgba(0,0,0,0.4));">
          <path d="M0,80 Q210,15 420,75 T840,75 T1260,75 T1680,75 T2200,75 L2200,420 L0,420 Z" fill="#0A3347"/>
        </svg>
        {f'<div id="hl" style="position:absolute;left:120px;top:310px;font-size:84px;font-weight:900;color:#12384A;letter-spacing:2px;text-transform:uppercase;text-shadow:0 6px 0 rgba(255,255,255,0.65);">{headline}</div>' if headline else ''}
        """
        script = """
        window.__setTime = function(t, dur) {
          document.getElementById('cloud1').style.transform = `translateX(${t * 16}px)`;
          document.getElementById('cloud2').style.transform = `translateX(${-t * 11}px)`;
          document.getElementById('sun').style.transform = `scale(${1 + Math.sin(t * 0.9) * 0.025})`;
          document.getElementById('wave1').style.transform = `translate(${Math.sin(t * 1.1) * 38}px, ${Math.cos(t * 1.4) * 10}px)`;
          document.getElementById('wave2').style.transform = `translate(${Math.cos(t * 1.3) * 46}px, ${Math.sin(t * 1.5) * 12}px)`;
          document.getElementById('wave3').style.transform = `translate(${Math.sin(t * 1.5 + 1) * 52}px, ${Math.cos(t * 1.2) * 14}px)`;
          document.getElementById('wave4').style.transform = `translate(${Math.cos(t * 1.7 + 2) * 60}px, ${Math.sin(t * 1.6) * 10}px)`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "depth_meter":
        start_m = float(scene.get("start_depth_m", 0))
        end_m = float(scene.get("end_depth_m", 1000))
        label = html.escape(scene.get("label", "MIDNIGHT ZONE"))
        sub = html.escape(scene.get("subtitle", "NO SUNLIGHT REACHES HERE"))
        body = f"""
        <div id="bg" style="position:absolute;inset:0;background:linear-gradient(180deg,#0E5470 0%,#093146 42%,#041724 78%,#020910 100%);"></div>
        <div id="particles"></div>
        <!-- Left paper depth ruler -->
        <div style="position:absolute;left:150px;top:90px;width:460px;height:900px;background:#F3ECE0;border-radius:10px;box-shadow:0 24px 50px rgba(0,0,0,0.55);padding:44px 36px;color:#142834;">
          <div style="font-size:30px;font-weight:900;letter-spacing:2px;color:#0E4E68;border-bottom:4px solid #D8CEBC;padding-bottom:14px;">OCEAN DEPTH</div>
          <div style="position:relative;height:730px;margin-top:26px;border-left:6px solid #142834;margin-left:20px;padding-left:28px;">
            <div style="position:absolute;top:0%;font-size:26px;font-weight:800;">0 m — Sunlight</div>
            <div style="position:absolute;top:22%;font-size:26px;font-weight:800;">200 m — Twilight</div>
            <div style="position:absolute;top:48%;font-size:26px;font-weight:800;">1,000 m — Midnight</div>
            <div style="position:absolute;top:74%;font-size:26px;font-weight:800;">4,000 m — Abyssal</div>
            <div style="position:absolute;top:94%;font-size:26px;font-weight:800;color:#C93626;">11,000 m — Hadal</div>
            <div id="marker" style="position:absolute;left:-22px;top:0%;width:38px;height:38px;border-radius:50%;background:#E04332;border:6px solid #F3ECE0;box-shadow:0 4px 12px rgba(0,0,0,0.45);"></div>
          </div>
        </div>
        <!-- Right big depth readout -->
        <div style="position:absolute;left:710px;top:280px;right:120px;color:#F5EFE4;">
          <div style="font-size:36px;font-weight:700;letter-spacing:4px;color:#66CBE6;text-transform:uppercase;">CURRENT DEPTH</div>
          <div id="readout" style="font-size:178px;font-weight:900;line-height:1.05;margin-top:14px;text-shadow:0 12px 30px rgba(0,0,0,0.5);">0 m</div>
          <div style="margin-top:26px;display:inline-block;background:#E04332;color:#FFF;font-size:40px;font-weight:900;padding:14px 30px;border-radius:10px;box-shadow:0 12px 24px rgba(0,0,0,0.35);">{label}</div>
          <div style="margin-top:24px;font-size:34px;color:#B8D4E0;font-weight:500;">{sub}</div>
        </div>
        """
        script = f"""
        const startM = {start_m}, endM = {end_m};
        function depthToPct(m) {{
          if (m <= 200) return (m / 200) * 22;
          if (m <= 1000) return 22 + ((m - 200) / 800) * 26;
          if (m <= 4000) return 48 + ((m - 1000) / 3000) * 26;
          return 74 + clamp((m - 4000) / 7000, 0, 1) * 20;
        }}
        window.__setTime = function(t, dur) {{
          const p = easeOutCubic(clamp(t / Math.max(0.5, dur * 0.78), 0, 1));
          const cur = Math.round(startM + (endM - startM) * p);
          document.getElementById('readout').textContent = cur.toLocaleString() + ' m';
          document.getElementById('marker').style.top = depthToPct(cur) + '%';
        }};
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "comparison":
        title = html.escape(scene.get("title", "SIZE COMPARISON"))
        items = scene.get("items") or [
            {"label": "Human", "value": 1.8, "display": "1.8 m", "color": "#E04332"},
            {"label": "Great White", "value": 6.0, "display": "6 m", "color": "#5B95B0"},
            {"label": "Orca", "value": 9.0, "display": "9 m", "color": "#1E6F8E"},
            {"label": "Sperm Whale", "value": 18.0, "display": "18 m", "color": "#F2B830"},
        ]
        max_val = max(float(it.get("value", 1)) for it in items) or 1.0
        rows_html = ""
        for idx, it in enumerate(items):
            lbl = html.escape(str(it.get("label", "")))
            disp = html.escape(str(it.get("display", it.get("value", ""))))
            col = html.escape(str(it.get("color", "#2A9BB0")))
            pct = max(8.0, (float(it.get("value", 1)) / max_val) * 100.0)
            rows_html += f"""
            <div style="margin-bottom:44px;">
              <div style="display:flex;justify-content:space-between;font-size:36px;font-weight:800;color:#F4EFE6;margin-bottom:12px;">
                <span>{lbl}</span><span style="color:#F5C25C;">{disp}</span>
              </div>
              <div style="width:100%;height:56px;background:rgba(255,255,255,0.10);border-radius:10px;overflow:hidden;box-shadow:inset 0 4px 10px rgba(0,0,0,0.35);">
                <div class="bar" data-pct="{pct:.1f}" data-idx="{idx}" style="width:0%;height:100%;background:{col};border-radius:10px;box-shadow:6px 0 18px rgba(0,0,0,0.35);"></div>
              </div>
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:0;background:radial-gradient(circle at 30% 25%, #124E66 0%, #072230 65%, #031119 100%);"></div>
        <div style="position:absolute;left:160px;right:160px;top:120px;">
          <div style="font-size:64px;font-weight:900;color:#F5EFE4;letter-spacing:2px;margin-bottom:54px;border-left:14px solid #E04332;padding-left:28px;">{title}</div>
          {rows_html}
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          document.querySelectorAll('.bar').forEach(el => {
            const idx = parseInt(el.dataset.idx, 10);
            const target = parseFloat(el.dataset.pct);
            const localT = clamp((t - idx * 0.28) / 0.85, 0, 1);
            el.style.width = (target * easeOutCubic(localT)) + '%';
          });
        };
        """
        return _base_html(body, script, overlays=overlays)

    if tpl == "title_card":
        title = html.escape(scene.get("title", "THE DEEP OCEAN"))
        subtitle = html.escape(scene.get("subtitle", ""))
        body = f"""
        <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 45%, #104961 0%, #051B28 75%);"></div>
        <div id="card" style="position:absolute;left:180px;right:180px;top:320px;background:#F3ECE0;padding:74px 80px;border-radius:8px;box-shadow:0 32px 70px rgba(0,0,0,0.65);text-align:center;">
          <div style="font-size:78px;font-weight:900;color:#112936;text-transform:uppercase;letter-spacing:2px;">{title}</div>
          {f'<div style="margin-top:22px;font-size:36px;font-weight:700;color:#C93626;letter-spacing:3px;text-transform:uppercase;">{subtitle}</div>' if subtitle else ''}
        </div>
        """
        script = """
        window.__setTime = function(t, dur) {
          const p = easeOutBack(clamp(t / 0.7, 0, 1));
          document.getElementById('card').style.transform = `translateY(${(1 - p) * 90}px) rotate(${(1 - p) * -4 - 1}deg) scale(${0.92 + 0.08 * p})`;
        };
        """
        return _base_html(body, script, overlays=overlays)

    # Default: "photo_frame" (Oceanverse signature torn-paper photo frame + sticker + particles)
    data_uri = _img_to_data_uri(photo_path)
    caption = html.escape(scene.get("caption", ""))
    sticker_key = (scene.get("sticker") or "").lower()
    sticker_svg = _STICKERS.get(sticker_key, "")
    tilt = float(scene.get("tilt_deg", -1.6))

    # Deterministic underwater particles
    particles_js = json.dumps(
        [
            {"x": (i * 137) % 1920, "y": (i * 89) % 1080, "r": 3 + (i % 6), "sp": 14 + (i % 26)}
            for i in range(28)
        ]
    )

    body = f"""
    <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 40%, #145B73 0%, #093244 58%, #041824 100%);"></div>
    <div id="particles"></div>

    <!-- Torn-paper deckle-edged photo frame -->
    <div id="frameWrap" style="position:absolute;left:220px;top:110px;width:1480px;height:840px;filter:drop-shadow(0 28px 46px rgba(0,0,0,0.62));">
      <div style="position:relative;width:100%;height:100%;background:#F4EDE0;padding:28px;clip-path:polygon(0% 1%, 4% 0%, 9% 1.2%, 15% 0.2%, 22% 1%, 30% 0%, 38% 1.1%, 46% 0.2%, 55% 1%, 64% 0%, 73% 1.2%, 82% 0.3%, 91% 1%, 98% 0.2%, 100% 2%, 99.2% 12%, 100% 24%, 99.1% 38%, 100% 52%, 99.3% 68%, 100% 82%, 99.2% 96%, 98% 100%, 89% 99%, 79% 100%, 68% 98.9%, 57% 100%, 46% 99.1%, 35% 100%, 24% 99%, 13% 100%, 2% 99%, 0% 97%, 0.8% 84%, 0% 70%, 0.9% 54%, 0% 38%, 0.7% 22%, 0% 10%);">
        <div style="width:100%;height:100%;overflow:hidden;background:#0A2B3C;position:relative;">
          {f'<img id="photo" src="{data_uri}" style="width:100%;height:100%;object-fit:cover;transform-origin:center center;" />' if data_uri else '<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;color:#9BC;font-size:42px;">No Photo</div>'}
        </div>
      </div>
      {f'<div style="position:absolute;left:42px;bottom:40px;background:rgba(12,24,32,0.84);color:#F5EFE4;padding:12px 24px;font-size:28px;font-weight:800;letter-spacing:1px;border-left:6px solid #E04332;">{caption}</div>' if caption else ''}
    </div>

    <!-- Optional flat paper-cutout sticker -->
    {f'''
    <div id="sticker" style="position:absolute;right:155px;bottom:95px;background:#F4EDE0;padding:18px 22px;filter:drop-shadow(0 18px 28px rgba(0,0,0,0.55));clip-path:polygon(1% 2%, 12% 0%, 26% 2%, 44% 0%, 64% 2%, 82% 0%, 98% 2%, 100% 18%, 98% 42%, 100% 70%, 98% 98%, 78% 100%, 54% 98%, 28% 100%, 2% 98%, 0% 72%, 2% 44%, 0% 18%);">
      {sticker_svg}
    </div>
    ''' if sticker_svg else ''}
    """
    script = f"""
    const pts = {particles_js};
    const pWrap = document.getElementById('particles');
    const pEls = pts.map(p => {{
      const d = document.createElement('div');
      d.className = 'particle';
      d.style.width = p.r + 'px';
      d.style.height = p.r + 'px';
      pWrap.appendChild(d);
      return d;
    }});
    window.__setTime = function(t, dur) {{
      pts.forEach((p, i) => {{
        const y = (p.y - t * p.sp + 10800) % 1080;
        const x = p.x + Math.sin(t * 0.8 + i) * 14;
        pEls[i].style.transform = `translate(${{x}}px, ${{y}}px)`;
      }});
      const enter = easeOutBack(clamp(t / 0.65, 0, 1));
      const drift = Math.sin(t * 0.9) * 0.6;
      document.getElementById('frameWrap').style.transform =
        `translateY(${{(1 - enter) * 140}}px) rotate(${{{tilt} + drift}}deg) scale(${{0.94 + 0.06 * enter}})`;
      const photo = document.getElementById('photo');
      if (photo) {{
        const zoom = 1.0 + clamp(t / Math.max(1, dur), 0, 1) * 0.07;
        photo.style.transform = `scale(${{zoom}})`;
      }}
      const st = document.getElementById('sticker');
      if (st) {{
        const sp = easeOutBack(clamp((t - 0.45) / 0.5, 0, 1));
        st.style.opacity = clamp((t - 0.4) / 0.25, 0, 1);
        st.style.transform = `scale(${{0.5 + 0.5 * sp}}) rotate(${{5 - 2 * sp}}deg)`;
      }}
    }};
    """
    return _base_html(body, script, overlays=overlays)
