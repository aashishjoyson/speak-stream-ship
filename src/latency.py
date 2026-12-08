"""Measure every turn so you can SEE where the time goes (challenges 01-02).

LiveKit attaches a timing report to each message in the conversation:

  user message      transcription_delay  speech ended -> final transcript ready
                    end_of_turn_delay    speech ended -> "the user is done" decision
  assistant message llm_node_ttft        request sent -> first token from the LLM
                    tts_node_ttfb        first text in -> first audio byte out
                    e2e_latency          you stopped talking -> agent starts talking

We print one row per turn and also send it to the web page (data topic "latency").
"""

from __future__ import annotations

import json
import logging

from livekit import rtc
from livekit.agents import AgentSession, ConversationItemAddedEvent

log = logging.getLogger("latency")

GREEN, YELLOW, RED, DIM, RESET = "\033[92m", "\033[93m", "\033[91m", "\033[2m", "\033[0m"


def colour(seconds: float | None) -> str:
    if seconds is None:
        return f"{DIM}  -  {RESET}"
    tint = GREEN if seconds < 1.0 else YELLOW if seconds < 2.0 else RED
    return f"{tint}{seconds:5.2f}s{RESET}"


def _get(metrics, key: str) -> float | None:
    value = (metrics or {}).get(key)
    return round(float(value), 3) if value is not None else None


class LatencyTracker:
    def __init__(self, session: AgentSession, room: rtc.Room | None, mode: str) -> None:
        self.room = room
        self.mode = mode
        self.turn = 0
        self.last_user: dict = {}
        session.on("conversation_item_added", self._on_item)
        print(
            f"\n{DIM}  turn | transcript | end-of-turn | LLM 1st token | TTS 1st audio |"
            f"  TOTAL (you stop -> agent speaks){RESET}"
        )

    def _on_item(self, ev: ConversationItemAddedEvent) -> None:
        item = ev.item
        metrics = getattr(item, "metrics", None)
        role = getattr(item, "role", None)
        if role == "user":
            self.last_user = {
                "transcript": _get(metrics, "transcription_delay"),
                "end_of_turn": _get(metrics, "end_of_turn_delay"),
            }
            return
        if role != "assistant":
            return
        total = _get(metrics, "e2e_latency")
        row = {
            **self.last_user,
            "llm_ttft": _get(metrics, "llm_node_ttft"),
            "tts_ttfb": _get(metrics, "tts_node_ttfb"),
            "total": total,
            "mode": self.mode,
        }
        if total is None:
            return  # e.g. the greeting: nobody spoke before it, so there is no "you stopped -> it spoke"
        self.turn += 1
        row["turn"] = self.turn
        print(
            f"  {self.turn:>4} | {colour(row.get('transcript'))}     | {colour(row.get('end_of_turn'))}"
            f"      | {colour(row['llm_ttft'])}        | {colour(row['tts_ttfb'])}        |"
            f"  {colour(total)}"
        )
        self._send(row)

    def _send(self, row: dict) -> None:
        if self.room is None or not self.room.isconnected():
            return
        import asyncio

        payload = json.dumps(row).encode()
        asyncio.ensure_future(
            self.room.local_participant.publish_data(payload, topic="latency", reliable=True)
        )
