"""Gateman's night duty: while the family sleeps, he studies.

A sprite automation runs this every night. It reads public fraud advisories
(no key needed — public warnings meant for everyone), extracts the scam
patterns with the connector-borne brain, and memorizes them. In the morning
Gateman knows tricks that did not exist when the sun went down.

This is the persistence story made real: the guard never goes off duty,
even when the power is out, even when everyone forgets he is there.
"""
import os
import json
import time
import sqlite3
import urllib.request
from contextlib import closing

from brain import _call_gemini
from memory import ScamMemory, DB_PATH

SOURCES = [
    ("FTC consumer alerts", "https://consumer.ftc.gov/consumer-alerts/feed"),
    ("FBI IC3", "https://www.ic3.gov/PSA/RSS"),
]

EXTRACT_PROMPT = """You are helping a scam-protection guardian learn new tricks.
Below is raw text from a public fraud advisory feed. Extract up to 5 distinct scam patterns
described in it. For each, output a compact JSON object on its own line:
{"kind": "short-category", "summary": "one-sentence description of the trick in plain words", "example_excerpt": "a short example of how the scam message typically reads, under 200 characters"}
Output ONLY the JSON lines, nothing else. If there is nothing new or useful, output nothing.

FEED TEXT:
###
{feed}
###"""


def fetch_feed(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "gateman-study/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = resp.read().decode("utf-8", "replace")
        # crude xml stripping — good enough for pattern extraction
        import re
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s+", " ", text)
        return text[:8000]
    except Exception as e:
        return ""


def already_known(excerpt: str) -> bool:
    if not os.path.exists(DB_PATH):
        return False
    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute("SELECT excerpt FROM patterns ORDER BY id DESC LIMIT 200").fetchall()
    key = excerpt[:80].lower()
    return any((r[0] or "")[:80].lower() == key for r in rows)


def _duty_note(learned: int, trick_names: list) -> str:
    if learned == 0:
        return ("Night duty: studied the new warnings. No new tricks tonight — "
                "the ones I already know are still the ones being used.")
    listing = "; ".join(trick_names[:5])
    plural = "trick" if learned == 1 else "tricks"
    return (f"Night duty: studied the new warnings. Learned {learned} new {plural}: {listing}. "
            "The family is safer tonight.")


def study() -> dict:
    memory = ScamMemory()
    learned = 0
    seen = 0
    trick_names = []
    for name, url in SOURCES:
        feed = fetch_feed(url)
        if not feed:
            continue
        raw = _call_gemini(EXTRACT_PROMPT.replace("{feed}", feed))
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                pat = json.loads(line)
            except Exception:
                continue
            excerpt = pat.get("example_excerpt", "")
            if not excerpt or already_known(excerpt):
                continue
            seen += 1
            memory.remember(excerpt, {
                "verdict": "scam",
                "scam_type": pat.get("kind", "studied"),
                "explanation": pat.get("summary", ""),
            })
            trick_names.append(pat.get("kind", "unknown trick"))
            learned += 1

    # night-duty log the morning briefing can read
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS duty_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, note TEXT)"
        )
        conn.execute(
            "INSERT INTO duty_log(ts,note) VALUES(?,?)",
            (time.time(), _duty_note(learned, trick_names)),
        )
        conn.commit()
    return {"learned": learned, "candidates": seen, "ts": time.time()}


if __name__ == "__main__":
    print(json.dumps(study()))
