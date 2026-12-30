import base64
import subprocess
import sys
from pathlib import Path


def recognize(name, payload):
    if sys.platform != "win32":
        raise ValueError("Windows OCR unavailable. Paste extracted text instead.")
    try:
        content = base64.b64decode(payload, validate=True)
        if not content.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("Expected a PNG or JPEG screenshot.")
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", str(Path(__file__).with_suffix(".ps1"))],
            input=payload.encode("ascii"), capture_output=True, timeout=30, check=True,
            creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Windows OCR failed. Check image size and installed language packs.") from exc
    lines = result.stdout.decode("utf8").strip().splitlines()
    if not lines:
        raise ValueError("No readable text detected.")
    return {"text": "\n".join(f"{name} · OCR {i} | {line}" for i,line in enumerate(lines,1)), "skipped":[]}
