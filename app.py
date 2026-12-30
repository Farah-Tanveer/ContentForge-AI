import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from pydantic import ValidationError
from editorial import export, inspect_sources, pipeline
from forge import Brief, review
from jobs import JobRunner

ROOT = Path(__file__).parent
CONTAINER = os.getenv("FORGE_CONTAINER") == "1"
HOST = "127.0.0.1:8766" if CONTAINER else "127.0.0.1:8765"


def run(data):
    if not CONTAINER and data["action"] in ("clientBrief","clientDocument"):
        if data["action"] == "clientBrief":
            return json.loads((ROOT/"private/first.json").read_text(encoding="utf8"))
        return (ROOT/"private/first.docx").read_bytes()
    b = Brief.model_validate(data["brief"])
    if data["action"] == "export":
        return export(b, data.get("color"), data.get("style", "Sources"), data.get("evidence"))
    if data["action"] == "check":
        result = review(b, b.body)
        result["warnings"] += inspect_sources(b.body, b.references)
        return result
    if data["action"] != "write":
        raise ValueError("Unknown operation.")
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
        if (self.path not in ("/api", "/transcribe", "/jobs", "/control") or self.headers.get("Host") != HOST or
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
            data = {} if media else json.loads(payload)
            if not isinstance(data, dict):
                raise ValueError("Expected an object.")
            if self.path == "/control":
                result = self.server.jobs.control(data.get("token"),data.get("command"))
            elif media or self.path == "/jobs":
                kind = "transcribe" if media else data.get("action")
                if kind == "transcribe" and not media:
                    raise ValueError("Expected a recording.")
                result = self.server.jobs.submit(kind,payload)
                return self.send(json.dumps(result).encode(),mime,202)
            else:
                if data.get("action") == "write" and data.get("brief",{}).get("provider") == "Azure":
                    raise ValueError("Submit Azure writing through the job queue.")
                result = run(data)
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
    folder = Path("/tmp") if CONTAINER else ROOT / "private"
    folder.mkdir(exist_ok=True)
    with ThreadingHTTPServer(("0.0.0.0" if CONTAINER else "127.0.0.1", 8765), Handler) as server:
        server.jobs = JobRunner(folder / "jobs.sqlite")
        try:
            server.serve_forever()
        finally:
            server.jobs.close()
