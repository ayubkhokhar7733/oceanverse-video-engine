# Survival Video Engine

An end-to-end Python + FFmpeg video production engine modeled on the exact `@BeanieSurvives` static-comic format:

- **Static 2D comic panels + hard cuts** every 4–7 seconds (no clunky AI video morphing, no burned-in subtitles).
- **Programmatic Day Transition Cards** (solid black screen + bold cream `DAY X` typography).
- **Programmatic Supply Tracker HUD Cards** (warm cream `#F5F0E6` infographic with water/food/power/meds icons that visually grey out as resources deplete).
- **Pluggable Narration TTS**:
  - `edge` — **Free, zero API key** (Microsoft Neural Voices, default).
  - `gemini` — `gemini-3.8-flash-tts` with deadpan documentary style control.
  - `elevenlabs` — ElevenLabs API.
- **Pluggable Comic Panel Art**:
  - `manual` — Drop your own PNGs in `episodes/<ep>/panels/<beat_id>.png` (auto-generates storyboard placeholders for any missing panels).
  - `gemini` — `gemini-nano-banana-2.1` with automatic character & room reference-image consistency.
- **Automatic YouTube & Reels Deliverables**:
  - `build/episode.mp4` (1920×1080 30fps H.264/AAC)
  - `build/thumbnail.png` (1280×720 heavy white headline + colored badge)
  - `build/youtube_description.txt` (exact auto-calculated chapter timestamps + sources + tags)
  - `build/reels/*.mp4` (1080×1920 vertical Reels/Shorts teasers to funnel viewers to YouTube)

---

## Quick Start

```powershell
# 1. Create a new episode folder with a starter script.txt
.\.venv\Scripts\python.exe -m engine init s1e2_flood

# 2. Write your own script in episodes\s1e2_flood\script.txt, then convert it to a shotlist
.\.venv\Scripts\python.exe -m engine plan episodes\s1e2_flood --title "Global Flood: 30 Days On The Roof"

# 3. Render the full episode, thumbnail, description timestamps, and 9:16 Reels
.\.venv\Scripts\python.exe -m engine build episodes\s1e2_flood
```

## Enabling Gemini AI Art & Gemini TTS

1. Copy `.env.example` to `.env` and add your `GEMINI_API_KEY`.
2. In `channel.yaml`, switch:
   - `providers.image.provider: "gemini"` (uses `gemini-nano-banana-2.1` with reference images in `assets/references/`)
   - `providers.tts.provider: "gemini"` (uses `gemini-3.8-flash-tts`)
3. Or override on the command line for any single build:
   ```powershell
   .\.venv\Scripts\python.exe -m engine build episodes\s1e1_demo --images gemini --tts gemini
   ```

## Writing `script.txt`

Use `# Chapter Title` for YouTube chapters, `[DAY: ...]` for black Day cards, and `[SUPPLIES: ...]` for cream Supply Tracker HUD cards. Normal paragraphs are automatically split into 4–7 second visual beats:

```text
# Day 0: The Alert
[DAY: DAY 0 | THE ALERT]
You live on the 14th floor. Until tonight, the broken elevator was your biggest problem.

# Day 1: Water
[SUPPLIES: SUPPLIES · DAY 1 | Water: 35 gal (water, 10/10) | Food, rationed: 20 days (food, 10/10)]
First problem: water. When the power dies, the top floors lose pressure first.
```
