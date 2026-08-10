"""Optional voice support. Failures here never break the rest of the app."""
import base64

import httpx

from ..core.config import settings


class VoiceError(Exception):
    pass


def transcribe(audio_base64: str) -> str:
    """Send audio to a Whisper-compatible server (whisper.cpp or faster-whisper HTTP)."""
    if not audio_base64:
        raise VoiceError("No audio provided")
    try:
        audio = base64.b64decode(audio_base64)
    except Exception:
        raise VoiceError("Invalid audio data")
    try:
        resp = httpx.post(
            f"{settings.WHISPER_BASE_URL}/inference",
            json={"data": base64.b64encode(audio).decode(), "response_format": "json"},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("text", "").strip()
    except Exception as exc:
        raise VoiceError(f"Whisper unavailable: {exc}")


def speak(text: str) -> bytes | None:
    """Request TTS audio from a Piper HTTP server."""
    if not text.strip():
        return None
    try:
        resp = httpx.post(
            f"{settings.PIPER_BASE_URL}/tts",
            json={"text": text},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.content
    except Exception:
        return None


def status() -> dict:
    whisper = _ping(settings.WHISPER_BASE_URL + "/health")
    piper = _ping(settings.PIPER_BASE_URL + "/health")
    return {
        "whisper_available": whisper,
        "piper_available": piper,
        "transcribe": whisper,
        "speak": piper,
    }


def _ping(url: str) -> bool:
    try:
        r = httpx.get(url, timeout=3)
        return r.status_code < 500
    except Exception:
        return False
