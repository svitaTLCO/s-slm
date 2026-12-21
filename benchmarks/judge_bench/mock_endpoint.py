#!/usr/bin/env python3
"""
Deterministic mock /v1/systemone endpoint.

Serves the EXACT Jev response shape so the judge_bench harness can be exercised
end-to-end without a real model:

    POST /v1/systemone
    {"state": "...", "model": "jev-latest", "questions": {"<qid>": {"type": ..., ...}}}
    -> {"model": "mock", "answers": {"<qid>": {"type": "noul", "noul": 0.x, ...}
                                      | {"type": "score", "score": x.x, ...}},
        "usage": {"input_tokens": N, "output_tokens": 0}}

The mock is deterministic and intentionally imperfect (a hash of the question
id drives the value) so the harness reports non-trivial per-gate metrics. This
is a contract/transport reference, NOT a quality signal.

Pure standard library. Runs under `python:3.13-alpine`.
"""

import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(__import__("os").environ.get("MOCK_PORT", "8765"))


def pseudo_prob(qid: str, salt: str) -> float:
    h = hashlib.sha256((qid + salt).encode("utf-8")).digest()
    return (h[0] / 255.0) * 0.8 + 0.1  # in [0.1, 0.9]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        if self.path.rstrip("/") != "/v1/systemone":
            self.send_response(404)
            self.end_headers()
            return
        n = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(n).decode("utf-8"))
        questions = req.get("questions", {})
        answers = {}
        for qid, q in questions.items():
            t = q.get("type")
            if t == "noul":
                p = pseudo_prob(qid, "noul")
                answers[qid] = {"type": "noul", "noul": round(p, 4),
                                "confidence": round(1 - abs(p - 0.5) * 2, 4)}
            elif t == "score":
                # a value in [0,3]
                h = hashlib.sha256((qid + "score").encode("utf-8")).digest()
                s = (h[0] / 255.0) * 3.0
                answers[qid] = {"type": "score", "score": round(s, 4),
                                "legend": {"0": "a", "1": "b", "2": "c", "3": "d"},
                                "confidence": 0.5}
            elif t == "choice":
                crit = q.get("criteria", {})
                if isinstance(crit, dict):
                    keys = list(crit.keys())
                else:
                    keys = list(crit)
                picks = {k: pseudo_prob(qid, k) for k in keys}
                tot = sum(picks.values()) or 1.0
                probs = {k: round(p / tot, 4) for k, p in picks.items()}
                best = max(probs, key=probs.get)
                answers[qid] = {"type": "choice", "choice": best,
                                "probabilities": probs, "confidence": probs[best]}
            else:
                answers[qid] = {"type": t}
        body = json.dumps({"model": req.get("model", "mock"), "answers": answers,
                           "usage": {"input_tokens": 128, "output_tokens": 0}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"mock /v1/systemone on 0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
