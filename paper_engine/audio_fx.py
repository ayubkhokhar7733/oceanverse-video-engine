from __future__ import annotations

import math
import random
import struct
import subprocess
import wave
from pathlib import Path

SR = 48000


def _write_stereo_wav(path: Path, samples_l: list[float], samples_r: list[float]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for l, r in zip(samples_l, samples_r):
            il = max(-32767, min(32767, int(l * 32767)))
            ir = max(-32767, min(32767, int(r * 32767)))
            buf.extend(struct.pack("<hh", il, ir))
        wf.writeframes(bytes(buf))
    return path


def generate_sfx_pack(sfx_dir: Path) -> dict[str, Path]:
    """Generate a 100% copyright-free procedural SFX pack (whoosh, pop, sonar, wave)."""
    sfx_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "paper_whoosh": sfx_dir / "paper_whoosh.wav",
        "pop": sfx_dir / "pop.wav",
        "sonar": sfx_dir / "sonar.wav",
        "wave": sfx_dir / "wave.wav",
    }

    # 1. Soft paper-slide whoosh (0.42s filtered noise burst)
    if not files["paper_whoosh"].exists():
        n = int(SR * 0.42)
        rng = random.Random(42)
        l_ch, r_ch = [], []
        lp = 0.0
        for i in range(n):
            t = i / SR
            env = math.sin(math.pi * (i / n)) ** 1.6
            noise = rng.uniform(-1.0, 1.0)
            alpha = 0.06 + 0.14 * math.sin(math.pi * (i / n))
            lp = lp + alpha * (noise - lp)
            val = lp * env * 0.55
            l_ch.append(val)
            r_ch.append(val * 0.96)
        _write_stereo_wav(files["paper_whoosh"], l_ch, r_ch)

    # 2. Crisp UI/sticker pop (0.14s pitch-drop sine)
    if not files["pop"].exists():
        n = int(SR * 0.14)
        l_ch, r_ch = [], []
        phase = 0.0
        for i in range(n):
            t = i / SR
            freq = 620.0 * math.exp(-t * 14.0) + 180.0
            phase += 2.0 * math.pi * freq / SR
            env = math.exp(-t * 28.0) * min(1.0, i / 120.0)
            val = math.sin(phase) * env * 0.48
            l_ch.append(val)
            r_ch.append(val)
        _write_stereo_wav(files["pop"], l_ch, r_ch)

    # 3. Deep underwater sonar ping (1.4s resonant ping)
    if not files["sonar"].exists():
        n = int(SR * 1.4)
        l_ch, r_ch = [], []
        for i in range(n):
            t = i / SR
            env = math.exp(-t * 2.6) * min(1.0, i / 200.0)
            sig = (
                0.72 * math.sin(2 * math.pi * 1180.0 * t)
                + 0.22 * math.sin(2 * math.pi * 2360.0 * t) * math.exp(-t * 4.0)
            )
            l_ch.append(sig * env * 0.34)
            r_ch.append(sig * env * 0.30)
        _write_stereo_wav(files["sonar"], l_ch, r_ch)

    # 4. Gentle ocean swell (1.2s low-passed filtered surf)
    if not files["wave"].exists():
        n = int(SR * 1.2)
        rng = random.Random(7)
        l_ch, r_ch = [], []
        lp = 0.0
        for i in range(n):
            env = math.sin(math.pi * (i / n)) ** 1.3
            lp = lp + 0.035 * (rng.uniform(-1.0, 1.0) - lp)
            val = lp * env * 0.45
            l_ch.append(val)
            r_ch.append(val)
        _write_stereo_wav(files["wave"], l_ch, r_ch)

    return files


def generate_ambient_music_bed(out_wav: Path, duration_sec: float) -> Path:
    """Generate a 100% copyright-free deep documentary ambient pad (D minor atmospheric swell)."""
    n = int(SR * max(2.0, duration_sec))
    l_ch: list[float] = [0.0] * n
    r_ch: list[float] = [0.0] * n
    # Warm D-minor documentary drone frequencies (D2, A2, D3, F3, A3)
    freqs_l = [(73.42, 0.36), (110.0, 0.24), (146.83, 0.16), (174.61, 0.10), (220.0, 0.07)]
    freqs_r = [(73.60, 0.36), (109.8, 0.24), (147.10, 0.16), (174.35, 0.10), (220.4, 0.07)]

    for i in range(n):
        t = i / SR
        fade_in = min(1.0, t / 1.5)
        fade_out = min(1.0, max(0.0, (duration_sec - t) / 1.8))
        swell = 0.72 + 0.28 * math.sin(2.0 * math.pi * 0.11 * t)
        env = fade_in * fade_out * swell * 0.22
        sl = sum(amp * math.sin(2.0 * math.pi * f * t) for f, amp in freqs_l)
        sr = sum(amp * math.sin(2.0 * math.pi * f * t) for f, amp in freqs_r)
        l_ch[i] = sl * env
        r_ch[i] = sr * env

    return _write_stereo_wav(out_wav, l_ch, r_ch)


def mix_music_and_sfx(
    video_mp4: Path,
    out_mp4: Path,
    music_wav: Path,
    sfx_events: list[tuple[float, Path, float]],
    music_volume: float = 0.28,
) -> Path:
    """Mix voiceover + subtle copyright-free ambient music + timestamped SFX cleanly into MP4."""
    inputs = ["-i", str(video_mp4), "-i", str(music_wav)]
    filter_parts = [f"[1:a]volume={music_volume:.3f}[mus]"]
    mix_labels = ["[0:a]", "[mus]"]

    for idx, (ts_sec, sfx_path, vol) in enumerate(sfx_events):
        in_idx = idx + 2
        inputs.extend(["-i", str(sfx_path)])
        delay_ms = max(0, int(round(ts_sec * 1000)))
        lbl = f"[sfx{idx}]"
        filter_parts.append(f"[{in_idx}:a]adelay={delay_ms}|{delay_ms},volume={vol:.3f}{lbl}")
        mix_labels.append(lbl)

    amix = "".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]"
    filter_parts.append(amix)

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "0:v",
        "-map",
        "[aout]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res.stderr.strip()}")
    return out_mp4
