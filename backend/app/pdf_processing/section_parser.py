import re
from typing import Dict, List, Optional, Tuple


SECTION_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("abstract", re.compile(r"^(?:\d+(?:\.\d+)*\.?\s*)?abstract\b[:\-]?\s*(.*)$", re.IGNORECASE)),
    (
        "keywords",
        re.compile(r"^(?:keywords|index terms)\b[:\-]?\s*(.*)$", re.IGNORECASE),
    ),
    (
        "introduction",
        re.compile(r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?introduction\b[:\-]?\s*(.*)$", re.IGNORECASE),
    ),
    (
        "methodology",
        re.compile(
            r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:research\s+)?(?:methodology|methods|materials\s+and\s+methods|proposed\s+(?:system|method|approach|methodology|framework)|system\s+architecture)\b[:\-]?\s*(.*)$",
            re.IGNORECASE,
        ),
    ),
    (
        "results",
        re.compile(
            r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:experimental\s+)?(?:results(?:\s+and\s+discussion)?|evaluation|experiments|findings)\b[:\-]?\s*(.*)$",
            re.IGNORECASE,
        ),
    ),
    (
        "limitations",
        re.compile(
            r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:limitations|threats\s+to\s+validity|challenges\s+and\s+limitations)\b[:\-]?\s*(.*)$",
            re.IGNORECASE,
        ),
    ),
    (
        "future_work",
        re.compile(
            r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:future\s+(?:work|research|directions|scope))\b[:\-]?\s*(.*)$",
            re.IGNORECASE,
        ),
    ),
    (
        "conclusion",
        re.compile(
            r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:conclusions?(?:\s+and\s+future\s+(?:work|directions))?|summary)\b[:\-]?\s*(.*)$",
            re.IGNORECASE,
        ),
    ),
    (
        "_references",
        re.compile(r"^(?:[IVX\d]+(?:\.\d+)*\.?\s*)?(?:references|bibliography|acknowledg(?:e)?ments)\b[:\-]?\s*(.*)$", re.IGNORECASE),
    ),
]

TARGET_SECTION_KEYS = [
    "introduction",
    "methodology",
    "results",
    "limitations",
    "conclusion",
    "future_work",
]


def _match_heading(line: str) -> Optional[Tuple[str, str]]:
    stripped = line.strip()
    if not stripped or len(stripped) > 120:
        return None
    for key, pattern in SECTION_PATTERNS:
        match = pattern.match(stripped)
        if match:
            remainder = (match.group(1) or "").strip()
            return key, remainder
    return None


def parse_keywords(raw_keywords: str) -> List[str]:
    if not raw_keywords:
        return []
    parts = re.split(r"[,;•|]+", raw_keywords)
    cleaned = [p.strip(" .\t\n") for p in parts if p.strip(" .\t\n")]
    return cleaned[:15]


def parse_authors_from_header(page1_text: str, title: Optional[str], metadata_author: str) -> List[str]:
    """Extract author names from PDF metadata or the header block before Abstract."""
    if metadata_author and metadata_author.strip():
        candidates = re.split(r"[,;]+|\band\b", metadata_author)
        authors = [c.strip() for c in candidates if 2 <= len(c.strip()) <= 60]
        if authors:
            return authors[:12]

    lines = [ln.strip() for ln in page1_text.split("\n") if ln.strip()]
    header_lines: List[str] = []
    title_lower = (title or "").lower()

    for line in lines[:18]:
        lower = line.lower()
        if re.match(r"^(?:abstract|1\.?\s*introduction|keywords|index terms)\b", lower):
            break
        if title_lower and line.lower() in title_lower:
            continue
        if "@" in line or re.search(r"\b(university|institute|department|college|school|laboratory|email)\b", lower):
            continue
        if len(line) <= 100:
            header_lines.append(line)

    if not header_lines:
        return []

    joined = ", ".join(header_lines[:3])
    candidates = re.split(r"[,;]+|\band\b", joined)
    authors = []
    for cand in candidates:
        name = re.sub(r"[\d*†‡]+$", "", cand).strip(" .")
        words = name.split()
        if 1 <= len(words) <= 5 and 3 <= len(name) <= 50 and not any(ch.isdigit() for ch in name):
            authors.append(name)
    return authors[:12]


def extract_sections(pages: List[Dict[str, object]]) -> Dict[str, object]:
    """Parse abstract, keywords, and academic paper sections while tracking page numbers."""
    buffers: Dict[str, List[str]] = {
        "abstract": [],
        "keywords": [],
        **{k: [] for k in TARGET_SECTION_KEYS},
    }
    section_pages: Dict[str, List[int]] = {
        "abstract": [],
        **{k: [] for k in TARGET_SECTION_KEYS},
    }

    current_section: Optional[str] = None

    for page in pages:
        page_num = int(page["page_number"])
        text = str(page["text"] or "")
        for line in text.split("\n"):
            heading = _match_heading(line)
            if heading:
                key, remainder = heading
                if key == "_references":
                    current_section = None
                    continue
                current_section = key
                if current_section in section_pages and page_num not in section_pages[current_section]:
                    section_pages[current_section].append(page_num)
                if remainder and current_section in buffers:
                    buffers[current_section].append(remainder)
                continue

            if current_section and current_section in buffers:
                buffers[current_section].append(line)
                if current_section in section_pages and page_num not in section_pages[current_section]:
                    section_pages[current_section].append(page_num)

    abstract_text = "\n".join(buffers["abstract"]).strip()
    keywords_list = parse_keywords(" ".join(buffers["keywords"]))
    sections_dict = {key: "\n".join(buffers[key]).strip() for key in TARGET_SECTION_KEYS}

    # If future_work is empty but conclusion mentions future work/directions, extract relevant sentences
    if not sections_dict["future_work"] and sections_dict["conclusion"]:
        future_sentences = [
            sent.strip()
            for sent in re.split(r"(?<=[.!?])\s+", sections_dict["conclusion"])
            if re.search(r"\b(future\s+work|future\s+research|future\s+direction|extend|will\s+explore|plan\s+to)\b", sent, re.IGNORECASE)
        ]
        if future_sentences:
            sections_dict["future_work"] = " ".join(future_sentences)
            section_pages["future_work"] = list(section_pages["conclusion"])

    return {
        "abstract": abstract_text or None,
        "keywords": keywords_list,
        "sections": sections_dict,
        "section_pages": section_pages,
    }
