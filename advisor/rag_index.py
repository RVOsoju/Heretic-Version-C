"""Build FAISS index từ corpus CQB/đô thị (advisor/corpus/*.md, *.txt).

Hỗ trợ:
  - YAML frontmatter metadata: doc_id, title, echelon (individual|fireteam|squad|platoon|all),
    category (battle_drill|urban_movement|breaching|cover_concealment|evaluation|roe_pid|glossary|playbook),
    atomic (true -> giữ nguyên 1 chunk duy nhất, không bao giờ cắt đôi Battle Drill).
  - Chunking theo heading/đoạn (~512 token, overlap ~64 token) cho tài liệu dài.
  - Lưu advisor/rag_index.faiss + advisor/rag_index.faiss.pkl (chứa text + metadata).
"""
import os
import pickle
import re

import faiss
import yaml
from sentence_transformers import SentenceTransformer

from advisor import config

CHUNK_CHARS = 2800      # đủ chứa trọn 1 section Anh + khối khuyến nghị chuẩn Tiếng Việt
OVERLAP_CHARS = 64 * 4  # ~64 token overlap để không đứt ngữ cảnh
_VI_BLOCK_RE = re.compile(r"\n*###\s+Khuyến nghị tác chiến chuẩn[^\n]*\n([\s\S]*)$")


def _split_en_and_vi(section_text):
    """Tách phần tiếng Anh (để embed/BM25 giữ nguyên retrieval) và khối khuyến nghị VI chuẩn."""
    m = _VI_BLOCK_RE.search(section_text)
    if not m:
        return section_text.strip(), ""
    en_part = section_text[:m.start()].strip()
    vi_part = m.group(1).strip()
    return en_part, vi_part


def parse_frontmatter(raw_text):
    """Tách YAML frontmatter '---\\n...\\n---' khỏi nội dung Markdown."""
    if raw_text.startswith("---"):
        parts = raw_text.split("---", 2)
        if len(parts) == 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
                if isinstance(meta, dict):
                    return meta, parts[2].strip()
            except Exception:
                pass
    return {}, raw_text.strip()


def load_corpus():
    """Đọc tất cả .txt/.md trong RAG_CORPUS_DIR -> list {text, source, meta}."""
    docs = []
    if not os.path.isdir(config.RAG_CORPUS_DIR):
        return docs
    for root, _, files in os.walk(config.RAG_CORPUS_DIR):
        for f in sorted(files):
            if not f.endswith((".txt", ".md")):
                continue
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, config.RAG_CORPUS_DIR).replace("\\", "/")
            with open(full_path, encoding="utf-8", errors="ignore") as fh:
                meta, body = parse_frontmatter(fh.read())
            if not body:
                continue
            docs.append({
                "text": body,
                "source": rel_path,
                "doc_id": str(meta.get("doc_id", os.path.splitext(f)[0])),
                "title": str(meta.get("title", os.path.splitext(f)[0])),
                "echelon": str(meta.get("echelon", "all")).lower(),
                "category": str(meta.get("category", "general")).lower(),
                "atomic": bool(meta.get("atomic", False)),
            })
    return docs


def _split_sections(text):
    """Tách Markdown theo heading cấp 2 (## ) để giữ trọn ý theo mục."""
    parts = re.split(r"(?m)(?=^##\s+)", text)
    return [p.strip() for p in parts if p.strip()]


def _chunk_section(section, max_chars=CHUNK_CHARS, overlap=OVERLAP_CHARS):
    """Chia 1 mục dài theo ranh giới đoạn văn (\n\n) kèm overlap."""
    if len(section) <= max_chars:
        return [section]
    paras = [p.strip() for p in re.split(r"\n\s*\n", section) if p.strip()]
    out, buf = [], ""
    for p in paras:
        if not buf:
            buf = p
        elif len(buf) + 2 + len(p) <= max_chars:
            buf = buf + "\n\n" + p
        else:
            out.append(buf)
            tail = buf[-overlap:].strip() if overlap and len(buf) > overlap else ""
            buf = (tail + "\n\n" + p).strip() if tail else p
    if buf:
        out.append(buf)
    # Fallback nếu 1 đoạn đơn vượt quá max_chars
    final = []
    for item in out:
        if len(item) <= max_chars:
            final.append(item)
        else:
            step = max(200, max_chars - overlap)
            for i in range(0, len(item), step):
                final.append(item[i:i + max_chars].strip())
    return final


def chunk_docs(docs, max_chars=CHUNK_CHARS, overlap=OVERLAP_CHARS):
    """Tạo danh sách chunk có metadata. File `atomic=True` (Battle Drill) KHÔNG bị cắt đôi."""
    chunks = []
    for d in docs:
        header = f"[{d['doc_id']} | echelon:{d['echelon']} | {d['category']}] {d['title']}"
        if d["atomic"]:
            en_part, vi_part = _split_en_and_vi(d["text"])
            chunks.append({
                "text": f"{header}\n{d['text']}",
                "embed_text": f"{header}\n{en_part}",
                "vi_guidance": vi_part,
                "source": d["source"],
                "doc_id": d["doc_id"],
                "title": d["title"],
                "echelon": d["echelon"],
                "category": d["category"],
                "atomic": True,
            })
            continue
        for sec in _split_sections(d["text"]):
            en_sec, vi_sec = _split_en_and_vi(sec)
            for piece in _chunk_section(sec, max_chars=max_chars, overlap=overlap):
                en_p, vi_p = _split_en_and_vi(piece)
                chunks.append({
                    "text": f"{header}\n{piece}",
                    "embed_text": f"{header}\n{en_p or en_sec}",
                    "vi_guidance": vi_p or vi_sec,
                    "source": d["source"],
                    "doc_id": d["doc_id"],
                    "title": d["title"],
                    "echelon": d["echelon"],
                    "category": d["category"],
                    "atomic": False,
                })
    return chunks


def build(device="cpu"):
    docs = load_corpus()
    if not docs:
        raise RuntimeError(f"Không có file .md/.txt nào trong {config.RAG_CORPUS_DIR}")
    chunks = chunk_docs(docs)
    atomic_n = sum(1 for c in chunks if c["atomic"])
    vi_n = sum(1 for c in chunks if c.get("vi_guidance"))
    print(f"[RAG] {len(docs)} docs -> {len(chunks)} chunks ({atomic_n} atomic, {vi_n} with vetted VI)")
    embedder = SentenceTransformer(config.RAG_EMBED_MODEL, device=device)
    vecs = embedder.encode(
        [c.get("embed_text", c["text"]) for c in chunks],
        normalize_embeddings=True,
    ).astype("float32")
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, config.RAG_INDEX)
    with open(config.RAG_INDEX + ".pkl", "wb") as f:
        pickle.dump(chunks, f)
    print(f"[RAG] index -> {config.RAG_INDEX} ({index.ntotal} vecs, dim={vecs.shape[1]})")


if __name__ == "__main__":
    build()
