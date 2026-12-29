"""Retriever RAG — top-k chunk theo scene_desc."""
import pickle

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from advisor import config

_embedder = None
_index = None
_chunks = None


def _load():
    global _embedder, _index, _chunks
    if _index is None:
        _embedder = SentenceTransformer(config.RAG_EMBED_MODEL)
        _index = faiss.read_index(config.RAG_INDEX)
        with open(config.RAG_INDEX + ".pkl", "rb") as f:
            _chunks = pickle.load(f)
    return _embedder, _index, _chunks


def retrieve(scene_desc, k=config.RAG_TOP_K):
    embedder, index, chunks = _load()
    vec = embedder.encode([scene_desc], normalize_embeddings=True).astype("float32")
    _, idx = index.search(vec, k)
    return [{"text": chunks[i]["text"], "source": chunks[i]["source"]} for i in idx[0]]
