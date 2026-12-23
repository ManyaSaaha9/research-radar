from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import fitz  # PyMuPDF

from app.pdf_processing.cleaner import clean_page_text
from app.pdf_processing.section_parser import extract_sections, parse_authors_from_header


@dataclass
class ExtractedPaperData:
    page_count: int
    is_scanned: bool
    status_message: str
    title: str
    authors: List[str]
    abstract: Optional[str]
    keywords: List[str]
    sections: Dict[str, str]
    section_pages: Dict[str, List[int]]
    raw_page_texts: List[Dict[str, object]] = field(default_factory=list)


def _infer_title_from_first_page(page: fitz.Page, metadata_title: str, fallback_filename: str) -> str:
    """Choose the largest prominent heading block on page 1, falling back to metadata or filename."""
    try:
        page_dict = page.get_text("dict")
        candidates = []
        for block in page_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            bbox = block.get("bbox", [0, 0, 0, 0])
            if bbox[1] > page.rect.height * 0.45:
                continue
            lines_text = []
            max_font_size = 0.0
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    txt = span.get("text", "").strip()
                    if txt:
                        lines_text.append(txt)
                        max_font_size = max(max_font_size, float(span.get("size", 0.0)))
            joined = " ".join(lines_text).strip()
            if 6 <= len(joined) <= 220 and not joined.lower().startswith(("abstract", "arxiv:", "proceedings")):
                candidates.append((max_font_size, -bbox[1], joined))

        if candidates:
            candidates.sort(reverse=True)
            best_size, _, best_text = candidates[0]
            if best_size >= 11.5:
                return best_text
    except Exception:
        pass

    meta_clean = (metadata_title or "").strip()
    if meta_clean and not meta_clean.lower().startswith(("microsoft word", "untitled", "latex")):
        return meta_clean

    return Path(fallback_filename).stem.replace("_", " ").replace("-", " ").strip() or fallback_filename


def extract_pdf_content(file_path: Path, original_filename: str) -> ExtractedPaperData:
    """Extract text, metadata, page numbers, and academic sections from a PDF using PyMuPDF."""
    try:
        doc = fitz.open(str(file_path))
    except Exception as exc:
        raise ValueError(f"Unable to open PDF '{original_filename}': {exc}") from exc

    try:
        page_count = len(doc)
        if page_count == 0:
            raise ValueError(f"PDF '{original_filename}' has 0 pages.")

        pages: List[Dict[str, object]] = []
        total_alnum_chars = 0
        total_images = 0

        for idx, page in enumerate(doc, start=1):
            raw_text = page.get_text("text") or ""
            cleaned_text = clean_page_text(raw_text)
            total_alnum_chars += sum(1 for ch in cleaned_text if ch.isalnum())
            total_images += len(page.get_images(full=False))
            pages.append({"page_number": idx, "text": cleaned_text})

        avg_chars = total_alnum_chars / max(page_count, 1)
        is_scanned = total_alnum_chars < 80 or (avg_chars < 30 and total_images > 0)

        metadata = doc.metadata or {}
        if is_scanned:
            title = Path(original_filename).stem.replace("_", " ").strip() or original_filename
            return ExtractedPaperData(
                page_count=page_count,
                is_scanned=True,
                status_message=(
                    "This PDF appears to be scanned or image-only with no selectable text. "
                    "OCR is not enabled in this version—please upload a text-selectable PDF."
                ),
                title=title,
                authors=[],
                abstract=None,
                keywords=[],
                sections={},
                section_pages={},
                raw_page_texts=pages,
            )

        title = _infer_title_from_first_page(
            doc[0],
            metadata.get("title", ""),
            original_filename,
        )
        authors = parse_authors_from_header(
            str(pages[0]["text"]),
            title,
            metadata.get("author", ""),
        )
        parsed = extract_sections(pages)

        return ExtractedPaperData(
            page_count=page_count,
            is_scanned=False,
            status_message="Text and structured sections extracted successfully.",
            title=title,
            authors=authors,
            abstract=parsed["abstract"],
            keywords=parsed["keywords"],
            sections=parsed["sections"],
            section_pages=parsed["section_pages"],
            raw_page_texts=pages,
        )
    finally:
        doc.close()
