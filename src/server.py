"""The web page + token server.  Run:  uv run src/server.py   then open http://localhost:3000

Why does this exist? Your browser must prove to LiveKit that it is allowed into a room.
It does that with a short-lived signed ticket (a JWT "access token"). Signing needs the
API secret, and secrets must never live in browser code, so a tiny server signs it.
"""

from __future__ import annotations

import os
import secrets
import sys
import warnings
from pathlib import Path

from aiohttp import web
from livekit import api

import config  # noqa: F401  (loads .env)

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
    jwt = (
        api.AccessToken(key, secret)
        .with_identity(identity)
        .with_name("You")
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .to_jwt()
    )
    return web.json_response({"url": url, "token": jwt, "room": room})


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(WEB_DIR / "index.html")


def main() -> None:
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/token", token)
    app.router.add_static("/", WEB_DIR)
    print(f"\n  Open http://localhost:{PORT} in Chrome or Edge and click 'Start talking'.\n")
    try:
        web.run_app(app, host="127.0.0.1", port=PORT, print=None)
    except OSError as err:
        print(f"  Port {PORT} is busy ({err}). Set WEB_PORT=3001 in .env and try again.")
        sys.exit(1)


if __name__ == "__main__":
    main()
