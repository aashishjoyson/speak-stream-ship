# Architecture: from your question to the answer

## The big picture

```mermaid
flowchart LR
    subgraph Browser["Your browser (web/)"]
        MIC[🎤 Microphone] --> PUB[WebRTC publish]
        SUB[WebRTC subscribe] --> SPK[🔊 Speaker]
        UI[Transcript + latency chart]
    end
    TOK[src/server.py<br/>signs access token] -. JWT .-> Browser
    subgraph LK["LiveKit server (SFU)"]
        ROOM[(Room)]
    end
    PUB -- "Opus audio, 20 ms packets, UDP" --> ROOM
    ROOM --> SUB
    subgraph Agent["Your agent (src/agent.py)"]
        VAD[VAD<br/>silero, local] --> STT[STT<br/>Deepgram Flux / Sarvam]
        STT --> LLM[LLM<br/>Gemini / Groq]
        LLM <--> TOOLS[Tools<br/>lookup_faq, add_drink...]
        LLM --> TTS[TTS<br/>Sarvam / ElevenLabs / ...]
    end
    ROOM -- user audio --> VAD
    TTS -- agent audio --> ROOM
    Agent -- "transcripts (lk.transcription)<br/>latency (data topic)" --> ROOM --> UI
```

## One turn, step by step

| # | Step | Where | Typical time (streaming) |
|---|------|-------|---------------------------|
| 1 | Mic captures audio, browser encodes 20 ms **Opus** packets | browser | continuous |
| 2 | Packets travel over **WebRTC (UDP)** to the LiveKit room | network | 20–80 ms |
| 3 | The agent receives the frames, **VAD** marks speech start and end | agent (local CPU) | ~1 ms per frame |
| 4 | **STT** (Deepgram Flux) streams partial transcripts while you speak | provider (WebSocket) | final ~100–300 ms after you stop |
| 5 | **End of turn**: Flux reads the words + the pause → "the user is done" | provider / agent | 200–600 ms |
| 6 | **LLM** gets system prompt + history + your text, streams tokens | provider (HTTPS stream) | TTFT 200–600 ms |
| 6b | (maybe) the LLM asks for a **tool** → our code runs it → LLM again | agent + provider | +0.5–2 s |
| 7 | Text is cut into sentences → **TTS** streams audio for sentence 1 | provider (WebSocket) | TTFB 150–400 ms |
| 8 | Audio frames are published back into the room → your speaker | network | 20–80 ms |

**Perceived latency** = steps 5 + 6 + 7 + network ≈ **0.8–1.5 s** with streaming.
Without streaming, steps 4, 6 and 7 must finish *completely* first: 3–6 s.

## Why each piece exists

| Piece | Why it exists |
|-------|---------------|
| **WebRTC** | built for real-time media: UDP (a late packet is skipped, not re-sent), jitter buffers, echo cancellation, Opus codec |
| **LiveKit server (SFU)** | routes media between participants, so the agent is "just another participant" in a room |
| **Access token (JWT)** | proves the browser may join a room without exposing the API secret |
| **VAD** | cheap local model that ignores silence and noise: we only pay STT for real speech, and know when you stop |
| **STT** | turns sound into words (an acoustic model + a language model) |
| **LLM** | understands the words and decides what to say, or which tool to call |
| **Tools** | facts and actions come from code and data, not the model's memory |
| **TTS** | turns the reply into natural speech |
| **Fillers** | hide tool latency from the human |

## Where the code lives

| Concern | File |
|---------|------|
| Session wiring, tools, personas | `src/agent.py` |
| Streaming vs non-streaming nodes, fillers | `src/pipeline.py`, `src/slow_mode.py` |
| Provider choice | `src/providers.py` |
| Latency measurement | `src/latency.py` |
| Barista tools + order logic | `src/barista.py`, `src/tools/menu.py` |
| Browser client | `web/app.js` |
| Token server | `src/server.py` |
