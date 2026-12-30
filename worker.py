"""One local operation per child. Payloads travel via stdin, never process arguments."""
import json
import sys


def execute(kind, payload):
    if kind == "transcribe":
        from speech import transcribe
        return transcribe(payload)
    data = json.loads(payload)
    if data["action"] != kind:
        raise ValueError("Invalid job.")
    if kind == "research":
        from research import research, Search
        return research(Search.model_validate(data))
    if kind == "extract":
        from documents import extract
        return extract(data["name"],data["payload"])
    if kind == "originality":
        from originality import compare
        return compare(data["brief"]["body"],data["brief"]["references"])
    if kind == "write":
        from app import run
        return run(data)
    raise ValueError("Unknown operation.")


if __name__ == "__main__":
    try:
        reply = {"result":execute(sys.argv[1],sys.stdin.buffer.read())}
    except ValueError as exc:
        reply = {"error":str(exc) if type(exc) is ValueError else "Invalid input. Check fields and file sizes."}
    except Exception:
        reply = {"error":"Job failed. Check input, provider configuration or dependencies."}
    sys.stdout.buffer.write(json.dumps(reply).encode())
