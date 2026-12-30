"""Retriever RAG — Hybrid BM25 + Dense (BGE-large) qua RRF, lọc echelon, mở rộng glossary, chống trùng nguồn."""
from collections import Counter
import json
import math
import os
import pickle
import re

import faiss
from sentence_transformers import SentenceTransformer

from advisor import config

_embedder = None
_index = None
_chunks = None
_bm25 = None
_glossary = None

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokenize(text):
    return _TOKEN_RE.findall(text.lower())


class _SimpleBM25:
    """Okapi BM25 thuần Python (0 dependency ngoài, <1ms trên corpus CQB)."""

    def __init__(self, texts, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.docs = [Counter(_tokenize(t)) for t in texts]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avgdl = (sum(self.lens) / len(self.lens)) if self.lens else 1.0
        df = Counter()
        for d in self.docs:
            for tok in d:
                df[tok] += 1
        n = len(self.docs)
        self.idf = {tok: math.log(1.0 + (n - f + 0.5) / (f + 0.5)) for tok, f in df.items()}

    def scores(self, query):
        q_toks = _tokenize(query)
        out = [0.0] * len(self.docs)
        for i, d in enumerate(self.docs):
            dl = self.lens[i] or 1
            denom_norm = self.k1 * (1.0 - self.b + self.b * dl / self.avgdl)
            s = 0.0
            for tok in q_toks:
                tf = d.get(tok, 0)
                if tf:
                    s += self.idf.get(tok, 0.0) * (tf * (self.k1 + 1.0)) / (tf + denom_norm)
            out[i] = s
        return out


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
    global _embedder, _index, _chunks, _bm25
    if _index is None:
        if not (os.path.isfile(config.RAG_INDEX) and os.path.isfile(config.RAG_INDEX + ".pkl")):
            return None, None, None, None
        _embedder = SentenceTransformer(config.RAG_EMBED_MODEL, device="cpu")
        _index = faiss.read_index(config.RAG_INDEX)
        with open(config.RAG_INDEX + ".pkl", "rb") as f:
            _chunks = pickle.load(f)
        _bm25 = _SimpleBM25([c.get("embed_text", c["text"]) for c in _chunks])
    return _embedder, _index, _chunks, _bm25


def reset_cache():
    """Xóa cache in-memory sau khi rebuild index."""
    global _index, _chunks, _bm25, _glossary
    _index = None
    _chunks = None
    _bm25 = None
    _glossary = None


def retrieve(scene_desc, k=config.RAG_TOP_K, echelons=config.RAG_DEFAULT_ECHELONS,
             category=None, hybrid=config.RAG_HYBRID_BM25,
             max_per_source=config.RAG_MAX_PER_SOURCE):
    """Truy xuất top-k chunk: Hybrid BM25 + Dense RRF, lọc echelon, chống trùng file nguồn."""
    embedder, index, chunks, bm25 = _load()
    if index is None or not chunks:
        return []
    enriched = expand_query_with_glossary(scene_desc)
    vec = embedder.encode([enriched], normalize_embeddings=True).astype("float32")
    n_total = len(chunks)
    dense_scores, dense_idxs = index.search(vec, n_total)

    allow_ech = {e.lower() for e in echelons} if echelons else None
    allow_cat = category.lower() if category else None

    def _allowed(i):
        c = chunks[i]
        if allow_ech and c.get("echelon", "all").lower() not in allow_ech:
            return False
        if allow_cat and c.get("category", "").lower() != allow_cat:
            return False
        return True

    if hybrid and bm25 is not None:
        # Reciprocal Rank Fusion (RRF): kết hợp thứ hạng Dense + BM25 (tăng recall thuật ngữ/mã tài liệu)
        rrf_k = 60.0
        fused = {}
        rank_d = 0
        for i in dense_idxs[0]:
            if i < 0 or not _allowed(i):
                continue
            rank_d += 1
            fused[int(i)] = fused.get(int(i), 0.0) + 1.0 / (rrf_k + rank_d)

        b_scores = bm25.scores(enriched)
        b_ranked = sorted(
            (i for i in range(n_total) if b_scores[i] > 0.0 and _allowed(i)),
            key=lambda i: b_scores[i],
            reverse=True,
        )
        for rank_b, i in enumerate(b_ranked, 1):
            fused[i] = fused.get(i, 0.0) + 0.65 / (rrf_k + rank_b)

        ranked_items = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)
    else:
        ranked_items = [
            (int(i), float(s))
            for s, i in zip(dense_scores[0], dense_idxs[0])
            if i >= 0 and _allowed(i)
        ]

    # Diversity cap: tối đa `max_per_source` chunk/file nguồn trong top-k (chống lặp nguồn)
    results = []
    deferred = []
    src_counts = Counter()
    for i, score in ranked_items:
        c = chunks[i]
        src = c["source"]
        item = {
            "text": c["text"],
            "vi_guidance": c.get("vi_guidance", ""),
            "source": src,
            "doc_id": c.get("doc_id", ""),
            "title": c.get("title", ""),
            "echelon": c.get("echelon", "all"),
            "category": c.get("category", "general"),
            "atomic": bool(c.get("atomic", False)),
            "score": round(float(score), 5),
        }
        if max_per_source and src_counts[src] >= max_per_source:
            deferred.append(item)
            continue
        src_counts[src] += 1
        results.append(item)
        if len(results) >= k:
            break

    # Nếu chưa đủ k do số file nguồn ít hơn k, lấp thêm từ phần deferred
    if len(results) < k and deferred:
        results.extend(deferred[:k - len(results)])
    return results
