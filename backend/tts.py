import os
import subprocess
import asyncio
import edge_tts


async def generate_tts(text: str, voice: str, output_path: str) -> float:
    """Generate TTS audio for text. Returns duration in seconds.
    Tries edge-tts first, falls back to gTTS on failure."""
    if not text or not text.strip():
        return 0.0

    try:
        communicate = edge_tts.Communicate(text.strip(), voice)
        await communicate.save(output_path)
        duration = _get_audio_duration(output_path)
        if duration > 0:
            return duration
    except Exception as e:
        print(f"edge-tts failed: {e}, falling back to gTTS")

    # Fallback to gTTS
    return await _generate_gtts(text.strip(), voice, output_path)


async def _generate_gtts(text: str, voice: str, output_path: str) -> float:
    """Fallback TTS using gTTS."""
    try:
        from gtts import gTTS

        # Extract language from voice name (e.g., "pt-BR-FranciscaNeural" -> "pt")
        lang = "pt"
        if "-" in voice:
            parts = voice.split("-")
            lang = parts[0].lower()

        tld = "com.br" if "pt-BR" in voice else "com"

        def _do_gtts():
            tts = gTTS(text=text, lang=lang, tld=tld)
            tts.save(output_path)

        await asyncio.to_thread(_do_gtts)
        return _get_audio_duration(output_path)
    except Exception as e:
        print(f"gTTS also failed: {e}")
        return 0.0


async def generate_all_tts(
    slides: list[dict], voice: str, temp_dir: str
) -> list[dict]:
    """Generate TTS for all slides. Returns list of {audio_path, audio_duration}."""
    results = []
    for i, slide in enumerate(slides):
        subtitle = slide.get("subtitle", "")
        audio_path = os.path.join(temp_dir, f"tts_{i}.mp3")

        if subtitle.strip():
            duration = await generate_tts(subtitle, voice, audio_path)
            results.append({"audio_path": audio_path, "audio_duration": duration})
        else:
            results.append({"audio_path": None, "audio_duration": 0.0})

    return results


async def list_voices() -> list[dict]:
    """Return available TTS voices."""
    try:
        voices = await edge_tts.list_voices()
        return [
            {
                "name": v["ShortName"],
                "locale": v["Locale"],
                "gender": v["Gender"],
                "friendly_name": v["FriendlyName"],
            }
            for v in voices
        ]
    except Exception:
        # Return a minimal set of gTTS voices as fallback
        return [
            {"name": "pt-BR-gTTS", "locale": "pt-BR", "gender": "Female", "friendly_name": "Google TTS Portuguese (Brazil)"},
            {"name": "en-US-gTTS", "locale": "en-US", "gender": "Female", "friendly_name": "Google TTS English (US)"},
            {"name": "es-ES-gTTS", "locale": "es-ES", "gender": "Female", "friendly_name": "Google TTS Spanish (Spain)"},
        ]


def _get_audio_duration(path: str) -> float:
    """Get audio duration using ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "csv=p=0",
                path,
            ],
            capture_output=True, text=True, timeout=10,
        )
        return float(result.stdout.strip())
    except (ValueError, subprocess.TimeoutExpired):
        return 0.0
