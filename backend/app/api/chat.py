from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.rag.dependencies import get_vector_store
from app.rag.vector_store import ChromaVectorStore
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatConversationDetail,
    ChatConversationSummary,
    IndexPapersResponse,
)
from app.services.chat_service import (
    ask_question_in_chat,
    delete_conversation,
    get_conversation_detail,
    list_conversations,
    trigger_reindex,
)

router = APIRouter(prefix="/chat", tags=["Research Chat & RAG"])


@router.post("/ask", response_model=ChatAskResponse, summary="Ask a citation-grounded question across uploaded papers")
def ask_research_chat(
    payload: ChatAskRequest,
    db: Session = Depends(get_db),
    vector_store: ChromaVectorStore = Depends(get_vector_store),
) -> ChatAskResponse:
    try:
        return ask_question_in_chat(payload, db, vector_store)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/conversations", response_model=List[ChatConversationSummary], summary="List research chat conversations")
def get_conversations(db: Session = Depends(get_db)) -> List[ChatConversationSummary]:
    return list_conversations(db)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ChatConversationDetail,
    summary="Get full message history and citations for a conversation",
)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)) -> ChatConversationDetail:
    detail = get_conversation_detail(conversation_id, db)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Conversation {conversation_id} not found.")
    return detail


@router.delete("/conversations/{conversation_id}", summary="Delete a research chat conversation")
def remove_conversation(conversation_id: int, db: Session = Depends(get_db)) -> dict:
    deleted = delete_conversation(conversation_id, db)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Conversation {conversation_id} not found.")
    return {"deleted_id": conversation_id, "message": "Conversation deleted."}


@router.post("/index", response_model=IndexPapersResponse, summary="Index any unindexed extracted papers into ChromaDB")
def reindex_papers(
    db: Session = Depends(get_db),
    vector_store: ChromaVectorStore = Depends(get_vector_store),
) -> IndexPapersResponse:
    return trigger_reindex(db, vector_store)
