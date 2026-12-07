# Troubleshooting (find your error message)

**First move, always:** `uv run src/doctor.py`. It checks Python, `.env`, the LiveKit server, and does a real
TTS → STT → LLM round trip, then prints a fix for each failure.
**Escape hatch:** `uv run src/agent.py console` needs no LiveKit server and no browser.

---

## Install problems

### uv not found
`uv : The term 'uv' is not recognized` / `command not found: uv`
- Close **all** terminals (and VS Code) and open a new one. The installer updated PATH, but only new terminals see it.
- Still missing? Windows: run `%USERPROFILE%\.local\bin\uv.exe --version`. If that works, use the full path
  or add the folder to PATH. Any OS: `pip install uv` also works.

### PowerShell: running scripts is disabled
`... cannot be loaded because running scripts is disabled on this system`
- Use the exact install command with `-ExecutionPolicy ByPass`, or run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### uv sync is slow or fails halfway
`Failed to download ...` / timeouts
- Wifi congestion. Run `uv sync` again: it resumes. Try a phone hotspot if the campus network blocks PyPI.
- `No solution found` with Python 3.10: delete `.venv` and run `uv sync` (uv will fetch Python 3.12).

### An Application Control policy has blocked this file
Windows **Smart App Control** blocks unsigned programs (`livekit-server.exe`, sometimes `pytest.exe`).
- For the LiveKit server: use **LiveKit Cloud** (Path A in challenge 00).
- For tests: run `uv run python -m pytest` instead of `pytest`.
- Do **not** turn Smart App Control off just for this workshop (it can't be turned back on without a reset).

---

## Key / provider problems

### 401 / 403 / invalid API key
- Re-copy the key into `.env`: no quotes, no spaces, no trailing characters. The variable names must match `.env.example`.
- Make sure the file is called `.env`, not `.env.txt` (Windows hides extensions; check with `dir`).

### 429 / RESOURCE_EXHAUSTED / quota
Gemini's free tier has small per-minute and per-day limits.
- Set `LLM_PROVIDER=groq` (and `GROQ_API_KEY`), then restart. Groq's free tier is generous and very fast.
- Or wait a minute; per-minute limits reset quickly.

### 402 / credits exhausted / insufficient balance
The provider's free credits ran out. Switch provider (e.g. `STT_PROVIDER=deepgram`, `TTS_PROVIDER=cartesia`)
or create a new free account.

### 404 model not found
You set `LLM_MODEL` to a name that doesn't exist. Delete the line to use the default.

### "Setup problem: gemini needs an API key..."
The agent checks keys at startup. Add the key it names to `.env`.

---

## Connection problems

### No LiveKit server on ws://localhost:7880 / connection refused
- Local path: start `livekit-server --dev` in its own terminal and leave it running.
- Cloud path: `LIVEKIT_URL` must start with `wss://` and match your project exactly.

### Web page: "Waiting for the agent to join..." forever
- Is `uv run src/agent.py dev` running, with no red errors? Look for `registered worker` in its output.
- The agent and the web page must use the **same** LiveKit URL/key/secret (both read `.env`).
- Restart the agent after editing `.env`.

### Web page: "Microphone blocked"
Click the lock / tune icon in the address bar → Microphone → Allow, then reload. Use `http://localhost:3000`
(not your IP address): browsers only allow mics on `localhost` or `https`.

### Connected, but no audio from the agent
- Check the system output device and volume, and close Zoom/Meet (they can grab the audio device).
- Campus or office networks sometimes block **UDP**. LiveKit falls back to TCP on port 7881 locally;
  in that case try LiveKit Cloud, or a phone hotspot, or console mode.

### Port 3000 busy
`Port 3000 is busy` → add `WEB_PORT=3001` to `.env` and open `http://localhost:3001`.

---

## Behaviour problems

### The agent hears itself / interrupts itself
Use headphones. Laptop speakers feed back into the mic; the browser's echo cancellation helps but isn't perfect.

### The agent cuts me off when I pause
Endpointing is a silence timer. Speak in full sentences, or look at `turn_handling` → `endpointing.min_delay`.

### The agent reads markdown or lists aloud ("asterisk asterisk")
Your prompt must say: plain spoken English, no lists, no markdown, one or two sentences.

### The tool is never called
- Is `ENABLE_FAQ_TOOL=true`, and did you restart?
- Make the docstring describe **when** to use it, and say in the prompt "ALWAYS use lookup_faq for event questions".

### Barista says "TODO: not implemented"
That is the challenge 05 skeleton talking. Implement the TODOs in `src/barista.py` (or compare with `solutions/`).

### Windows: weird characters / UnicodeEncodeError in the terminal
Use Windows Terminal or the VS Code terminal. The agent already switches stdout to UTF-8.
