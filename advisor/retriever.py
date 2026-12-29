"""Retriever RAG — top-k chunk theo scene_desc với lọc echelon & mở rộng từ điển Anh-Việt."""
import json
import os
import pickle

import faiss
from sentence_transformers import SentenceTransformer

from advisor import config

_embedder = None
_index = None
_chunks = None
_glossary = None


def _load_glossary():
    global _glossary
    if _glossary is None:
        if os.path.isfile(config.RAG_GLOSSARY):
            with open(config.RAG_GLOSSARY, encoding="utf-8") as f:
                _glossary = json.load(f)
        else:
            _glossary = []
    return _glossary


def expand_query_with_glossary(query):
    """Nhận diện thuật ngữ/viết tắt Anh-Việt trong query để bổ sung từ khóa doctrine chuẩn."""
    q_low = query.lower()
    extras = []
    for entry in _load_glossary():
        en = entry.get("en", "")
        vi = entry.get("vi", "")
        aliases = entry.get("aliases", [])
        triggers = [en, vi] + list(aliases)
        if any(t and t.lower() in q_low for t in triggers):
            hint = entry.get("query_hint") or en
            if hint and hint.lower() not in q_low and hint not in extras:
                extras.append(hint)
    if not extras:
        return query
    return f"{query} | Tactical concepts: {'; '.join(extras[:6])}"


def _load():
    global _embedder, _index, _chunks
    if _index is None:
        if not (os.path.isfile(config.RAG_INDEX) and os.path.isfile(config.RAG_INDEX + ".pkl")):
            return None, None, None
        _embedder = SentenceTransformer(config.RAG_EMBED_MODEL, device="cpu")
        _index = faiss.read_index(config.RAG_INDEX)
        with open(config.RAG_INDEX + ".pkl", "rb") as f:
            _chunks = pickle.load(f)
    return _embedder, _index, _chunks


def reset_cache():
    """Xóa cache in-memory sau khi rebuild index."""
    global _index, _chunks, _glossary
    _index = None
    _chunks = None
    _glossary = None


def retrieve(scene_desc, k=config.RAG_TOP_K, echelons=config.RAG_DEFAULT_ECHELONS,
             category=None):
    """Truy xuất top-k chunk, lọc theo echelon (mặc định individual/fireteam/squad/all)."""
    embedder, index, chunks = _load()
    if index is None or not chunks:
        return []
    enriched = expand_query_with_glossary(scene_desc)
    vec = embedder.encode([enriched], normalize_embeddings=True).astype("float32")
    fetch_k = min(len(chunks), max(k * 4, 20))
    scores, idxs = index.search(vec, fetch_k)

    allow_ech = {e.lower() for e in echelons} if echelons else None
    allow_cat = category.lower() if category else None

    results = []
    for score, i in zip(scores[0], idxs[0]):
        if i < 0:
            continue
        c = chunks[i]
        if allow_ech and c.get("echelon", "all").lower() not in allow_ech:
            continue
        if allow_cat and c.get("category", "").lower() != allow_cat:
            continue
        results.append({
            "text": c["text"],
            "source": c["source"],
            "doc_id": c.get("doc_id", ""),
            "title": c.get("title", ""),
            "echelon": c.get("echelon", "all"),
            "category": c.get("category", "general"),
            "atomic": bool(c.get("atomic", False)),
            "score": round(float(score), 4),
        })
        if len(results) >= k:
            break
    return results
