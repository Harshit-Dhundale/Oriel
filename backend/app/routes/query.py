from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..deps import get_db
from ..schemas import QueryRequest, QueryResponse, Reference
from ..services.vectorstore import search
from ..services.rag import generate_answer

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
def query(req: QueryRequest, db: Session = Depends(get_db)):
    hits = search(req.query, top_k=req.top_k, video_id=req.video_id)
    answer = generate_answer(
        req.query,
        hits,
        allow_outside_knowledge=req.allow_outside_knowledge,
        style=(req.style or "").lower().strip() or None,
    )
    refs = [
        Reference(
            chunk_id=h["chunk_id"],
            source=h["source"],
            start=h["start"],
            end=h["end"],
            text_snippet=h["text"][:240] + ("..." if len(h["text"]) > 240 else "")
        )
        for h in hits
    ]
    return QueryResponse(answer=answer, references=refs)
