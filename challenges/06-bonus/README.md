# 06 · Bonus: make it yours

Pick any of these. Each one takes 2–15 minutes.

## Change the voice
Set `TTS_VOICE` in `.env`:
- Sarvam `bulbul:v3`: try speaker names from the [Sarvam docs](https://docs.sarvam.ai), e.g. `TTS_VOICE=shubh`
- ElevenLabs: a voice id from your voice library
- Cartesia / Murf: a voice id from their dashboards

Or swap the whole provider: `TTS_PROVIDER=elevenlabs` (plus its key). Compare **TTS 1st audio** in the latency table.

## Change the brain
`LLM_PROVIDER=groq` and compare **LLM 1st token** against Gemini. Groq runs on custom chips built for fast inference.

## Hindi / Hinglish
1. In `src/providers.py`, change the Sarvam TTS `target_language_code` to `"hi-IN"`.
2. Add to the prompt: *"Reply in Hinglish (Hindi in Latin script) when the user speaks Hindi."*
3. Switch the ears to Sarvam (`STT_PROVIDER=sarvam`), which understands code-mixed Hindi-English, or try
   Deepgram's `flux-general-multi` model in `providers.py`.

## Interruptions (barge-in)
Start talking while the agent is speaking: it stops. That is VAD + interruption handling in `AgentSession`.
Try saying just "okay" mid-sentence. Modern agents treat short backchannels ("mm-hmm", "okay") differently
from real interruptions. Look up `turn_handling` / `interruption` options in the LiveKit docs.

## New persona in 5 minutes
Copy `src/prompts/receptionist.md` to `src/prompts/tutor.md`, write a new personality, and point
`build_agent` at it. Ideas: a mock interviewer, a gym trainer, a travel agent for Goa.

## From browser to phone: how this becomes a calling agent
Today the "phone line" was **WebRTC** in your browser. Real phone calls take a different road:

```
  your phone ──► mobile network / PSTN ──► telephony provider (Twilio, Exotel, Plivo...)
                                               │
                     ┌─────────────────────────┴──────────────────────────┐
             SIP trunk into LiveKit SIP                 WebSocket "media stream"
             (call becomes a room participant)          (8 kHz μ-law audio, 20 ms frames)
                     └─────────────────────────┬──────────────────────────┘
                                               ▼
                                 the SAME agent: VAD → STT → LLM → TTS
```

Key differences on a phone line: audio is **8 kHz** (narrowband, so it sounds "phone-like" and STT is
harder), there's no screen (everything must be speakable), and you need phone numbers plus
telecom regulations (calling hours, do-not-call lists, consent).
