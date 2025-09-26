from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from ..deps import get_db
from ..schemas import IngestURLRequest, IngestUploadResponse, JobStatus
from ..tasks import ingest_url_task, ingest_upload_task, get_task_state
from ..services.video import new_video_id
from ..utils.logging import logger

router = APIRouter()

@router.post("/ingest/url", response_model=IngestUploadResponse)
def ingest_url(req: IngestURLRequest, db: Session = Depends(get_db)):
    vid = new_video_id()
    job = ingest_url_task.delay(req.url, vid, req.title or "")
    return IngestUploadResponse(job_id=job.id, video_id=vid)

@router.post("/ingest/upload", response_model=IngestUploadResponse)
async def ingest_upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    vid = new_video_id()
    job = ingest_upload_task.delay(file.filename, await file.read(), vid)
    return IngestUploadResponse(job_id=job.id, video_id=vid)

@router.get("/jobs/{job_id}", response_model=JobStatus)
def job_status(job_id: str):
    state = get_task_state(job_id)
    return JobStatus(job_id=job_id, status=state.get("status","unknown"), detail=state.get("detail"), video_id=state.get("video_id"))
