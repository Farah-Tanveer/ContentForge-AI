"""Offline English transcription. Models must already exist on disk."""
import io
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

slot = Lock()


class QuotaExceeded(Exception):
    pass


def timestamp(seconds):
    hours, rest = divmod(round(seconds * 1000), 3600000)
    minutes, rest = divmod(rest, 60000)
    seconds, ms = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{ms:03}"


@lru_cache(maxsize=1)
def model():
    folder = Path(os.getenv("FORGE_WHISPER_DIR", "private/tiny.en"))
    if not (folder / "model.bin").is_file():
        raise ValueError("Install a local Whisper model or upload SRT or VTT captions.")
    from faster_whisper import WhisperModel
    return WhisperModel(str(folder), device="cpu", compute_type="int8", local_files_only=True,
                        cpu_threads=2)


def local(payload):
    segments, _ = model().transcribe(io.BytesIO(payload), language="en", beam_size=1)
    return [{"start": timestamp(s.start), "end": timestamp(s.end), "text": " ".join(s.text.split())}
            for s in segments if 0 <= s.start < s.end and s.text.strip()
            and timestamp(s.start) != timestamp(s.end)]


def transcribe(payload, approved_free=None):
    if not slot.acquire(blocking=False):
        raise ValueError("Another transcription is running. Try again later.")
    try:
        if approved_free:
            try:
                return approved_free(payload)
            except QuotaExceeded:
                pass
        try:
            cues = local(payload)
        except Exception as exc:
            raise ValueError("Local transcription unavailable. Check model, dependencies and audio or upload captions.") from exc
        if not cues:
            raise ValueError("No speech detected. Check the recording or upload captions.")
        return {"provider": "Faster Whisper", "cues": cues}
    finally:
        slot.release()
