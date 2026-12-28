"""CPU inference for the pinned MiniLM exports downloaded by build-render.sh."""

from pathlib import Path
from threading import RLock

import numpy as np

_ROOT = Path(__file__).resolve().parents[2] / ".models"
_LOCK = RLock()
_MODELS = {
    "embedding": ("sentence-transformers/all-MiniLM-L6-v2", 256),
    "ranking": ("cross-encoder/ms-marco-MiniLM-L-6-v2", 512),
}
_sessions = {}


def load(task, name):
    expected, limit = _MODELS[task]
    if name != expected:
        raise ValueError(f"ONNX {task} requires {expected}, got {name}")
    with _LOCK:
        if task not in _sessions:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            tokenizer = Tokenizer.from_file(str(_ROOT / f"{task}.json"))
            tokenizer.no_padding()
            tokenizer.enable_truncation(max_length=limit)
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = opts.inter_op_num_threads = 1
            opts.enable_cpu_mem_arena = False
            session = ort.InferenceSession(
                str(_ROOT / f"{task}.onnx"), opts, providers=["CPUExecutionProvider"]
            )
            _sessions[task] = (tokenizer, session)
        return _sessions[task]


def _run(model, text, pair=None):
    # Serialize both models and process one sequence at a time to bound peak RAM.
    with _LOCK:
        tokenizer, session = model
        tokens = tokenizer.encode(text.strip(), None if pair is None else pair.strip())
        inputs = {
            "input_ids": np.array([tokens.ids], dtype=np.int64),
            "attention_mask": np.array([tokens.attention_mask], dtype=np.int64),
            "token_type_ids": np.array([tokens.type_ids], dtype=np.int64),
        }
        return session.run(None, inputs)[0][0]


def embed(model, text):
    # all-MiniLM-L6-v2 includes Normalize after mean pooling. No padding in singletons.
    pooled = _run(model, text).mean(axis=0)
    return (pooled / max(np.linalg.norm(pooled), 1e-12)).tolist()


def predict(model, pairs):
    return [float(_run(model, query, text)[0]) for query, text in pairs]
