from pydantic import BaseModel
from typing import List, Optional

class IngestURLRequest(BaseModel):
    url: str
    title: Optional[str] = None

class IngestUploadResponse(BaseModel):
    job_id: str
    video_id: str

class JobStatus(BaseModel):
    job_id: str
    status: str
    detail: Optional[str] = None
    video_id: Optional[str] = None

class QueryRequest(BaseModel):
    query: str
    top_k: int = 5
    video_id: Optional[str] = None
    # NEW:
    allow_outside_knowledge: bool = False
    style: Optional[str] = None  # "eli5" | "concise" | "detailed"

class Reference(BaseModel):
    chunk_id: str
    source: str
    start: float
    end: float
    text_snippet: str

class QueryResponse(BaseModel):
    answer: str
    references: List[Reference]
