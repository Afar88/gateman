"""Gateman's brain: plain-language scam analysis.

The LLM is reached through the Sprites connector gateway when running on a
Sprite (the key never enters the machine). For local development only, a
direct key may be used via env — never in the deployed Sprite.
"""
import os
import json
import urllib.request

GATEWAY = os.environ.get("CONNECTOR_GATEWAY", "http://sprite.internal")
GEMINI_CONNECTOR_BASE = os.environ.get("GEMINI_CONNECTOR_BASE", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")

# Local-dev fallback only. The deployed Sprite never carries a key.
LOCAL_KEY = os.environ.get("GEMINI_API_KEY", "")

PROMPT = """You are Gateman, a patient and loving guardian who protects elderly parents from scams.
A suspicious message has been forwarded to you. Analyze it with expert care, then explain
your verdict the way you would to a kind grandmother who is not technical, who may be worried,
and who deserves respect and never condescension.

Known scam patterns to consider: bank phishing (fake "account locked/BVN needed" alerts),
fake bank transfer alerts, investment doubling schemes, romance scams, fake grandchildren in
emergencies, inheritance/lottery (419) scams, SIM-swap setups, fake job offers, impersonated
pastors or community leaders, fake delivery fees, crypto doubling, "urgent" payment requests,
fake charity appeals, government grant scams, airtime/data resale fraud.

{prior}

MESSAGE TO ANALYZE:
\"\"\"
{message}
\"\"\"

Respond with ONLY a JSON object, no other text:
{{
  "verdict": "scam" | "suspicious" | "safe" | "unclear",
  "confidence": 0.0-1.0,
  "explanation": "2-4 sentences in the simplest possible warm language, as if speaking to your grandmother. No jargon. Say exactly WHY this is or is not dangerous.",
  "advice": "1-2 sentences: exactly what she should do now, step by step, gently.",
  "red_flags": ["short list of specific warning signs found, in simple words"],
  "scam_type": "one-word category if scam/suspicious, else empty string",
  "voice_summary": "the explanation+advice rewritten as one short warm spoken paragraph (for text-to-speech), max 45 words, no lists"
}}"""


def analyze_message(text: str, prior_patterns=None) -> dict:
    prior = ""
    if prior_patterns:
        lines = "\n".join(
            f"- ({p['kind']}) {p['summary']}" for p in prior_patterns[:5]
        )
        prior = f"You have seen these similar scam patterns before:\n{lines}\n"

    prompt = PROMPT.format(prior=prior, message=text)
    try:
        raw = _call_gemini(prompt)
    except Exception:
        return {
            "verdict": "unclear",
            "confidence": 0.0,
            "explanation": "I am a little overwhelmed just now — many people are asking me questions at once. Please try again in one minute; I will be right here at the gate.",
            "advice": "Until someone checks it, do not reply, do not click any link, and do not send money.",
            "red_flags": [],
            "scam_type": "",
            "voice_summary": "I am a little overwhelmed just now. Please try again in one minute. Until then, do not reply and do not send any money.",
        }
    return _parse(raw)


def _call_gemini(prompt: str) -> str:
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4096},
    }).encode()

    if GEMINI_CONNECTOR_BASE:
        # On-Sprite path: through the connector gateway, key held outside.
        url = f"{GEMINI_CONNECTOR_BASE}/v1beta/models/{GEMINI_MODEL}:generateContent"
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "x-goog-api-key": LOCAL_KEY},
        )

    import time as _time
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 429 and attempt < 2:
                _time.sleep(18 * (attempt + 1))
                continue
            raise
    raise last_err


def _parse(raw: str) -> dict:
    try:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        out = json.loads(raw[start:end])
        out.setdefault("verdict", "unclear")
        out.setdefault("confidence", 0.5)
        out.setdefault("red_flags", [])
        return out
    except Exception:
        return {
            "verdict": "unclear",
            "confidence": 0.0,
            "explanation": "I could not read this one properly. Please try again, or ask someone you trust to look at it with you.",
            "advice": "Do not reply to the message, do not click anything in it, and do not send any money until someone checks it.",
            "red_flags": [],
            "scam_type": "",
            "voice_summary": "I could not read this one properly. Please do not reply or send money until someone you trust checks it with you.",
        }
