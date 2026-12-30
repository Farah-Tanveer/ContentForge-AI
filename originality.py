"""Passage retrieval, never a plagiarism probability or an external search."""
import os
import re
from functools import lru_cache
from pathlib import Path

LIMIT = 320
THRESHOLD = .74


@lru_cache(maxsize=1)
def load_model():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    root = Path(os.getenv("FORGE_MINILM_DIR", "private/minilm"))
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    model = ort.InferenceSession(str(root / "onnx/model_quint8_avx2.onnx"),
                                 sess_options=options, providers=["CPUExecutionProvider"])
    return tokenizer, model


def encode(texts):
    import numpy as np
    tokenizer, model = load_model()
    vectors = []
    for i in range(0, len(texts), 16):
        batch = tokenizer.encode_batch(texts[i:i+16])
        ids = np.array([s.ids for s in batch], dtype=np.int64)
        mask = np.array([s.attention_mask for s in batch], dtype=np.int64)
        inputs = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        hidden = model.run(None, {k.name: inputs[k.name] for k in model.get_inputs()})[0]
        pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        vectors.append(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9))
    return np.vstack(vectors)


def passages(text, draft=False):
    for n, line in enumerate(text.splitlines(), 1):
        if draft and line.startswith(("# ", "> ")):
            continue
        link = re.search(r"https?://[^\s|]+", line)
        clean = re.sub(r"https?://\S+|\[\d+\]", " ", line)
        for part in re.split(r"(?<=[.!?])\s+|\s+\|\s+", clean):
            words = part.split()
            for start in range(0, len(words), 60):
                piece = " ".join(words[start:start+70])
                if len(piece) > 1800:
                    raise ValueError("Split unusually long words before checking similarity.")
                if len(re.findall(r"\w+", piece)) >= 5:
                    yield (n, piece, link[0] if link else "")
                if start + 70 >= len(words):
                    break


def shingles(text):
    tokens = re.findall(r"\w+", text.casefold())
    return {tuple(tokens[i:i+8]) for i in range(len(tokens)-7)}


def compare(body, references):
    draft = list(passages(body, True))
    sources = list(passages(references))
    if not draft or not sources:
        raise ValueError("Add draft and reference passages of at least five words each.")
    if max(len(draft),len(sources)) > LIMIT:
        raise ValueError(f"Select a smaller document or reference set (up to {LIMIT} passages each).")
    texts = [row[1] for row in draft + sources]
    try:
        vectors = encode(texts)
        scores = vectors[:len(draft)] @ vectors[len(draft):].T
    except Exception:
        # Optional native runtime and model files may be absent. Never report a semantic pass.
        scores = None
    copies = [shingles(row[1]) for row in sources]
    hits = []
    for i, (line, passage, _) in enumerate(draft):
        grams = shingles(passage)
        for j, (source, original, url) in enumerate(sources):
            exact = not grams.isdisjoint(copies[j])
            score = float(scores[i,j]) if scores is not None else None
            if exact or (score is not None and score >= THRESHOLD):
                hits.append(dict(line=line, draft=passage, source=source, original=original,
                                 url=url, exact=exact, cosine=round(score,3) if score is not None else None))
    hits.sort(key=lambda row:(row["exact"],row["cosine"] or 0), reverse=True)
    return dict(semantic=scores is not None, draftCount=len(draft), sourceCount=len(sources),
                matches=hits[:20], total=len(hits), threshold=THRESHOLD)
