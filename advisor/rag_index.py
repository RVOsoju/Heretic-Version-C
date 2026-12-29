"""Build FAISS index từ corpus CQB/đô thị (user gom: FM 3-06-25, FM 7-20-10...).
Chunk 512 token, embedding BGE-large, lưu advisor/rag_index.faiss.
"""
import os
import pickle

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from advisor import config

CHUNK_TOKENS = 512


def load_corpus():
    """Đọc tất cả .txt/.md trong RAG_CORPUS_DIR -> list {text, source}."""
    docs = []
    for root, _, files in os.walk(config.RAG_CORPUS_DIR):
        for f in files:
            if f.endswith((".txt", ".md")):
                with open(os.path.join(root, f), encoding="utf-8", errors="ignore") as fh:
                    docs.append({"text": fh.read(), "source": os.path.relpath(os.path.join(root, f), config.RAG_CORPUS_DIR)})
    return docs


def chunk_docs(docs, size=CHUNK_TOKENS):
    """Chunk ~512 token (~4 ký tự/token), giữ nguyên source."""
    chunks = []
    for d in docs:
        for i in range(0, len(d["text"]), size * 4):
            chunks.append({"text": d["text"][i:i + size * 4], "source": d["source"]})
    return chunks


def build():
    docs = load_corpus()
    chunks = chunk_docs(docs)
    print(f"[RAG] {len(docs)} docs -> {len(chunks)} chunks")
    embedder = SentenceTransformer(config.RAG_EMBED_MODEL)
    vecs = embedder.encode([c["text"] for c in chunks], normalize_embeddings=True).astype("float32")
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, config.RAG_INDEX)
    with open(config.RAG_INDEX + ".pkl", "wb") as f:
        pickle.dump(chunks, f)
    print(f"[RAG] index -> {config.RAG_INDEX} ({index.ntotal} vecs)")


if __name__ == "__main__":
    build()
