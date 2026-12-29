#!/bin/bash
# Setup advisor trên LAPTOP (i7-12700H + RTX 3050) — chạy 1 lần
# GPU cho YOLO, CPU cho VLM+LLM (AVX2 — Intel 12th Gen không hỗ trợ AVX-512)
set -e
cd "$(dirname "$0")/.."

echo "=== 1. Python deps (CPU) ==="
# Lưu ý: trên Intel 12th Gen (không AVX-512), wheel dựng sẵn có thể lỗi 0xc000001d ->
# build từ source với CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX512=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON"
.venv/Scripts/python -m pip install -q llama-cpp-python sentence-transformers faiss-cpu

echo "=== 2. VLM model (~1.84GB) + mmproj (~806MB) ==="
mkdir -p advisor/models
[ -f advisor/models/qwen2.5-vl-3b-q4km.gguf ] || \
  curl -L --fail -o advisor/models/qwen2.5-vl-3b-q4km.gguf \
  https://huggingface.co/ggml-org/Qwen2.5-VL-3B-Instruct-GGUF/resolve/main/Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf
[ -f advisor/models/mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf ] || \
  curl -L --fail -o advisor/models/mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf \
  https://huggingface.co/ggml-org/Qwen2.5-VL-3B-Instruct-GGUF/resolve/main/mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf

echo "=== 3. Ollama LLM (qwen2.5:3b) ==="
ollama pull qwen2.5:3b

echo "=== 4. Verify ==="
.venv/Scripts/python -m advisor.verify_vlm
echo "DONE: chay HUD: .venv\\Scripts\\python -m heretic.heretic_phase4_hud --advisor"
