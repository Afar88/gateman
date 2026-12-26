"""Gateman — the scam shield for your parents.

Personal agent running on a Fly.io Sprite. All third-party calls go through
Sprites connectors: the keys never exist inside this machine.
"""
import os
import time
import json
import sqlite3
import hashlib
from contextlib import closing

from fastapi import FastAPI, Request, UploadFile, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from brain import analyze_message
from memory import ScamMemory
from voice import speak_verdict, transcribe

DB_PATH = os.environ.get("GATEMAN_DB", "/home/sprite/gateman-data/gateman.db")

app = FastAPI(title="Gateman")
memory = ScamMemory()


def db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS checks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL, channel TEXT, excerpt TEXT,
            verdict TEXT, confidence REAL, explanation TEXT, advice TEXT, redflags TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS patterns(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL, kind TEXT, summary TEXT, excerpt TEXT
        )"""
    )
    return conn


@app.get("/", response_class=HTMLResponse)
async def landing():
    static = os.path.join(os.path.dirname(__file__), "static", "landing.html")
    return FileResponse(static)


@app.get("/app", response_class=HTMLResponse)
async def home():
    static = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(static)


@app.get("/proof.html", response_class=HTMLResponse)
async def proof():
    static = os.path.join(os.path.dirname(__file__), "static", "proof.html")
    return FileResponse(static)


@app.post("/api/check")
async def check(request: Request):
    body = await request.json()
    text = (body.get("message") or "").strip()
    if not text:
        return JSONResponse({"error": "empty message"}, status_code=400)
    if len(text) > 20000:
        text = text[:20000]

    prior = memory.find_similar(text)
    result = analyze_message(text, prior_patterns=prior)

    if result.get("verdict") in ("scam", "suspicious"):
        memory.remember(text, result)

    with closing(db()) as conn:
        conn.execute(
            "INSERT INTO checks(ts,channel,excerpt,verdict,confidence,explanation,advice,redflags) VALUES(?,?,?,?,?,?,?,?)",
            (
                time.time(),
                body.get("channel", "web"),
                text[:300],
                result.get("verdict", "unclear"),
                float(result.get("confidence", 0)),
                result.get("explanation", ""),
                result.get("advice", ""),
                json.dumps(result.get("red_flags", [])),
            ),
        )
        conn.commit()

    audio = None
    if body.get("voice", True):
        audio = speak_verdict(result)

    return {"result": result, "audio": audio, "memory_hits": len(prior)}


@app.post("/api/check-voice")
async def check_voice(file: UploadFile):
    audio_bytes = await file.read()
    text = transcribe(audio_bytes, file.filename or "voice.webm")
    if not text:
        return JSONResponse({"error": "could not transcribe"}, status_code=422)
    prior = memory.find_similar(text)
    result = analyze_message(text, prior_patterns=prior)
    if result.get("verdict") in ("scam", "suspicious"):
        memory.remember(text, result)
    audio = speak_verdict(result)
    return {"transcript": text, "result": result, "audio": audio, "memory_hits": len(prior)}


@app.get("/api/duty")
def duty_log():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS duty_log (ts REAL, note TEXT)")
        rows = conn.execute("SELECT ts, note FROM duty_log ORDER BY ts DESC LIMIT 20").fetchall()
    return [{"ts": r[0], "note": r[1]} for r in rows]


@app.get("/api/history")
async def history():
    with closing(db()) as conn:
        rows = conn.execute(
            "SELECT ts,verdict,confidence,excerpt FROM checks ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return {
        "checks": [
            {"ts": r[0], "verdict": r[1], "confidence": r[2], "excerpt": r[3]}
            for r in rows
        ]
    }


@app.get("/api/health")
async def health():
    return {"status": "on duty", "ts": time.time()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
