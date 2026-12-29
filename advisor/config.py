"""Cấu hình advisor (VLM + LLM + RAG, CPU song song với YOLO GPU)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# VLM — Qwen2.5-VL-3B (llama.cpp Q4_K_M + mmproj), mô tả cảnh + YOLO metadata
VLM_MODEL = os.environ.get("ADVISOR_VLM_MODEL", os.path.join(HERE, "models", "qwen2.5-vl-3b-q4km.gguf"))
VLM_MMPROJ = os.environ.get("ADVISOR_VLM_MMPROJ", os.path.join(HERE, "models", "mmproj-Qwen2.5-VL-3B-Instruct-Q8_0.gguf"))
VLM_MAX_IMAGE_SIDE = 512       # resize khung trước khi đưa vào VLM (~180 token ảnh, ~11s CPU)
VLM_THREADS = int(os.environ.get("ADVISOR_CPU_THREADS", "6"))  # chừa luồng CPU cho YOLO + decode video
VLM_INTERVAL_S = 30.0          # nghỉ 30s giữa các chu kỳ phân tích (luồng chậm tuần tự)
VLM_TEMPERATURE = 0.3

# LLM advisor — Qwen2.5-3B (tái dùng SLM qua Ollama, ép CPU để nhường VRAM cho YOLO)
LLM_MODEL = os.environ.get("ADVISOR_LLM_MODEL", "qwen2.5:3b")
LLM_NUM_GPU = int(os.environ.get("ADVISOR_LLM_NUM_GPU", "0"))
LLM_NUM_THREAD = int(os.environ.get("ADVISOR_CPU_THREADS", "6"))
LLM_INTERVAL_S = 30.0
LLM_TEMPERATURE = 0.2

# RAG
RAG_CORPUS_DIR = os.path.join(HERE, "corpus")
RAG_INDEX = os.path.join(HERE, "rag_index.faiss")
RAG_GLOSSARY = os.path.join(RAG_CORPUS_DIR, "glossary_cqb_en_vi.json")
RAG_TOP_K = 5
RAG_LLM_TOP_K = 3              # truyền top-3 chunk không trùng nguồn vào LLM 3B (giảm latency ~35%)
RAG_EMBED_MODEL = "BAAI/bge-large-en-v1.5"
RAG_DEFAULT_ECHELONS = ("individual", "fireteam", "squad", "all")
RAG_HYBRID_BM25 = True         # kết hợp BM25 từ khóa + Dense BGE-large qua RRF
RAG_MAX_PER_SOURCE = 1         # tối đa 1 chunk/file nguồn trong top-K để chống trùng lặp

# Dedup
DEDUP_TTL_S = 60.0             # sau mỗi đề xuất, dừng 60s rồi phân tích lại
SCENE_CLUSTER_N = 50
