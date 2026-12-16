"""Extracao de texto de arquivos (PDF, Office, texto)."""

import os


def extract_text(path: str, filename: str = "") -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        try:
            import pymupdf

            doc = pymupdf.open(path)
            txt = "\n".join(page.get_text() for page in doc)
            doc.close()
            return txt
        except Exception:
            pass
    if ext in (".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt"):
        try:
            from markitdown import MarkItDown

            res = MarkItDown().convert(path)
            return res.text_content or ""
        except Exception:
            pass
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception:
        pass
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8", errors="ignore")
    except Exception:
        return ""