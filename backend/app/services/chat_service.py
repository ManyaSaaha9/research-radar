from typing import List, Optional
from sqlalchemy.orm import Session

from app.database.models import ActivityLog, ChatConversation, ChatMessage
from app.rag.qa_service import answer_research_question, index_missing_papers
from app.rag.vector_store import ChromaVectorStore
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatConversationDetail,
    ChatConversationSummary,
    ChatMessageSchema,
    CitationItem,
    IndexPapersResponse,
)


def _to_message_schema(msg: ChatMessage) -> ChatMessageSchema:
    return ChatMessageSchema(
        id=msg.id,
        role=msg.role,
        content=msg.content,
        citations=[CitationItem(**c) for c in (msg.citations or [])],
        created_at=msg.created_at,
    )


def ask_question_in_chat(
    payload: ChatAskRequest,
    db: Session,
    vector_store: ChromaVectorStore,
) -> ChatAskResponse:
    """Persist user question, run RAG pipeline, and store assistant reply with citations."""
    conversation: Optional[ChatConversation] = None
    if payload.conversation_id is not None:
        conversation = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id)
            .first()
        )
        if conversation is None:
            raise ValueError(f"Conversation {payload.conversation_id} not found.")
    else:
        title_preview = payload.question.strip()[:70]
        if len(payload.question.strip()) > 70:
            title_preview += "..."
        conversation = ChatConversation(title=title_preview)
        db.add(conversation)
        db.flush()

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in history_rows]

    user_msg = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=payload.question.strip(),
        citations=[],
    )
    db.add(user_msg)
    db.flush()

    rag_result = answer_research_question(
        question=payload.question.strip(),
        db=db,
        vector_store=vector_store,
        paper_ids=payload.paper_ids,
        history_messages=history,
        top_k=payload.top_k,
    )

    citations_models: List[CitationItem] = rag_result["citations"]
    assistant_msg = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=rag_result["answer"],
        citations=[c.model_dump() for c in citations_models],
    )
    db.add(assistant_msg)
    db.add(
        ActivityLog(
            event_type="research_chat",
            title=f"RAG Query: {conversation.title[:50]}",
            description=f"{len(citations_models)} citation(s) retrieved via {rag_result['provider'].upper()}",
        )
    )
    db.commit()
    db.refresh(assistant_msg)

    return ChatAskResponse(
        conversation_id=conversation.id,
        conversation_title=conversation.title,
        answer=rag_result["answer"],
        citations=citations_models,
        has_sufficient_evidence=rag_result["has_sufficient_evidence"],
        is_demo_mode=rag_result["is_demo_mode"],
        provider=rag_result["provider"],
        assistant_message=_to_message_schema(assistant_msg),
    )


def list_conversations(db: Session) -> List[ChatConversationSummary]:
    rows = db.query(ChatConversation).order_by(ChatConversation.created_at.desc(), ChatConversation.id.desc()).all()
    return [
        ChatConversationSummary(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            message_count=len(conv.messages),
        )
        for conv in rows
    ]


def get_conversation_detail(conversation_id: int, db: Session) -> Optional[ChatConversationDetail]:
    conv = db.query(ChatConversation).filter(ChatConversation.id == conversation_id).first()
    if not conv:
        return None
    messages = sorted(conv.messages, key=lambda m: m.id)
    return ChatConversationDetail(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        messages=[_to_message_schema(m) for m in messages],
    )


def delete_conversation(conversation_id: int, db: Session) -> bool:
    conv = db.query(ChatConversation).filter(ChatConversation.id == conversation_id).first()
    if not conv:
        return False
    db.delete(conv)
    db.commit()
    return True


def trigger_reindex(db: Session, vector_store: ChromaVectorStore) -> IndexPapersResponse:
    indexed_papers, total_chunks = index_missing_papers(db, vector_store)
    return IndexPapersResponse(indexed_papers=indexed_papers, total_chunks=total_chunks)
