"""Cấu hình advisor (VLM + LLM + RAG, CPU song song với YOLO GPU)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# VLM — Qwen2.5-VL-3B (llama.cpp Q4_K_M), mô tả cảnh + YOLO metadata
VLM_MODEL = os.environ.get("ADVISOR_VLM_MODEL", os.path.join(HERE, "models", "qwen2.5-vl-3b-q4km.gguf"))
VLM_INTERVAL_S = 30.0          # chạy mỗi 30s (luồng chậm)
VLM_TEMPERATURE = 0.3

# LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama)
LLM_MODEL = os.environ.get("ADVISOR_LLM_MODEL", "qwen2.5:3b")
LLM_INTERVAL_S = 30.0
LLM_TEMPERATURE = 0.2

# RAG
RAG_CORPUS_DIR = os.path.join(HERE, "corpus")
RAG_INDEX = os.path.join(HERE, "rag_index.faiss")
RAG_TOP_K = 5
RAG_EMBED_MODEL = "BAAI/bge-large-en-v1.5"

# Dedup
DEDUP_TTL_S = 60.0             # sau mỗi đề xuất, dừng 60s rồi phân tích lại
SCENE_CLUSTER_N = 50
