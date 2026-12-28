"""Run after build-render.sh on Linux. Uses a private in-memory SQLite database."""
import os
import resource
import sys

from fastapi.testclient import TestClient

os.environ.update(DATABASE_URL="sqlite+aiosqlite:///:memory:", PREWARM_MODELS="false", INFERENCE_BACKEND="onnx")

from app.main import app
from app.services.embedding import get_embedding_service
from app.services.reranking import get_reranking_service


def report(stage):
    print(stage, "peak RSS MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    assert "torch" not in sys.modules


with TestClient(app) as client:
    assert client.get("/api/v1/health").json()["status"] == "ok"
    assert client.get("/api/v1/health/ready").json()["status"] == "ready"
    assert client.get("/api/v1/projects").status_code == 200
    assert "onnxruntime" not in sys.modules
    report("startup")
    encoder = get_embedding_service()
    vectors = encoder.embed_batch(["Paris is the capital of France.", "hello " * 800])
    assert len(vectors) == 2 and len(vectors[0]) == 384
    assert abs(sum(x*x for x in vectors[0]) - 1) < 1e-5
    assert vectors[0] == encoder.embed_text("Paris is the capital of France.")
    report("embedding")
    candidates = [{"text": "grass " * 800}, {"text": "Paris is the capital of France."}]
    ranked = get_reranking_service().rerank("What is the capital of France?", candidates, 2)
    assert ranked[0]["text"].startswith("Paris")
    assert ranked[0]["reranker_score"] > ranked[1]["reranker_score"]
    report("reranking")
