# Glossary: every term from today in plain English

**Audio basics**
- **Sound wave**: air pressure wiggling. A microphone turns it into a voltage that wiggles the same way.
- **Sampling**: measuring that voltage many times per second. **16 kHz** = 16,000 measurements per second.
- **Nyquist rule**: to capture a frequency you must sample at least twice as fast. Speech that matters for
  understanding sits below ~4–8 kHz, so 8 kHz (phone) or 16 kHz (wideband) sampling is enough.
- **Bit depth / PCM**: each sample stored as a number (16-bit = -32768..32767). Raw samples = **PCM**.
- **Frame**: a small slice of audio, usually **20 ms** (320 samples at 16 kHz). Audio is sent frame by frame.
- **Codec**: compression for audio. **Opus** (WebRTC, great quality at low bitrates), **μ-law / G.711** (classic telephone, 8 kHz).
- **Narrowband vs wideband**: 8 kHz phone audio sounds muffled; 16 kHz+ sounds "HD voice".

**Speech AI**
- **VAD (voice activity detection)**: a small model answering "is someone speaking in this frame?"
- **Endpointing / end of turn**: deciding the user has finished speaking (silence timer, or a model that reads the words).
- **STT / ASR**: speech-to-text, automatic speech recognition. Turns audio features (spectrograms) into words.
- **Interim vs final transcript**: interim = a live guess that may change; final = committed text.
- **Spectrogram / mel spectrogram**: a picture of which frequencies are loud over time; what STT models "look" at.
- **TTS**: text-to-speech. Text → phonemes / tokens → acoustic features → a **vocoder** produces the waveform.
- **Barge-in / interruption**: the user speaks while the agent talks → the agent stops.
- **Backchannel**: "mm-hmm", "okay": short sounds that should *not* count as interruptions.

**LLM**
- **Token**: a piece of a word (~4 characters). Models read and write tokens.
- **System prompt**: hidden instructions that set the agent's personality and rules.
- **Context / chat history**: every turn so far, re-sent to the model each time.
- **TTFT (time to first token)**: how long until the first token arrives. The latency number that matters for voice.
- **Tool / function calling**: the model outputs "call this function with these arguments" instead of text.
- **JSON schema**: the machine-readable description of a tool's arguments that the model sees.
- **Prompt caching**: the provider remembers the processed start of a prompt it saw recently, which makes it cheaper and faster.
- **Hallucination**: confidently made-up information. Tools and data reduce it.

**Real-time transport**
- **Streaming**: processing partial data as it arrives instead of waiting for all of it.
- **TTFB (time to first byte)**: for TTS, how soon the first audio arrives.
- **Latency**: delay. **Perceived latency**: what the human feels (you stop talking → you hear a reply).
- **WebRTC**: browser standard for real-time audio and video over **UDP**. Late packets are dropped, never waited for.
- **WebSocket**: a long-lived two-way connection over **TCP**. Reliable and ordered; great server-to-server
  (agent ↔ STT/TTS providers, telephony media streams).
- **UDP vs TCP**: UDP = fire-and-forget (fast, may lose packets); TCP = guaranteed delivery (re-sends, so it can stall).
- **Jitter / jitter buffer**: packets arrive at uneven times; a small buffer smooths playback.
- **SFU (selective forwarding unit)**: a media server that forwards streams between participants (the LiveKit server).
- **Room / participant / track**: LiveKit's model: people (and agents) join a room and publish audio/video tracks.
- **JWT access token**: a signed ticket that says who you are and which room you may join.

**Telephony**
- **PSTN**: the public switched telephone network, the classic phone system.
- **SIP**: the protocol phone systems use to set up calls. A **SIP trunk** connects the phone network to your servers.
- **DID / virtual number**: a phone number that rings your software instead of a SIM.
- **Media stream (telephony WebSocket)**: providers like Twilio or Exotel stream call audio (8 kHz μ-law, 20 ms) to your server.
- **IVR**: "press 1 for..." menus, the old way. Voice agents replace them.
