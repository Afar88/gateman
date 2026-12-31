<div align="center">

# 🏮 Gateman

**The guard at the gate who never sleeps — even when your power does.**

*A scam-protection agent for aging parents — and the first agent that **learns new scams while you sleep**.*

</div>

- **Live:** [gateman-camog.sprites.app](https://gateman-camog.sprites.app) — paste a scam, watch him work
- **Proof he studies at night:** [the night-duty log](https://gateman-camog.sprites.app/proof.html) (written by the agent himself) and [`NIGHT-DUTY.md`](NIGHT-DUTY.md) (transcribed into this repo by GitHub Actions, timestamped by GitHub)
- **Demo film:** [watch the 79-second film on YouTube](https://www.youtube.com/watch?v=vzDXEKDPDtU) — narrated entirely in the product's own voice. Also on the [launch thread on X](https://x.com/aviehub/status/2136903635493921115)

## For the judges: two minutes with Gateman

**1. Open the gate** — [gateman-camog.sprites.app](https://gateman-camog.sprites.app) — the landing page tells you the story, then *Open the gate* takes you into the app.

**2. Paste a scam** — or tap one of the four preloaded real scam shapes (fake bank alert, the soldier with $2.4M, the prize win, the OTP fraud). The fake GTBank alert is the classic.

![the app at rest](docs/img/ui-home.png)

**3. Watch the verdict land** — a clear stamp, a plain-words explanation written the way a patient son would explain it to his mother — and a **play button that speaks the warning aloud** in a warm voice (Deepgram).

![a verdict: scam](docs/img/ui-verdict.png)

**4. Check his memory** — paste a *similar but reworded* scam. Gateman tells you he has seen this trick before. That recall is Pinecone — every scam he has ever met, searchable by meaning.

![verdict card with a memory hit](docs/img/ui-card.png)

**5. Read his night-duty logbook** — [proof.html](https://gateman-camog.sprites.app/proof.html) — entries written by the agent himself at 2am, then transcribed into [`NIGHT-DUTY.md`](NIGHT-DUTY.md) by GitHub Actions, so every learning night carries a timestamp nobody can fake.

![the night-duty log](docs/img/ui-proof.png)

Everything you just touched runs on one Sprite: the app, the memory, the voice, the night shift — and not a single key exists inside the machine.

## The invention: night duty

Every other agent is frozen the day it ships. Gateman is not.

Every night at 2am, while the family sleeps, the sprite **wakes itself** (Fly.io Sprites automations). Gateman reads the day's fraud advisories — FTC consumer alerts, FBI IC3 — extracts the new scam tricks with his own brain, and writes them into long-term memory. By morning, he knows scams that did not exist the night before.

```
02:00 — gateman wakes himself
02:01 — reading tonight's fraud advisories
02:04 — extracting the new tricks…
02:06 — memory updated. back to sleep. the gate stays watched.
```

This is not a render. It ran tonight — [read the logbook](https://gateman-camog.sprites.app/proof.html).

## The problem

Every family with aging parents lives in fear of the same phone call: *"Mom wired money to someone."* Scams arrive as texts, emails, and voice notes — urgent bank alerts, fake prizes, too-good investments, impersonated bank staff. Parents can't tell them apart, and their children can't always be there to check.

## How it works

1. Mom receives a suspicious message — paste it in, or send the **voice note itself** (scams increasingly arrive as audio)
2. Gateman checks it against every scam pattern he has ever seen, then explains the verdict **the way a patient son would** — in plain words, and in a warm spoken voice she can simply listen to
3. If it's a scam, Gateman remembers the pattern forever. The next time anything similar arrives, he recognizes it instantly — and tells you so

## Why a Sprite — the sponsor is the product

| Sprites primitive | What it means for your mother |
|---|---|
| **Persistent computer** | The guard never goes dark. Power cuts, dead phones, bad internet — the things that interrupt every other protection — don't reach him. Pennies a month, sleeping between visitors. |
| **Connectors** | *A guard with nothing to steal.* Every key lives in the connector vault outside his computer. He can use them; he can never see them. Even a prompt-injected Gateman has empty pockets. |
| **Automations** | *The invention.* The cron that wakes him at 2am is what makes him the only agent in this hackathon that teaches itself while everyone sleeps. |

## Built with

- **Fly.io Sprites** — the agent's persistent home, zero ops, systemd service, public URL
- **Sprites connectors** — Gemini (the brain), Deepgram (voice warnings out + voice-note transcription in), Pinecone (long-term scam-pattern memory)
- **Sprites automations** — the 2am night-duty study loop
- All free tier. Built entirely within Fly.io Hack-mas 2026 (Dec 26 – Jan 1).

## Architecture

```
Mom's message ──▶ Gateman (Sprite, FastAPI) ──▶ Gemini via connector — plain-language verdict
                      │                              │
                      ├─▶ Pinecone memory ◀──────────┘  (every trick he has ever met — semantic recall)
                      ├─▶ Deepgram                      (speaks the verdict aloud; transcribes voice notes in)
                      └─▶ 2am automation ──▶ study.py ──▶ FTC/IC3 feeds ──▶ new tricks ──▶ memory
```

## Run it

The deployed instance is the product — [open the gate](https://gateman-camog.sprites.app/app). To run your own: deploy `app/` to any Python 3.11+ host with `uvicorn server:app`, set `GEMINI_CONNECTOR_BASE` / `DEEPGRAM_CONNECTOR_BASE` / `PINECONE_CONNECTOR_BASE` to connector gateways (or run without them for a degraded local-memory, text-only mode). `app/study.py` is the night-duty routine — schedule it however you like; on Sprites it's one `fly sprites automations create` command.

MIT licensed. Built with love in Lagos. 🇳🇬
