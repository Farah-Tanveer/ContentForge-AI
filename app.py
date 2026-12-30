import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from pydantic import ValidationError
from editorial import export, inspect_sources, pipeline
from forge import Brief, review
from research import Search, research

ROOT = Path(__file__).parent
CONTAINER = os.getenv("FORGE_CONTAINER") == "1"
HOST = "127.0.0.1:8766" if CONTAINER else "127.0.0.1:8765"


def run(data):
    if data["action"] == "extract":
        from documents import extract
        return extract(data["name"], data["payload"])
    if data["action"] == "research":
        return research(Search.model_validate(data))
    b = Brief.model_validate(data["brief"])
    if data["action"] == "originality":
        from originality import compare
        return compare(b.body, b.references)
    if data["action"] == "export":
        return export(b, data.get("color"), data.get("style", "Sources"), data.get("evidence"))
    if data["action"] == "check":
        result = review(b, b.body)
        result["warnings"] += inspect_sources(b.body, b.references)
        return result
    result = pipeline.invoke({"brief": b})
    return {"questions": result["questions"], "body": result.get("body"),
            "report": result.get("report")}


class Handler(BaseHTTPRequestHandler):
    def send(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/studio.js": ("studio.js", "text/javascript; charset=utf-8"),
                 "/memory.js": ("memory.js", "text/javascript; charset=utf-8"),
                 "/source_review.js": ("source_review.js", "text/javascript; charset=utf-8"),
                 "/transcripts.js": ("transcripts.js", "text/javascript; charset=utf-8"),
                 "/style.css": ("style.css", "text/css"),
                 "/sea.svg": ("sea.svg", "image/svg+xml")}
        if self.headers.get("Host") != HOST or self.path not in files:
            return self.send_error(404)
        name, mime = files[self.path]
        self.send((ROOT / name).read_bytes(), mime)

    def do_POST(self):
        media = self.path == "/transcribe"
        expected = "application/octet-stream" if media else "application/json"
        if (self.path not in ("/api", "/transcribe") or self.headers.get("Host") != HOST or
                self.headers.get("Origin") != "http://" + HOST or
                self.headers.get("Content-Type") != expected):
            return self.send_error(403)
        mime = "application/json"
        try:
            size = int(self.headers.get("Content-Length", 0))
            limit = 25000000 if media else 1000000
            if not 0 < size <= limit:
                raise ValueError(f"Expected a nonempty request up to {limit // 1000000} MB.")
            payload = self.rfile.read(size)
            if media:
                from speech import transcribe
                result = transcribe(payload)
            else:
                result = run(json.loads(payload))
            if isinstance(result, bytes):
                return self.send(result, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            self.send(json.dumps(result).encode(), mime)
        except (ValidationError, json.JSONDecodeError):
            self.send(b'{"error":"Check field sizes and values."}', mime, 400)
        except ValueError as error:
            self.send(json.dumps({"error": str(error)}).encode(), mime, 400)
        except Exception:
            self.send(b'{"error":"Request failed. Check provider configuration or document input."}', mime, 502)


if __name__ == "__main__":
    print("http://" + HOST, flush=True)
    ThreadingHTTPServer(("0.0.0.0" if CONTAINER else "127.0.0.1", 8765), Handler).serve_forever()
