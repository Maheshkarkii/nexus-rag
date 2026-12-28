#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements-render.txt
mkdir -p .models
fetch() {
  curl --retry 3 -fsSL "https://huggingface.co/$1/resolve/$2/$3" -o ".models/$4"
  echo "$5  .models/$4" | sha256sum -c -
}
embedding=sentence-transformers/all-MiniLM-L6-v2
emb_rev=1110a243fdf4706b3f48f1d95db1a4f5529b4d41
ranking=cross-encoder/ms-marco-MiniLM-L-6-v2
rank_rev=233902d25c440f23af6f7d6e94d2946bac0bee0a
fetch "$embedding" "$emb_rev" tokenizer.json embedding.json be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037
fetch "$embedding" "$emb_rev" onnx/model_quint8_avx2.onnx embedding.onnx b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21
fetch "$ranking" "$rank_rev" tokenizer.json ranking.json d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66
fetch "$ranking" "$rank_rev" onnx/model_quint8_avx2.onnx ranking.onnx c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9
