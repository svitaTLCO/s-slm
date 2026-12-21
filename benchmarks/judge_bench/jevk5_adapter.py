#!/usr/bin/env python3
"""
/v1/systemone adapter for JevK5 running under llama.cpp (llama-server).

JevK5 (allebee/jevk5, Apache-2.0) does not expose an HTTP endpoint for its
GGUF path — the `JevK5GGUF` client is the interface. This adapter hosts the
TypeSafe-style `POST /v1/systemone` endpoint on top of a running
`llama-server`, using the official stdlib-only `jevk5.gguf` + `jevk5.prompt`
modules (imported from the local copy in this directory's `_jevk5/`), so the
code is the upstream author's, not a reimplementation.

Each question becomes one (or more, if >16 options) prompt-eval requests
against llama-server; nothing is generated. The answer is JevK5's own
`answer()` shape: noul -> P(true); score -> probability-weighted level.

Pure standard library (+ the vendored jevk5 stdlib-only modules). Runs under
`python:3.13-alpine`.

Usage:
  python jevk5_adapter.py --llama-url http://127.0.0.1:8090 \
      --temperature 1.22 --knockout-temperature 0.93 \
      --port 8091
  curl http://127.0.0.1:8091/v1/systemone -d '{
      "state": "...", "model": "jev-latest",
      "questions": {"ok": {"type": "noul", "instructions": "Is it ok?"}}}'

Temperatures are the v0.3 4B file's own values (JevK5-GGUF card):
temperature 1.22, knockout_temperature 0.93.
"""

import argparse
import json
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jevk5.gguf import JevK5GGUF  # noqa: E402
from jevk5.prompt import answer  # noqa: E402

DEFAULT_TEMPERATURE = 1.22        # JevK5 v0.3 (4B) file value
DEFAULT_KNOCKOUT_TEMPERATURE = 0.93
LOCK = threading.Lock()  # one llama-server, one model: serialize decisions
MODEL_NAME = "jevk5-4b-v0.3"


def make_handler(llama_url: str, temperature: float, knockout_temperature: float):
    client = JevK5GGUF(url=llama_url, temperature=temperature,
                       knockout_temperature=knockout_temperature)

    def decide(state, question):
        q = dict(question)
        if q["type"] == "score" and "range" in q:
            q.pop("range")  # not part of the Jev wire shape
        return client.decide(state, q)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, status, payload):
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.rstrip("/") == "/health":
                self._send(200, {"ok": True, "model": MODEL_NAME,
                                 "llama_url": llama_url})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path.rstrip("/") != "/v1/systemone":
                self._send(404, {"error": "not found"})
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(n).decode())
            except json.JSONDecodeError:
                self._send(400, {"error": "invalid json"})
                return
            started = time.perf_counter()
            try:
                with LOCK:
                    answers = {
                        qid: decide(body["state"], q)
                        for qid, q in body["questions"].items()
                    }
            except Exception as exc:  # noqa: BLE001
                self._send(502, {"error": f"{type(exc).__name__}: {exc}"})
                return
            for a in answers.values():
                a.pop("input_tokens", None)
            self._send(200, {
                "model": body.get("model") or MODEL_NAME,
                "answers": answers,
                "usage": {"input_tokens": 0, "output_tokens": 0},
                "latency_ms": round((time.perf_counter() - started) * 1e3, 2),
            })

    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llama-url", default="http://127.0.0.1:8090")
    ap.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    ap.add_argument("--knockout-temperature", type=float,
                    default=DEFAULT_KNOCKOUT_TEMPERATURE)
    ap.add_argument("--port", type=int, default=8091)
    args = ap.parse_args()
    server = ThreadingHTTPServer(("0.0.0.0", args.port),
                                 make_handler(args.llama_url, args.temperature,
                                              args.knockout_temperature))
    print(f"JevK5 /v1/systemone adapter on 0.0.0.0:{args.port} "
          f"(llama at {args.llama_url}, T={args.temperature})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
