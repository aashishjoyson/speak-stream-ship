# 00 · Setup

**Goal:** the doctor says "All good!" and you can hear the agent say hello.

Do the steps in order. Start step 2 early, because the download runs while you sign up for keys.

---

## 1. Install the tools

| Tool | Why | Install |
|------|-----|---------|
| **git** | to get the code | Windows: [git-scm.com](https://git-scm.com/download/win) · mac: `xcode-select --install` |
| **uv** | installs Python + all libraries in one command | see below |
| **Chrome or Edge** | the talk page needs a mic-friendly browser | probably already there |

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Close the terminal and open a new one**, then check: `uv --version`.
(If it still says "not recognized", see [TROUBLESHOOTING](../../docs/TROUBLESHOOTING.md#uv-not-found).)

## 2. Clone, branch, install

```bash
git clone https://github.com/aashishjoyson/speak-stream-ship.git
cd speak-stream-ship
git switch -c your-name          # your own branch: experiment freely
uv sync                          # creates .venv and installs everything (~150 MB, 1-3 min)
```

**What just happened?** `uv sync` read `pyproject.toml`, downloaded Python 3.12 if you didn't have it,
created an isolated environment in `.venv/`, and installed the exact versions pinned in `uv.lock`.
Everyone in the room now has identical libraries, so we all get the same errors (and the same fixes).

## 3. Get your free API keys

Copy the template first:

```bash
copy .env.example .env     # Windows
cp .env.example .env       # macOS / Linux
```

Open `.env` in your editor and paste keys **without quotes or spaces**.

| Job | Default provider | Get a key | Free? |
|-----|------------------|-----------|-------|
| Brain (LLM) | **Groq** `GROQ_API_KEY` | [console.groq.com/keys](https://console.groq.com/keys) → *Create API Key* | yes, no card, first word in ~0.2 s |
| Brain (optional) | **Gemini** `GOOGLE_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | yes, Google login, no card |
| Ears (STT) | **Deepgram Flux** `DEEPGRAM_API_KEY` | [console.deepgram.com](https://console.deepgram.com) → API Keys → Create | $200 free credit, no card |
| Mouth (TTS) | **Sarvam** `SARVAM_API_KEY` | [dashboard.sarvam.ai](https://dashboard.sarvam.ai) → API keys | free signup credits |

Optional swaps (only if you want to experiment): Sarvam for STT (`STT_PROVIDER=sarvam`), ElevenLabs,
Cartesia, Murf (TTS free tiers). Change `STT_PROVIDER` / `TTS_PROVIDER` and add the key.

> **Tip:** every student needs their **own** keys: free limits are per account, so a shared key hits `429`
> for everyone within minutes. To try Gemini instead, set `LLM_PROVIDER=gemini` and add `GOOGLE_API_KEY`.

## 4. Choose your LiveKit server

LiveKit is the real-time layer: it carries your microphone audio to the agent and the agent's voice
back to you, over **WebRTC** (the same tech as Google Meet).

### Path A: LiveKit Cloud (recommended, nothing to install)
1. Sign up at [cloud.livekit.io](https://cloud.livekit.io) (free, GitHub/Google login).
2. Create a project → **Settings → API keys** → create a key.
3. Put the three values in `.env`:
   ```
   LIVEKIT_URL=wss://your-project.livekit.cloud
   LIVEKIT_API_KEY=API...
   LIVEKIT_API_SECRET=...
   ```

### Path B: local server
- macOS: `brew install livekit`
- Linux: `curl -sSL https://get.livekit.io | bash`
- Windows: download `livekit_*_windows_amd64.zip` from
  [github.com/livekit/livekit/releases/latest](https://github.com/livekit/livekit/releases/latest), unzip,
  and run it from that folder.

Then, in its own terminal: `livekit-server --dev` and keep the default `.env` values
(`ws://localhost:7880`, `devkey`, `secret`).

> Windows says **"An Application Control policy has blocked this file"**? That is Smart App Control
> blocking unsigned programs. Use Path A instead; nothing else needs to change.

## 5. Run the doctor

```bash
uv run src/doctor.py
```

It makes the TTS speak a sentence, feeds that audio to the STT, and asks the LLM a question:
a real round trip through all three providers. Every `FAIL` line comes with a fix.

## 6. Say hello 👋

Terminal 1:
```bash
uv run src/agent.py dev
```
Terminal 2:
```bash
uv run src/server.py
```
Open **http://localhost:3000**, click **Start talking**, allow the microphone, and say
*"Hi, what is this event about?"*

No luck with the browser or the server? This always works:
```bash
uv run src/agent.py console
```

✅ **Done when:** the agent greets you and replies (slowly, which is the point of challenge 01).
