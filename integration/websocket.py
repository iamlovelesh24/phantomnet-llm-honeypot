"""Local PhantomNet dashboard API and live WebSocket event stream.

Run with: python -m integration.websocket
The service binds to loopback by default and exposes synthetic demo data only.
Do not expose this unauthenticated demonstration server to the public internet.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from network.interceptor import capture_activity
from telemetry.service import get_events, health

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
MAX_BODY = 8192


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "PhantomNetDemo/1.0"

    def log_message(self, format: str, *args: object) -> None:
        # Avoid logging user-supplied request strings in the demo console.
        print("PhantomNet dashboard:", format % args)

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _asset(self, path: Path, content_type: str) -> None:
        try:
            body = path.read_bytes()
        except OSError:
            self._json(404, {"error": "Asset not found"})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._json(200, health())
        elif parsed.path == "/api/events":
            try:
                limit = int(parse_qs(parsed.query).get("limit", ["100"])[0])
                if not 1 <= limit <= 500:
                    raise ValueError
                self._json(200, {"events": get_events(limit=limit)})
            except ValueError:
                self._json(400, {"error": "limit must be between 1 and 500"})
        elif parsed.path == "/":
            self._asset(FRONTEND / "index.html", "text/html; charset=utf-8")
        elif parsed.path == "/styles.css":
            self._asset(FRONTEND / "styles.css", "text/css; charset=utf-8")
        elif parsed.path == "/src/App.js":
            self._asset(FRONTEND / "src" / "App.js", "text/javascript; charset=utf-8")
        else:
            self._json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/demo/event":
            self._json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > MAX_BODY:
                raise ValueError("Request body must be between 1 and 8192 bytes")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("JSON body must be an object")
            event = capture_activity(
                activity=payload.get("activity"),
                session_id=payload.get("session_id"),
                action=payload.get("action"),
                metadata={"source": "local-dashboard"},
            )
            self._json(201, {"event": event})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"error": str(exc)})


async def _websocket_handler(websocket, _path=None) -> None:
    """Send an initial snapshot, then newly persisted events to this client."""
    seen: set[str] = set()
    try:
        initial = get_events(limit=100)
        for event in reversed(initial):
            seen.add(event["event_id"])
        await websocket.send(json.dumps({"type": "snapshot", "events": initial}))
        while True:
            await asyncio.sleep(1)
            latest = get_events(limit=100)
            for event in reversed(latest):
                event_id = event["event_id"]
                if event_id not in seen:
                    seen.add(event_id)
                    await websocket.send(json.dumps({"type": "event", "event": event}))
            if len(seen) > 1000:
                seen = {event["event_id"] for event in latest}
    except Exception:
        # A disconnected browser is expected; no event data is lost in SQLite.
        return


def main() -> None:
    host = os.getenv("PHANTOMNET_HOST", "127.0.0.1")
    http_port = int(os.getenv("PHANTOMNET_HTTP_PORT", "8765"))
    ws_port = int(os.getenv("PHANTOMNET_WS_PORT", "8766"))
    http_server = ThreadingHTTPServer((host, http_port), DashboardHandler)
    http_thread = threading.Thread(target=http_server.serve_forever, daemon=True)
    http_thread.start()
    print(f"PhantomNet dashboard: http://{host}:{http_port}")
    print(f"PhantomNet WebSocket: ws://{host}:{ws_port}/ws")
    try:
        try:
            import websockets
        except ImportError as exc:
            raise RuntimeError("Install WebSocket support with: python -m pip install -r requirements.txt") from exc
        async def serve() -> None:
            async with websockets.serve(_websocket_handler, host, ws_port, max_size=MAX_BODY):
                await asyncio.Future()
        asyncio.run(serve())
    except KeyboardInterrupt:
        print("Stopping PhantomNet dashboard…")
    finally:
        http_server.shutdown()
        http_server.server_close()


if __name__ == "__main__":
    main()
