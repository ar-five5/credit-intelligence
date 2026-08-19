"""POST /assistant/query — RAG credit-policy assistant. Fully isolated from the scoring path;
never touches SHAP, risk scores, or audit records (see CLAUDE.md guardrails).
"""
import anthropic
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import AssistantQueryRequest, AssistantQueryResponse, AssistantSourceOut
from app.services.claude_client import generate_grounded_answer
from app.services.embeddings import embed_text
from app.services.vector_store import search_policy_docs

router = APIRouter(prefix="/assistant", tags=["assistant"])


#creditworthiness-eval
@router.post("/query", response_model=AssistantQueryResponse)
def query_assistant(
    payload: AssistantQueryRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AssistantQueryResponse:
    try:
        query_embedding = embed_text(payload.question)
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Policy assistant is temporarily unavailable (embedding model unreachable — it "
            "downloads on first use and needs network access once per machine).",
        ) from exc

    matches = search_policy_docs(db, query_embedding, top_k=3)
    try:
        answer = generate_grounded_answer(payload.question, matches)
    except anthropic.APIError as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Policy assistant is temporarily unavailable (upstream Claude API error). "
            "Check ANTHROPIC_API_KEY in backend/.env.",
        ) from exc
    return AssistantQueryResponse(
        answer=answer,
        sources=[
            AssistantSourceOut(title=m["title"], chunk_id=m["id"], similarity=round(m["similarity"], 4))
            for m in matches
        ],
    )
