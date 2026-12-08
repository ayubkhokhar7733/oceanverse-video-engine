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

    # 3. Standard bottom subtitles (clean translucent pill + bold white text)
    if opts.get("subtitles_enabled") and narration.strip():
        safe_sub = html.escape(narration.strip())
        parts.append(f"""
        <div style="position:absolute;left:140px;right:140px;bottom:48px;z-index:50;display:flex;justify-content:center;">
          <div style="background:rgba(8,12,18,0.82);color:#FFFFFF;font-size:38px;font-weight:800;line-height:1.32;text-align:center;padding:18px 34px;border-radius:16px;box-shadow:0 12px 30px rgba(0,0,0,0.55);text-shadow:0 3px 6px rgba(0,0,0,0.85);max-width:1600px;">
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
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 720px; overflow: hidden; font-family: Impact, 'Segoe UI', Arial, sans-serif; background: #04131D; }}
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


def build_scene_html(
    scene: dict[str, Any],
    photo_path: Path | None = None,
    options: dict[str, Any] | None = None,
) -> str:
    """Render an Oceanverse-style animated HTML/CSS/SVG paper-cutout scene."""
    tpl = (scene.get("template") or "photo_frame").lower()
    overlays = _build_overlays_html(options, scene.get("narration", ""))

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
