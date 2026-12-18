# /// script
# requires-python = ">=3.10"
# dependencies = ["onnxruntime", "tokenizers", "huggingface_hub", "numpy", "rapidfuzz"]
# ///
"""judge_tools.py - the numeric tools of the judge: Levenshtein + cosine.

  uv run judge_tools.py FILE_A FILE_B   -> JSON {levenshtein_sim, cosine_sim, cosine_dist}
  uv run judge_tools.py --demo          -> the ORIG / R1 / R3 table of step 6

cosine_sim uses paraphrase-multilingual-MiniLM-L12-v2 (the course model:
384 numbers per sentence, 50+ languages). We run the model's official ONNX
export with mean pooling and L2 normalisation - exactly what
sentence-transformers does - so the heavy torch library is not needed.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from rapidfuzz.distance import Levenshtein

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _model():
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(hf_hub_download(MODEL, "tokenizer.json"))
    tok.enable_truncation(max_length=128)
    tok.enable_padding()
    sess = ort.InferenceSession(hf_hub_download(MODEL, "onnx/model.onnx"),
                                providers=["CPUExecutionProvider"])
    return tok, sess


def embed(texts: list[str]) -> np.ndarray:
    """Normalised sentence embeddings (mean pooling over the tokens)."""
    tok, sess = _model()
    enc = tok.encode_batch(texts)
    ids = np.array([e.ids for e in enc], dtype=np.int64)
    mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
    feeds = {"input_ids": ids, "attention_mask": mask}
    if "token_type_ids" in {i.name for i in sess.get_inputs()}:
        feeds["token_type_ids"] = np.zeros_like(ids)
    hidden = sess.run(None, feeds)[0]
    m = mask[..., None].astype(np.float32)
    vec = (hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None)
    return vec / np.linalg.norm(vec, axis=1, keepdims=True)


def cosine_sim(a: str, b: str) -> float:
    va, vb = embed([a, b])
    return float(np.dot(va, vb))


def levenshtein_sim(a: str, b: str) -> float:
    """1 - edit distance / max(len)."""
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b))


def metrics(a: str, b: str) -> dict:
    c = cosine_sim(a, b)
    return {"levenshtein_sim": round(levenshtein_sim(a, b), 4),
            "cosine_sim": round(c, 4), "cosine_dist": round(1 - c, 4)}


ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."

if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        print(" pair         levenshtein cosine cos_dist")
        for name, other in (("ORIG vs R1", R1), ("ORIG vs R3", R3)):
            m = metrics(ORIG, other)
            print(f" {name}   {m['levenshtein_sim']:.2f}        {m['cosine_sim']:.2f}   {m['cosine_dist']:.2f}")
    elif len(sys.argv) == 3:
        a, b = (Path(p).read_text(encoding="utf-8").strip() for p in sys.argv[1:])
        print(json.dumps(metrics(a, b)))
    else:
        print(__doc__.strip())
        sys.exit(2)
