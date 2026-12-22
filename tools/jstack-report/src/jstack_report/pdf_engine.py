"""PDF generation and round-trip verification powered by pdf_oxide."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pdf_oxide import Pdf, PdfDocument


@dataclass(frozen=True)
class PdfVerification:
    """Result of verifying a generated PDF with pdf_oxide.PdfDocument."""

    path: Path
    size_bytes: int
    page_count: int
    extracted_chars: int
    preview: str


def _finalize_pdf(
    pdf: Any,
    output_path: Path,
    title: str | None = None,
    author: str | None = None,
    pdf_cfg: dict[str, Any] | None = None,
) -> PdfVerification:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cfg = pdf_cfg or {}
    pdf.save(str(output_path))

    if cfg.get("set_metadata", True) and (title or author):
        doc = PdfDocument(str(output_path))
        if title and hasattr(doc, "set_title"):
            doc.set_title(title)
        if author and hasattr(doc, "set_author"):
            doc.set_author(author)
        doc.save(str(output_path))

    return verify_pdf(output_path)


def render_html_to_pdf(
    html_content: str,
    output_path: Path,
    title: str | None = None,
    author: str | None = None,
    pdf_cfg: dict[str, Any] | None = None,
) -> PdfVerification:
    """Compile Google SRE-styled HTML/CSS to PDF using pdf_oxide and verify round-trip."""
    pdf = Pdf.from_html(html_content)
    return _finalize_pdf(pdf, output_path, title=title, author=author, pdf_cfg=pdf_cfg)


def render_markdown_to_pdf(
    markdown: str,
    output_path: Path,
    title: str | None = None,
    author: str | None = None,
    pdf_cfg: dict[str, Any] | None = None,
) -> PdfVerification:
    """Compile Markdown to PDF using pdf_oxide and verify the output round-trip."""
    pdf = Pdf.from_markdown(markdown)
    return _finalize_pdf(pdf, output_path, title=title, author=author, pdf_cfg=pdf_cfg)


def verify_pdf(path: Path) -> PdfVerification:
    """Open a PDF with pdf_oxide.PdfDocument and verify pages and extracted text."""
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    size_bytes = path.stat().st_size
    doc = PdfDocument(str(path))
    page_count = int(doc.page_count)
    if page_count < 1:
        raise ValueError(f"Generated PDF {path} has 0 pages")

    extracted_parts: list[str] = []
    for idx in range(page_count):
        extracted_parts.append(doc.extract_text(idx) or "")

    full_text = "\n".join(extracted_parts).strip()
    if not full_text:
        raise ValueError(f"Generated PDF {path} contains no extractable text")

    preview = full_text[:240].replace("\n", " ")
    return PdfVerification(
        path=path,
        size_bytes=size_bytes,
        page_count=page_count,
        extracted_chars=len(full_text),
        preview=preview,
    )
