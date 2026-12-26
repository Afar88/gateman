# Gateman

**The guard at the gate who never sleeps — even when your power does.**

Gateman is a personal agent that protects your parents and grandparents from scams. In Nigerian homes, the gateman is the trusted guard at the compound gate: he knows everyone, screens every visitor, and nothing reaches the family without passing him first. Gateman does the same for the messages that reach the people you love.

## The problem

Every family with aging parents lives in fear of the same phone call: *"Mom wired money to someone."* Scams arrive as texts, emails, and voice notes — urgent bank alerts, fake grandchildren in trouble, too-good investment offers. Parents can't tell them apart, and their busy children can't always be there to check.

## How it works

1. Mom receives a suspicious message — she forwards it to Gateman (paste it, forward the email, or send a voice note)
2. Gateman reads it the way a patient, loving child would — checks it against every scam pattern it has ever seen, then explains the verdict **in plain language she understands**, with a gentle voice note she can listen to
3. If it's a scam, Gateman remembers the pattern forever. The next time anyone in the family sees something similar, the answer comes faster

## Why a Sprite

Gateman never sleeps, never gets impatient, and never goes dark. Power cuts, dead phones, bad internet — the things that interrupt every other protection — don't touch it. It lives on its own small computer in the cloud, always on duty, and it costs pennies because it sleeps between visitors.

## Keys it can use but never see

Gateman calls outside services through Sprites connectors. The keys live outside its computer entirely — even if someone tricked the agent, there is nothing to steal.

## Built with

- **Fly.io Sprites** — the agent's persistent home
- **Sprites connectors** — Deepgram (voice warnings + voice-note transcription), Pinecone (scam-pattern memory), AgentMail (forwarded emails)
- Built during Fly.io Hack-mas 2026 (Dec 26 – Jan 1)

## Architecture

```
Mom's message ──▶ Gateman (Sprite) ──▶ analysis (LLM, plain-language explainer)
                      │                       │
                      ├─▶ Pinecone memory ◀───┘  (every scam pattern it has ever met)
                      ├─▶ Deepgram             (speaks the verdict aloud; hears voice notes)
                      └─▶ AgentMail            (the forward-to gateman@ inbox)
```
