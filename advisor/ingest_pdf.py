"""Công cụ trích chọn chương/trang từ file PDF công khai sang Markdown có frontmatter.

Dùng khi người dùng tải bản PDF đầy đủ (ATP 3-21.8, TC 3-21.76, MCRP 12-10B.1,
ATTP 3-06.11, TC 90-1, TC 3-21.75, TC 3-22.9, MCRP 3-10A.4, ATP 3-06.20) vào
`advisor/raw_pdfs/` và muốn trích riêng chương mục cần thiết vào `advisor/corpus/`
mà không đổ nguyên cuốn trăm trang gây nhiễu RAG.

Ví dụ:
    .venv/Scripts/python -m advisor.ingest_pdf \\
        --pdf advisor/raw_pdfs/atp3_21x8.pdf --pages 405-420 \\
        --doc-id "ATP 3-21.8" --title "Battle Drill 6 - Enter and Clear a Room" \\
        --echelon fireteam --category battle_drill --atomic \\
        --out advisor/corpus/drills/atp_3_21_8_bd6_pdf.md
"""
import argparse
import os
import re


def parse_pages(spec, total):
    """Parse chuỗi trang dạng '10-15,22,30-32' (1-indexed) -> list 0-indexed."""
    pages = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            lo = max(1, int(a))
            hi = min(total, int(b))
            pages.extend(range(lo - 1, hi))
        else:
            p = int(part)
            if 1 <= p <= total:
                pages.append(p - 1)
    return sorted(set(pages))


def clean_pdf_text(text):
    """Dọn header/footer số trang và khoảng trắng thừa sau khi trích PDF."""
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            lines.append("")
            continue
        if re.fullmatch(r"\d+(-\d+)?", s):  # số trang đứng riêng (vd: "4-12", "103")
            continue
        lines.append(s)
    joined = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", joined).strip()


def extract_pdf(pdf_path, page_spec=None):
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Cần cài pypdf trước khi trích PDF: pip install pypdf") from exc
    reader = PdfReader(pdf_path)
    idxs = parse_pages(page_spec, len(reader.pages)) if page_spec else list(range(len(reader.pages)))
    chunks = []
    for i in idxs:
        raw = reader.pages[i].extract_text() or ""
        cleaned = clean_pdf_text(raw)
        if cleaned:
            chunks.append(cleaned)
    return "\n\n".join(chunks), len(idxs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--pages", help="Ví dụ: 12-25,40-48 (1-indexed; bỏ trống = toàn bộ)")
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--echelon", default="squad",
                    choices=["individual", "fireteam", "squad", "platoon", "all"])
    ap.add_argument("--category", default="general")
    ap.add_argument("--atomic", action="store_true",
                    help="Giữ nguyên 1 chunk duy nhất (dùng cho Battle Drill)")
    ap.add_argument("--out", required=True, help="Đường dẫn file .md xuất ra")
    args = ap.parse_args()

    body, n_pages = extract_pdf(args.pdf, args.pages)
    frontmatter = (
        f"---\n"
        f"doc_id: {args.doc_id}\n"
        f"title: {args.title}\n"
        f"echelon: {args.echelon}\n"
        f"category: {args.category}\n"
        f"atomic: {'true' if args.atomic else 'false'}\n"
        f"---\n\n"
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(frontmatter + body + "\n")
    print(f"[INGEST] {args.pdf} ({n_pages} trang) -> {args.out} ({len(body)} ký tự)")


if __name__ == "__main__":
    main()
