from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

from .renderer import _launch_browser

_PROFILE_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 800px; height: 800px; overflow: hidden; background: #04131D; font-family: 'Segoe UI', Arial, sans-serif; }
</style></head>
<body>
<div style="position:relative;width:800px;height:800px;display:flex;align-items:center;justify-content:center;background:radial-gradient(circle at 50% 40%, #0E3E59 0%, #041521 75%);">
  <!-- Subtle French tricolor outer ring -->
  <div style="position:relative;width:670px;height:670px;border-radius:50%;background:conic-gradient(#0055A4 0deg 120deg, #F5EFE4 120deg 240deg, #EF4135 240deg 360deg);display:flex;align-items:center;justify-content:center;box-shadow:0 28px 60px rgba(0,0,0,0.65);">
    <!-- Submarine steel porthole rim -->
    <div style="position:relative;width:610px;height:610px;border-radius:50%;background:linear-gradient(145deg,#243B4A,#11202B);display:flex;align-items:center;justify-content:center;box-shadow:inset 0 6px 14px rgba(255,255,255,0.2), inset 0 -10px 22px rgba(0,0,0,0.7);">
      <!-- Rivets -->
      <svg viewBox="0 0 610 610" style="position:absolute;inset:0;width:610px;height:610px;">
        <g fill="#4F7185" stroke="#0B161E" stroke-width="3">
          <circle cx="305" cy="34" r="14"/><circle cx="305" cy="576" r="14"/>
          <circle cx="34" cy="305" r="14"/><circle cx="576" cy="305" r="14"/>
          <circle cx="113" cy="113" r="14"/><circle cx="497" cy="113" r="14"/>
          <circle cx="113" cy="497" r="14"/><circle cx="497" cy="497" r="14"/>
        </g>
      </svg>
      <!-- Porthole glass looking into layered paper ocean -->
      <div style="position:relative;width:470px;height:470px;border-radius:50%;overflow:hidden;background:linear-gradient(180deg,#1EA8C2 0%,#0E5E7C 42%,#062A3E 78%,#02111B 100%);border:10px solid #0B1923;box-shadow:inset 0 18px 40px rgba(0,0,0,0.55);">
        <!-- Layered paper waves inside porthole -->
        <svg viewBox="0 0 500 500" style="position:absolute;inset:0;width:470px;height:470px;">
          <circle cx="345" cy="120" r="68" fill="#F5B35C" opacity="0.92"/>
          <circle cx="345" cy="120" r="44" fill="#F9CE73"/>
          <path d="M0,240 Q125,195 250,235 T500,230 L500,500 L0,500 Z" fill="#1C7792" filter="drop-shadow(0 -8px 10px rgba(0,0,0,0.3))"/>
          <path d="M0,305 Q130,260 260,300 T500,295 L500,500 L0,500 Z" fill="#0F4D68" filter="drop-shadow(0 -8px 10px rgba(0,0,0,0.4))"/>
          <path d="M0,375 Q140,335 280,370 T500,365 L500,500 L0,500 Z" fill="#072738" filter="drop-shadow(0 -8px 12px rgba(0,0,0,0.5))"/>
          <!-- Subtle compass/atlas ring -->
          <circle cx="250" cy="250" r="165" fill="none" stroke="rgba(245,239,228,0.22)" stroke-width="3" stroke-dasharray="10 10"/>
          <!-- Glass reflection -->
          <path d="M70,130 C110,60 210,35 290,55 C210,65 130,105 95,180 Z" fill="rgba(255,255,255,0.22)"/>
        </svg>
        <div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding-top:110px;">
          <span style="font-size:74px;font-weight:900;color:#F5EFE4;letter-spacing:4px;text-shadow:0 6px 18px rgba(0,0,0,0.85);">AA</span>
        </div>
      </div>
    </div>
  </div>
</div>
</body></html>
"""

_BANNER_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 2560px; height: 1440px; overflow: hidden; background: #041521; font-family: 'Segoe UI', Arial, sans-serif; }
</style></head>
<body>
<div style="position:relative;width:2560px;height:1440px;overflow:hidden;background:linear-gradient(180deg,#126280 0%,#0A3B52 38%,#051E2E 72%,#020C14 100%);">
  <!-- Layered paper ocean waves across full 2560x1440 canvas -->
  <svg viewBox="0 0 2560 1440" style="position:absolute;inset:0;width:2560px;height:1440px;">
    <path d="M0,480 Q320,400 640,470 T1280,470 T1920,470 T2560,470 L2560,1440 L0,1440 Z" fill="#0E4E69" opacity="0.72"/>
    <path d="M0,690 Q360,610 720,680 T1440,680 T2160,680 T2560,680 L2560,1440 L0,1440 Z" fill="#083247" opacity="0.85"/>
    <path d="M0,920 Q340,840 680,910 T1360,910 T2040,910 T2560,910 L2560,1440 L0,1440 Z" fill="#041C2B"/>
    <path d="M0,1130 Q380,1060 760,1120 T1520,1120 T2280,1120 T2560,1120 L2560,1440 L0,1440 Z" fill="#020E18"/>
    <!-- Subtle glowing depth particles -->
    <g fill="#7AE0F5" opacity="0.35">
      <circle cx="580" cy="620" r="6"/><circle cx="720" cy="790" r="4"/><circle cx="940" cy="560" r="5"/>
      <circle cx="1640" cy="580" r="6"/><circle cx="1820" cy="770" r="5"/><circle cx="1980" cy="640" r="4"/>
      <circle cx="1280" cy="530" r="5"/><circle cx="1120" cy="880" r="4"/><circle cx="1480" cy="860" r="6"/>
    </g>
  </svg>

  <!-- YouTube Safe Zone (1546x423 centered) -->
  <div style="position:absolute;left:507px;top:508px;width:1546px;height:423px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;">
    <div style="display:inline-flex;align-items:center;gap:14px;background:rgba(224,67,50,0.92);color:#FFF;padding:10px 28px;border-radius:999px;font-size:26px;font-weight:900;letter-spacing:3px;border:3px solid #F5EFE4;box-shadow:0 12px 26px rgba(0,0,0,0.45);margin-bottom:22px;">
      0 M → 11 000 M · SCIENCE &amp; ABYSSES
    </div>
    <div style="font-size:108px;font-weight:900;color:#F5EFE4;letter-spacing:4px;line-height:1.05;text-shadow:0 10px 0 rgba(0,0,0,0.55), 0 18px 40px rgba(0,0,0,0.75);">
      L'ATLAS DES ABYSSES
    </div>
    <div style="margin-top:18px;font-size:36px;font-weight:700;color:#8EDBF0;letter-spacing:4px;text-transform:uppercase;">
      PLONGEZ LÀ OÙ LA LUMIÈRE S'ARRÊTE
    </div>
  </div>
</div>
</body></html>
"""


def generate_channel_branding(out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    prof_html = out_dir / "_profile.html"
    ban_html = out_dir / "_banner.html"
    prof_html.write_text(_PROFILE_HTML, encoding="utf-8")
    ban_html.write_text(_BANNER_HTML, encoding="utf-8")

    prof_png = out_dir / "profile_800x800.png"
    ban_png = out_dir / "banner_2560x1440.png"
    wm_png = out_dir / "watermark_150x150.png"

    with sync_playwright() as p:
        browser = _launch_browser(p)
        try:
            p1 = browser.new_page(viewport={"width": 800, "height": 800})
            p1.goto(prof_html.resolve().as_uri(), wait_until="load")
            p1.screenshot(path=str(prof_png))
            p1.close()

            p2 = browser.new_page(viewport={"width": 2560, "height": 1440})
            p2.goto(ban_html.resolve().as_uri(), wait_until="load")
            p2.screenshot(path=str(ban_png))
            p2.close()
        finally:
            browser.close()

    from PIL import Image

    Image.open(prof_png).resize((150, 150), Image.Resampling.LANCZOS).save(wm_png, "PNG")
    prof_html.unlink(missing_ok=True)
    ban_html.unlink(missing_ok=True)
    return {"profile": prof_png, "banner": ban_png, "watermark": wm_png}


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    res = generate_channel_branding(root / "assets" / "branding")
    for k, v in res.items():
        print(f"Generated {k}: {v}")
