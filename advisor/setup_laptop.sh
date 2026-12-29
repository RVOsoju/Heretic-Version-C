#!/bin/bash
# Setup advisor trên LAPTOP (i7-12700F + RTX 3050) — chạy 1 lần
# GPU cho YOLO, CPU cho VLM+LLM (llama.cpp AVX512)
set -e
cd "$(dirname "$0")/.."

echo "=== 1. Python deps (CPU) ==="
.venv/Scripts/python -m pip install -q llama-cpp-python sentence-transformers faiss-cpu

echo "=== 2. VLM model (~2.2GB) ==="
mkdir -p advisor/models
[ -f advisor/models/qwen2.5-vl-3b-q4km.gguf ] || \
  wget -q -O advisor/models/qwen2.5-vl-3b-q4km.gguf \
  https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct-GGUF/resolve/main/Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf

echo "=== 3. Ollama LLM (qwen2.5:3b) ==="
ollama pull qwen2.5:3b

echo "=== 4. Verify ==="
.venv/Scripts/python -m advisor.verify_vlm
echo "DONE: chay HUD: .venv\\Scripts\\python -m heretic.heretic_phase4_hud --advisor"
