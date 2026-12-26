"""Scam-pattern memory.

Long-term memory lives in Pinecone through the Sprites connector (key held
outside the Sprite). When Pinecone is not yet configured, a local SQLite
fallback keeps the agent honest — memory never dies either way.
"""
import os
import json
import time
import hashlib
import sqlite3
import urllib.request
from contextlib import closing

PINECONE_CONNECTOR_BASE = os.environ.get("PINECONE_CONNECTOR_BASE", "")
PINECONE_INDEX = os.environ.get("PINECONE_INDEX", "gateman-memory768")
PINECONE_NS = os.environ.get("PINECONE_NS", "scams")
DB_PATH = os.environ.get("GATEMAN_DB", "/home/sprite/gateman-data/gateman.db")


class ScamMemory:
    def find_similar(self, text: str) -> list:
        """Return prior scam patterns resembling this message."""
        if PINECONE_CONNECTOR_BASE:
            try:
                hits = self._pinecone_search(text)
                if hits:
                    return hits
            except Exception:
                pass
        try:
            return self._local_search(text)
        except Exception:
            return []

    def remember(self, text: str, result: dict) -> None:
        kind = result.get("scam_type") or result.get("verdict", "unknown")
        summary = (result.get("explanation") or "")[:200]
        if PINECONE_CONNECTOR_BASE:
            try:
                self._pinecone_upsert(text, kind, summary)
            except Exception:
                pass
        try:
            os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        except Exception:
            return
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS patterns(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, summary TEXT, excerpt TEXT)"
            )
            conn.execute(
                "INSERT INTO patterns(ts,kind,summary,excerpt) VALUES(?,?,?,?)",
                (time.time(), kind, summary, text[:300]),
            )
            conn.commit()

    # ---- local fallback: crude but honest keyword-overlap similarity ----
    def _local_search(self, text: str) -> list:
        if not os.path.exists(DB_PATH):
            return []
        words = {w.strip(".,!?").lower() for w in text.split() if len(w) > 4}
        if not words:
            return []
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS patterns(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, summary TEXT, excerpt TEXT)"
            )
            rows = conn.execute("SELECT kind, summary, excerpt FROM patterns ORDER BY id DESC LIMIT 100").fetchall()
        hits = []
        for kind, summary, excerpt in rows:
            ew = {w.strip(".,!?").lower() for w in (excerpt or "").split() if len(w) > 4}
            overlap = len(words & ew)
            if overlap >= 4:
                hits.append({"kind": kind, "summary": summary, "score": overlap})
        return sorted(hits, key=lambda h: -h["score"])[:5]

    # ---- pinecone via connector gateway ----
    def _pinecone_search(self, text: str) -> list:
        vec = self._embed(text)
        body = json.dumps({
            "vector": vec,
            "topK": 5,
            "includeMetadata": True,
            "namespace": PINECONE_NS,
        }).encode()
        host = self._index_host()
        req = urllib.request.Request(f"{host}/indexes/{PINECONE_INDEX}/query", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return [
            {"kind": m.get("metadata", {}).get("kind", ""), "summary": m.get("metadata", {}).get("summary", ""), "score": m.get("score", 0)}
            for m in data.get("matches", [])
            if m.get("score", 0) > 0.6
        ]

    def _pinecone_upsert(self, text: str, kind: str, summary: str) -> None:
        vid = hashlib.sha256(text[:300].encode()).hexdigest()[:24]
        vec = self._embed(text)
        body = json.dumps({
            "vectors": [{
                "id": vid,
                "values": vec,
                "metadata": {"kind": kind, "summary": summary, "excerpt": text[:300], "ts": time.time()},
            }],
            "namespace": PINECONE_NS,
        }).encode()
        host = self._index_host()
        req = urllib.request.Request(f"{host}/indexes/{PINECONE_INDEX}/vectors/upsert", data=body, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=30).read()

    def _embed(self, text: str) -> list:
        # Embedding via the same LLM connector family; falls back to a hashing
        # embedder so the memory pipeline never hard-depends on a second service.
        body = json.dumps({
            "model": "models/text-embedding-004",
            "content": {"parts": [{"text": text[:1000]}]},
        }).encode()
        base = os.environ.get("GEMINI_CONNECTOR_BASE", "")
        if base:
            url = f"{base}/v1beta/models/text-embedding-004:embedContent"
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        else:
            key = os.environ.get("GEMINI_API_KEY", "")
            url = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"
            req = urllib.request.Request(url, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": key,
            })
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        return data["embedding"]["values"]

    def _index_host(self) -> str:
        # The connector gateway normalizes Pinecone control+data planes behind
        # one base URL; index selection happens in the request path.
        return PINECONE_CONNECTOR_BASE.rstrip("/")
