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


def samples(payload):
    import av
    import numpy as np
    chunks = []
    total = 0
    resampler = av.AudioResampler(format="flt", layout="mono", rate=16000)
    with av.open(io.BytesIO(payload), mode="r", options={"protocol_whitelist":"pipe"}) as container:
        if container.format.name.split(",")[0] not in {
            "wav", "mp3", "mov", "matroska", "ogg", "flac", "aac", "avi", "asf"
        }:
            raise ValueError("Unsupported recording format.")
        from itertools import chain
        for frame in chain(container.decode(audio=0), [None]):
            if frame is not None:
                frame.pts = None
            for part in resampler.resample(frame):
                total += part.samples
                if total > 16000 * 60 * 30:
                    raise ValueError("Recording exceeds 30 minutes.")
                chunks.append(part.to_ndarray().reshape(-1))
    return np.concatenate(chunks)


def local(payload):
    audio = samples(payload)
    duration = len(audio) / 16000
    segments, _ = model().transcribe(audio, language="en", beam_size=1)
    cues = []
    for segment in segments:
        start, end = segment.start, min(segment.end, duration)
        if 0 <= start < end and timestamp(start) != timestamp(end) and segment.text.strip():
            cues.append(dict(start=timestamp(start), end=timestamp(end),
                             text=" ".join(segment.text.split())))
    return cues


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
