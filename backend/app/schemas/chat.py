from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CitationItem(BaseModel):
    paper_id: int
    paper_title: str
    filename: str
    page_number: int
    snippet: str
    score: float


class ChatAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    conversation_id: Optional[int] = None
    paper_ids: Optional[List[int]] = None
    top_k: int = Field(default=5, ge=1, le=12)


class ChatMessageSchema(BaseModel):
    id: int
    role: str
    content: str
    citations: List[CitationItem] = []
    created_at: datetime


class ChatAskResponse(BaseModel):
    conversation_id: int
    conversation_title: str
    answer: str
    citations: List[CitationItem]
    has_sufficient_evidence: bool
    is_demo_mode: bool
    provider: str
    assistant_message: ChatMessageSchema


class ChatConversationSummary(BaseModel):
    id: int
    title: str
    created_at: datetime
    message_count: int


class ChatConversationDetail(BaseModel):
    id: int
    title: str
    created_at: datetime
    messages: List[ChatMessageSchema]


class IndexPapersResponse(BaseModel):
    indexed_papers: int
    total_chunks: int
