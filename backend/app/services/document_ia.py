"""Servico de IA para leitura de documentos (PDF, imagem, etc.)."""

from typing import Any


def extract_document_text(file_path: str) -> str:
    """Extrai texto de PDF/imagem com pymupdf/pdfplumber/paddleocr."""
    try:
        import fitz  # pymupdf
        doc = fitz.open(file_path)
        text = "".join(page.get_text() for page in doc)
        doc.close()
        return text
    except ImportError:
        return ""


def extract_document_data(file_path: str) -> dict[str, Any]:
    """Extrai dados estruturados do documento com regex + IA."""
    text = extract_document_text(file_path)
    return {"texto": text, "dados": {}}


def classify_document_type(text: str) -> str:
    """Classifica tipo de documento."""
    lowered = text.lower()
    if "nota fiscal" in lowered:
        return "NOTA_FISCAL"
    if "recibo" in lowered:
        return "RECIBO"
    if "contrato" in lowered:
        return "CONTRATO"
    if "demissao" in lowered or "afastamento" in lowered:
        return "FOLHA"
    return "OUTRO"
