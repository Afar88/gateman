import json, datetime

try:
    rows = json.load(open('duty.json'))
except Exception:
    rows = []

lines = ["# NIGHT-DUTY.md — the guard's learning journal",
         "",
         "Every night at 2am, the Gateman sprite wakes itself, reads the day's fraud",
         "advisories (FTC, FBI IC3), extracts the new scam tricks, and writes them into",
         "its long-term memory. This journal is transcribed from the sprite's own public",
         "logbook (`/api/duty`) by GitHub Actions — the timestamps below are written by",
         "the agent, the commit timestamps are written by GitHub. Neither can be faked by us.",
         ""]
if not rows:
    lines.append("_The logbook is quiet — either the sprite is sleeping off-duty or no shift has run yet._")
for r in rows:
    ts = datetime.datetime.utcfromtimestamp(r["ts"]).strftime("%Y-%m-%d %H:%M UTC")
    lines.append(f"## {ts}")
    lines.append("")
    lines.append(r["note"])
    lines.append("")
open("NIGHT-DUTY.md", "w").write("\n".join(lines))
