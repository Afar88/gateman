"""Voice: the verdict parents actually listen to.

Deepgram is reached through the Sprites connector when deployed — the key
never enters the Sprite. In local dev, direct env keys are used as fallback.
"""
import os
import json
import base64
import urllib.request

DEEPGRAM_CONNECTOR_BASE = os.environ.get("DEEPGRAM_CONNECTOR_BASE", "")
LOCAL_DG_KEY = os.environ.get("DEEPGRAM_API_KEY", "")


def _base():
    return DEEPGRAM_CONNECTOR_BASE.rstrip("/") or "https://api.deepgram.com"


def _headers():
    if DEEPGRAM_CONNECTOR_BASE:
        return {"Content-Type": "application/json"}
    return {"Content-Type": "application/json", "Authorization": f"Token {LOCAL_DG_KEY}"}


def speak_verdict(result: dict):
    """TTS the voice_summary; returns {'data': base64-mp3, 'format': 'mp3'} or None."""
    text = result.get("voice_summary") or result.get("explanation", "")
    if not text:
        return None
    if not DEEPGRAM_CONNECTOR_BASE and not LOCAL_DG_KEY:
        return None
    try:
        body = json.dumps({"text": text}).encode()
        url = f"{_base()}/v1/speak?model=aura-2-thalia-en"
        headers = dict(_headers())
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=headers)
        with urllib.request.urlopen(req, timeout=40) as resp:
            audio = resp.read()
        return {"data": base64.b64encode(audio).decode(), "format": "mp3"}
    except Exception:
        return None


def transcribe(audio_bytes: bytes, name: str) -> str:
    """STT a forwarded voice note."""
    if not DEEPGRAM_CONNECTOR_BASE and not LOCAL_DG_KEY:
        return ""
    try:
        url = f"{_base()}/v1/listen?model=nova-3&smart_format=true"
        headers = {"Content-Type": "application/octet-stream"}
        if not DEEPGRAM_CONNECTOR_BASE:
            headers["Authorization"] = f"Token {LOCAL_DG_KEY}"
        req = urllib.request.Request(url, data=audio_bytes, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
        return (
            data.get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [{}])[0]
            .get("transcript", "")
        )
    except Exception:
        return ""
