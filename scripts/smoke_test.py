"""End-to-end check without a human: a fake student joins, SPEAKS questions, and we check
that the agent answers out loud. Used to verify every challenge before the workshop.

    terminal 1:  livekit-server --dev
    terminal 2:  uv run src/agent.py dev
    terminal 3:  uv run scripts/smoke_test.py "what are the prizes?" "is food free?"

Exit code 0 = the agent replied to every question.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
from livekit import api, rtc  # noqa: E402
from livekit.agents import utils  # noqa: E402

import providers  # noqa: E402
from config import load_settings  # noqa: E402

# the local dev secret is literally "secret"; that is fine on your own laptop
warnings.filterwarnings("ignore", message=".*HMAC key.*")

FRAME_MS = 20


async def speak(source: rtc.AudioSource, audio: rtc.AudioFrame) -> None:
    """Push audio in real time (20 ms frames), then 1.5 s of silence so VAD hears us stop."""
    samples = audio.sample_rate * FRAME_MS // 1000
    pcm = np.frombuffer(audio.data, dtype=np.int16)
    if audio.num_channels > 1:
        pcm = pcm.reshape(-1, audio.num_channels)[:, 0]
    pcm = np.pad(pcm, (0, (-len(pcm)) % samples))  # a whole number of 20 ms frames
    for start in range(0, len(pcm), samples):
        frame = rtc.AudioFrame.create(audio.sample_rate, 1, samples)
        np.frombuffer(frame.data, dtype=np.int16)[:] = pcm[start : start + samples]
        await source.capture_frame(frame)
    silence = rtc.AudioFrame.create(audio.sample_rate, 1, samples)
    for _ in range(1500 // FRAME_MS):
        await source.capture_frame(silence)


async def main(questions: list[str]) -> int:
    settings = load_settings()
    url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    token = (
        api.AccessToken(os.getenv("LIVEKIT_API_KEY", "devkey"), os.getenv("LIVEKIT_API_SECRET", "secret"))
        .with_identity("smoke-tester")
        # optional: the same switches the web page sends, e.g. SMOKE_SWITCHES='{"stream_llm": true}'
        .with_metadata(json.dumps({"switches": json.loads(os.getenv("SMOKE_SWITCHES", "{}"))}))
        .with_grants(api.VideoGrants(room_join=True, room=f"smoke-{secrets.token_hex(3)}"))
        .to_jwt()
    )

    agent_lines: list[str] = []
    latencies: list[dict] = []
    room = rtc.Room()

    def on_text(reader: rtc.TextStreamReader, identity: str) -> None:
        async def read() -> None:
            text = await reader.read_all()
            if identity != "smoke-tester" and text.strip():
                agent_lines.append(text.strip())
                print(f"   agent> {text.strip()}")

        asyncio.ensure_future(read())

    room.register_text_stream_handler("lk.transcription", on_text)

    @room.on("data_received")
    def on_data(packet: rtc.DataPacket) -> None:
        if packet.topic == "latency":
            latencies.append(json.loads(packet.data))

    await room.connect(url, token)
    print(f"connected to {url}; waiting for the agent...")

    async with utils.http_context.open():
        tts = providers.build_tts(settings)
        clips = []
        for q in questions:
            async with tts.synthesize(q) as stream:
                clips.append(await stream.collect())

    source = rtc.AudioSource(clips[0].sample_rate, 1)
    track = rtc.LocalAudioTrack.create_audio_track("mic", source)
    await room.local_participant.publish_track(
        track, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
    )

    deadline = time.time() + 30
    while not agent_lines and time.time() < deadline:  # the greeting
        await asyncio.sleep(0.2)
    if not agent_lines:
        print("FAIL: the agent never greeted us. Is `uv run src/agent.py dev` running?")
        return 1
    await asyncio.sleep(4)  # let the greeting finish playing

    failures = 0
    for q, clip in zip(questions, clips, strict=True):
        before = len(agent_lines)
        print(f"\n   you> {q}")
        await speak(source, clip)
        deadline = time.time() + 40
        while len(agent_lines) == before and time.time() < deadline:
            await asyncio.sleep(0.2)
        if len(agent_lines) == before:
            print("   FAIL: no reply")
            failures += 1
        await asyncio.sleep(6)  # let the reply (and any tool follow-up) finish

    print("\nlatency rows:", json.dumps(latencies, indent=1) if latencies else "none")
    await room.disconnect()
    print("\nPASS" if not failures else f"\nFAIL ({failures} unanswered)")
    return 1 if failures else 0


if __name__ == "__main__":
    qs = sys.argv[1:] or ["Hi! What are the prizes for the hackathon?"]
    sys.exit(asyncio.run(main(qs)))
