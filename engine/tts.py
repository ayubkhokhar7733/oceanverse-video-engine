from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import subprocess
from pathlib import Path

from .schema import ChannelConfig


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {res.stderr.strip()}")


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def generate_silence(out_wav: Path, duration_sec: float) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-t",
            f"{duration_sec:.3f}",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ]
    )
    return out_wav


def _normalize_to_wav(src_audio: Path, dst_wav: Path) -> Path:
    """Convert any TTS output to uniform 48kHz stereo PCM WAV with gentle loudness normalization."""
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-i",
            str(src_audio),
            "-af",
            "silenceremove=start_periods=1:start_threshold=-50dB:stop_periods=-1:stop_duration=0.35:stop_threshold=-50dB",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ]
    )
    return dst_wav


async def _synth_edge_async(text: str, voice: str, rate: str, out_mp3: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_mp3))


def _synth_edge(text: str, cfg: ChannelConfig, out_wav: Path) -> Path:
    voice = cfg.tts_config.get("edge_voice", "en-US-ChristopherNeural")
    rate = cfg.tts_config.get("edge_rate", "-2%")
    tmp_mp3 = out_wav.with_suffix(".raw.mp3")
    asyncio.run(_synth_edge_async(text, voice, rate, tmp_mp3))
    _normalize_to_wav(tmp_mp3, out_wav)
    tmp_mp3.unlink(missing_ok=True)
    return out_wav


def _synth_gemini(text: str, cfg: ChannelConfig, out_wav: Path) -> Path:
    from google import genai

    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")

    model = cfg.tts_config.get("gemini_model", "gemini-3.8-flash-tts")
    voice = cfg.tts_config.get("gemini_voice", "Charon")
    style = cfg.tts_config.get(
        "gemini_style",
        "calm, deadpan, tense documentary survivor narration, measured pace",
    )

    client = genai.Client(http_options={"api_version": "v1beta"})
    interaction = client.interactions.create(
        model=model,
        input=[
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        "annotations": [
                            {
                                "type": "speech_metadata",
                                "style": style,
                            }
                        ],
                    }
                ],
            }
        ],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [{"voice": voice}],
        },
    )

    if not interaction.output_audio or not interaction.output_audio.data:
        raise RuntimeError("Gemini TTS returned no audio payload.")

    tmp_wav = out_wav.with_suffix(".raw.wav")
    tmp_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav.write_bytes(base64.b64decode(interaction.output_audio.data))
    _normalize_to_wav(tmp_wav, out_wav)
    tmp_wav.unlink(missing_ok=True)
    return out_wav


def _synth_elevenlabs(text: str, cfg: ChannelConfig, out_wav: Path) -> Path:
    import requests

    api_key = os.environ.get("ELEVENLABS_API_KEY")
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID") or cfg.tts_config.get("elevenlabs_voice_id")
    if not api_key or not voice_id:
        raise RuntimeError("ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID must be set.")

    model_id = cfg.tts_config.get("elevenlabs_model", "eleven_multilingual_v2")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    resp = requests.post(
        url,
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        json={
            "text": text,
            "model_id": model_id,
            "voice_settings": {"stability": 0.65, "similarity_boost": 0.75},
        },
        timeout=60,
    )
    resp.raise_for_status()
    tmp_mp3 = out_wav.with_suffix(".raw.mp3")
    tmp_mp3.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp3.write_bytes(resp.content)
    _normalize_to_wav(tmp_mp3, out_wav)
    tmp_mp3.unlink(missing_ok=True)
    return out_wav


def _synth_groq(text: str, cfg: ChannelConfig, out_wav: Path) -> Path:
    import requests

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set in environment or .env")

    model = cfg.tts_config.get("groq_model", "canopylabs/orpheus-v1-english")
    voice = cfg.tts_config.get("groq_voice", "troy")
    resp = requests.post(
        "https://api.groq.com/openai/v1/audio/speech",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "voice": voice,
            "input": text,
            "response_format": "wav",
        },
        timeout=60,
    )
    if not resp.ok:
        raise RuntimeError(f"Groq TTS error ({resp.status_code}): {resp.text[:300]}")

    tmp_wav = out_wav.with_suffix(".raw.wav")
    tmp_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav.write_bytes(resp.content)
    _normalize_to_wav(tmp_wav, out_wav)
    tmp_wav.unlink(missing_ok=True)
    return out_wav


def synthesize_beat_audio(
    text: str,
    out_wav: Path,
    cfg: ChannelConfig,
    provider_override: str | None = None,
) -> Path:
    """Generate (with hash caching) a normalized 48kHz stereo WAV for one narration beat."""
    provider = (provider_override or cfg.tts_config.get("provider", "edge")).lower()
    cache_key = hashlib.sha256(
        f"{provider}|{cfg.tts_config}|{text}".encode("utf-8")
    ).hexdigest()[:16]
    hash_file = out_wav.with_suffix(".hash")

    if out_wav.exists() and hash_file.exists() and hash_file.read_text(encoding="utf-8").strip() == cache_key:
        return out_wav

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if provider == "edge":
        _synth_edge(text, cfg, out_wav)
    elif provider == "groq":
        _synth_groq(text, cfg, out_wav)
    elif provider == "gemini":
        _synth_gemini(text, cfg, out_wav)
    elif provider == "elevenlabs":
        _synth_elevenlabs(text, cfg, out_wav)
    else:
        raise ValueError(f"Unsupported TTS provider: {provider}")

    hash_file.write_text(cache_key, encoding="utf-8")
    return out_wav
