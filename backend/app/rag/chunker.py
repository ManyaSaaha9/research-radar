from dataclasses import dataclass
from typing import Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass
class TextChunk:
    chunk_id: str
    paper_id: int
    paper_title: str
    filename: str
    page_number: int
    chunk_index: int
    text: str


def build_paper_chunks(
    paper_id: int,
    paper_title: str,
    filename: str,
    raw_page_texts: List[Dict[str, object]],
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> List[TextChunk]:
    """Split extracted page texts into overlapping chunks while preserving page metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: List[TextChunk] = []
    for page_entry in raw_page_texts or []:
        page_number = int(page_entry.get("page_number", 1))
        page_text = str(page_entry.get("text", "") or "").strip()
        if not page_text:
            continue

        split_texts = splitter.split_text(page_text)
        for idx, segment in enumerate(split_texts):
            clean_seg = segment.strip()
            if len(clean_seg) < 20:
                continue
            chunks.append(
                TextChunk(
                    chunk_id=f"paper_{paper_id}_p{page_number}_c{idx}",
                    paper_id=paper_id,
                    paper_title=paper_title or filename,
                    filename=filename,
                    page_number=page_number,
                    chunk_index=idx,
                    text=clean_seg,
                )
            )

    return chunks
