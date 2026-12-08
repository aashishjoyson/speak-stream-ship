"""The web page + token server.  Run:  uv run src/server.py   then open http://localhost:3000

Why does this exist? Your browser must prove to LiveKit that it is allowed into a room.
It does that with a short-lived signed ticket (a JWT "access token"). Signing needs the
API secret, and secrets must never live in browser code, so a tiny server signs it.
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import warnings
from pathlib import Path

from aiohttp import web
from dotenv import load_dotenv
from livekit import api

import config  # loads .env

# the local dev secret is literally "secret"; that is fine on your own laptop
warnings.filterwarnings("ignore", message=".*HMAC key.*")

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
PORT = int(os.getenv("WEB_PORT", "3000"))


async def token(request: web.Request) -> web.Response:
    url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    key = os.getenv("LIVEKIT_API_KEY", "devkey")
    secret = os.getenv("LIVEKIT_API_SECRET", "secret")
    room = f"workshop-{secrets.token_hex(3)}"  # a fresh room = a fresh conversation
    identity = f"student-{secrets.token_hex(2)}"
    # The switches chosen on the page ride along in the ticket; the agent reads them on join.
    q = request.query
    switches = {k: q[k] == "1" for k in config.PAGE_SWITCHES if k in q}
    if q.get("persona") in config.PERSONAS:
        switches["persona"] = q["persona"]
    jwt = (
        api.AccessToken(key, secret)
        .with_identity(identity)
        .with_name("You")
        .with_metadata(json.dumps({"switches": switches}))
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )
    on = [k for k, v in switches.items() if v is True] + [f"persona={switches.get('persona', '-')}"]
    print(f"  new conversation {room}: switches ON -> {', '.join(on)}", flush=True)
    return web.json_response({"url": url, "token": jwt, "room": room})


async def defaults(request: web.Request) -> web.Response:
    """The switches as .env sets them right now, so the page starts from your .env."""
    load_dotenv(config.ROOT / ".env", override=True)
    s = config.load_settings()
    body = {k: getattr(s, k) for k in config.PAGE_SWITCHES}
    body["persona"] = s.persona
    return web.json_response(body)


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(WEB_DIR / "index.html")


@web.middleware
async def no_cache(request: web.Request, handler):
    """Always send the latest page files, so a stale app.js never hides a change."""
    response = await handler(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def main() -> None:
    app = web.Application(middlewares=[no_cache])
    app.router.add_get("/", index)
    app.router.add_get("/token", token)
    app.router.add_get("/settings", defaults)
    app.router.add_static("/", WEB_DIR)
    print(f"\n  Open http://localhost:{PORT} in Chrome or Edge and click 'Start talking'.\n")
    try:
        web.run_app(app, host="127.0.0.1", port=PORT, print=None)
    except OSError as err:
        print(f"  Port {PORT} is busy ({err}). Set WEB_PORT=3001 in .env and try again.")
        sys.exit(1)


if __name__ == "__main__":
    main()
