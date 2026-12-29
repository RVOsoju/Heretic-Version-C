---
phase: 2
title: "RAG corpus + retriever"
status: pending
priority: P1
effort: "2d"
dependencies: [phase-01]
---

# Phase 2: RAG corpus

## Overview
Tài liệu CQB/đô thị (user gom: FM 3-06-25, FM 7-20-10, bài báo...) → chunk 512 token
→ embedding BGE-large → FAISS index. Retriever lấy top-5 theo scene_desc.

## Implementation Steps
1. `advisor/rag_index.py`: build FAISS từ `advisor/corpus/` (PDF/EPUB → text).
2. `advisor/retriever.py`: `retrieve(scene_desc, k=5)` → list chunk + source.
3. Test: scene "lính ẩn sau tường" → top-5 đúng FM 3-06-25.

## Success Criteria
- [ ] Index build từ ≥20 tài liệu, retrieval <1s
- [ ] Top-5 precision ≥60% trên 10 scene test
