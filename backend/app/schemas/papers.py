from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel


class PaperPageText(BaseModel):
    page_number: int
    text: str


class PaperSummaryItem(BaseModel):
    id: int
    filename: str
    file_size_bytes: int
    page_count: int
    upload_status: str
    processing_status: str
    status_message: Optional[str] = None
    is_scanned: bool
    title: Optional[str] = None
    authors: List[str] = []
    abstract: Optional[str] = None
    keywords: List[str] = []
    created_at: datetime


class PaperDetailResponse(PaperSummaryItem):
    sections: Dict[str, str] = {}
    section_pages: Dict[str, List[int]] = {}
    raw_page_texts: List[PaperPageText] = []


class PaperUploadItemResult(BaseModel):
    filename: str
    success: bool
    error: Optional[str] = None
    paper: Optional[PaperSummaryItem] = None


class MultiPaperUploadResponse(BaseModel):
    uploaded_count: int
    failed_count: int
    results: List[PaperUploadItemResult]


class PaperDeleteResponse(BaseModel):
    deleted_id: int
    filename: str
    message: str
