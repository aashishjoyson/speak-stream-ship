# Speak, Stream, Ship 🎙️

**Build a real-time voice agent from scratch in 90 minutes.**
You will talk to an AI out loud, make it 3x faster by streaming, give it knowledge with tool calling,
teach it to say "one sec, let me check", and finish by building a **Starbucks barista** that takes
your coffee order by voice.

```
 you speak ──► VAD ──► STT ──► LLM ──► TTS ──► you hear it
              "is      ears    brain   mouth
             someone          (+ tools)
             talking?"
```

Built on [LiveKit Agents](https://docs.livekit.io/agents/) (Python), with free API keys:
Groq (or Gemini) for the brain, **Deepgram Flux** for the ears, Sarvam (or ElevenLabs / Cartesia / Murf) for the mouth.

---

## The plan for today

| # | Challenge | What you do | What you learn |
|---|-----------|-------------|----------------|
| 00 | [Setup](challenges/00-setup/README.md) | clone, install, add keys, run the doctor | how the pieces connect |
| 01 | [First words](challenges/01-first-words/README.md) | talk to the **slow** bot | the pipeline, and why it feels awkward |
| 02 | [Make it fast](challenges/02-make-it-fast/README.md) | flip streaming switches, watch latency drop | streaming, TTFT, TTFB, preemptive generation |
| 03 | [Give it knowledge](challenges/03-give-it-knowledge/README.md) | turn on the FAQ tool | function / tool calling |
| 04 | [Fill the silence](challenges/04-fill-the-silence/README.md) | turn on filler phrases | hiding latency, what runs in parallel |
| 05 | [**Starbucks barista**](challenges/05-starbucks-barista/README.md) | write a prompt + 3 tools | building a real agent end to end |
| 06 | [Bonus](challenges/06-bonus/README.md) | voices, personas, Hindi, phones | where to go next |

Each challenge README has: the goal, the concept in five lines, exactly what to change,
what you should hear, and why it works.

---

## Quick start (about 10 minutes)

> Full step-by-step instructions with screenshots-in-words: **[challenges/00-setup](challenges/00-setup/README.md)**

**1. Install uv** (it installs Python for you)

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```
Close and reopen your terminal afterwards.

**2. Get the code and install dependencies** (start this first, it downloads ~150 MB)

```bash
git clone https://github.com/aashishjoyson/speak-stream-ship.git
cd speak-stream-ship
git switch -c your-name
uv sync
```

**3. Get free API keys** and put them in `.env`

```bash
copy .env.example .env     # Windows
cp .env.example .env       # macOS / Linux
```
You need **one LLM key** ([Groq](https://console.groq.com/keys), or [Gemini](https://aistudio.google.com/apikey))
a **Deepgram key** for the ears ([console.deepgram.com](https://console.deepgram.com), $200 free credit)
and a **Sarvam key** for the mouth ([dashboard.sarvam.ai](https://dashboard.sarvam.ai)).

**4. Pick a LiveKit server** (the real-time "phone line" between you and the agent)

| | Path A: LiveKit Cloud (recommended) | Path B: local server |
|-|-|-|
| Install | nothing | one binary |
| How | sign up free at [cloud.livekit.io](https://cloud.livekit.io), create a project, copy URL + key + secret into `.env` | `brew install livekit` (mac) · `curl -sSL https://get.livekit.io \| bash` (Linux) · [Windows zip](https://github.com/livekit/livekit/releases/latest) then `livekit-server --dev` |
| Bonus | a dashboard of every session | works offline |

**5. Check everything, then run**

```bash
uv run src/doctor.py           # tests your keys with a real TTS -> STT -> LLM round trip
uv run src/agent.py dev        # terminal 1: the agent
uv run src/server.py           # terminal 2: the web page -> open http://localhost:3000
```

**Switches without restarting:** the web page has a *Switches* panel with the same knobs as `.env`
(streaming, FAQ tool, fillers, persona). Tick them, click **Start talking**, and that conversation uses them.
`.env` is just the starting point; the terminal prints which switches each conversation got.

No server at all, or the network is fighting you? Talk to it right in the terminal:

```bash
uv run src/agent.py console
```

---

## What is in this repo

```
src/
  agent.py        the agent: session wiring, the FAQ tool, personas        <- start reading here
  pipeline.py     the engine room: streaming switches + filler phrases (LLM / TTS nodes)
  slow_mode.py    the deliberately slow, non-streaming versions (challenge 01)
  providers.py    ears / brain / mouth factories: swap providers from .env
  latency.py      measures every turn and prints the latency table
  barista.py      challenge 05: your Starbucks barista (TODOs inside)
  tools/          faq.py (knowledge lookup), menu.py (prices + orders, done for you)
  prompts/        the system prompts: receptionist.md, barista.md
  server.py       serves the web page + signs LiveKit access tokens
  doctor.py       checks your setup and explains every error
web/              the talk page: live transcript, agent state, latency chart
data/             faq.json (hackathon FAQ), menu.json (coffee menu)
challenges/       one README per challenge
solutions/        reference solution for the barista (try first!)
docs/             architecture, glossary, troubleshooting
scripts/          smoke_test.py: a robot that talks to your agent
tests/            unit tests: uv run python -m pytest
```

## When something breaks

1. Run `uv run src/doctor.py`. It prints a fix for every failure.
2. Check [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) (sorted by the error message you see).
3. Fall back to `uv run src/agent.py console`.

## Learn more

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): what happens between your question and the answer
- [docs/GLOSSARY.md](docs/GLOSSARY.md): every term from today in plain English
- [LiveKit Agents docs](https://docs.livekit.io/agents/)

MIT licensed. Fork it, break it, ship something with it.
