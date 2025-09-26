import io
from celery import Celery, states
from celery.result import AsyncResult
from sqlalchemy.orm import Session
from .config import settings
from .database import SessionLocal, init_db
from .utils.logging import logger
from .services.video import download_video, video_dir
from .services.audio import extract_audio
from .services.transcript import transcribe
from .services.slides import detect_slides
from .services.ocr import ocr_slides
from .services.chunk import build_chunks
from .services.vectorstore import upsert_chunks
from .models import Video, TranscriptSegment, Slide, Chunk
from sqlalchemy.exc import IntegrityError

celery_app = Celery("oriel",
                    broker=settings.REDIS_URL,
                    backend=settings.REDIS_URL)

def _db() -> Session:
    return SessionLocal()

def _save_transcript(db: Session, vrow: Video, tdict: dict):
    for s in tdict.get("segments", []):
        db.add(TranscriptSegment(video=vrow, start=float(s["start"]), end=float(s["end"]), text=s["text"]))
    db.commit()

def _save_slides(db: Session, vrow: Video, slides: list[str], ocr_map: dict):
    for i, p in enumerate(slides, 1):
        db.add(Slide(video=vrow, slide_number=i, image_path=p, ocr_text=ocr_map.get(p,"")))
    db.commit()

def _save_chunks(db: Session, vrow: Video, chunks: list[dict]):
    for c in chunks:
        db.add(Chunk(
            video=vrow,
            chunk_id=c["chunk_id"],
            source=c["source"],
            start=c["start"],
            end=c["end"],
            text=c["text"]
        ))
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        # Filter out any duplicates and retry once
        existing_ids = {
            row[0] for row in db.query(Chunk.chunk_id)
            .filter(Chunk.chunk_id.in_([c["chunk_id"] for c in chunks]))
            .all()
        }
        to_add = [c for c in chunks if c["chunk_id"] not in existing_ids]
        for c in to_add:
            db.add(Chunk(
                video=vrow,
                chunk_id=c["chunk_id"],
                source=c["source"],
                start=c["start"],
                end=c["end"],
                text=c["text"]
            ))
        db.commit()

@celery_app.task(bind=True)
def ingest_url_task(self, url: str, video_id: str, title_hint: str):
    init_db()
    self.update_state(state="STARTED", meta={"status":"downloading", "video_id": video_id})
    db = _db()
    try:
        vpath, title, duration = download_video(url, video_id, title_hint)
        vrow = Video(video_id=video_id, title=title, duration=duration, source_url=url)
        db.add(vrow); db.commit(); db.refresh(vrow)

        self.update_state(state="PROGRESS", meta={"status":"audio_extract", "video_id": video_id})
        apath = extract_audio(vpath)

        self.update_state(state="PROGRESS", meta={"status":"transcribing", "video_id": video_id})
        tdict = transcribe(apath)
        _save_transcript(db, vrow, tdict)

        self.update_state(state="PROGRESS", meta={"status":"slide_detect", "video_id": video_id})
        slides = detect_slides(vpath)

        self.update_state(state="PROGRESS", meta={"status":"ocr_slides", "video_id": video_id})
        ocr_map = ocr_slides(slides)
        _save_slides(db, vrow, slides, ocr_map)

        self.update_state(state="PROGRESS", meta={"status":"chunk_embed", "video_id": video_id})
        chunks = build_chunks(video_id, tdict, ocr_map)
        _save_chunks(db, vrow, chunks)
        upsert_chunks(video_id, chunks)

        return {"status":"completed", "video_id": video_id}
    except Exception as e:
        logger.exception("ingest failed", error=str(e))
        # Do NOT set FAILURE here; Celery will do it and encode the exception properly.
        # If you want the UI to see video_id while failing, stash it in PROGRESS just before raising.
        try:
            self.update_state(state="PROGRESS", meta={"status": "error", "detail": str(e), "video_id": video_id})
        except Exception:
            pass
        raise

    finally:
        db.close()

@celery_app.task(bind=True)
def ingest_upload_task(self, filename: str, blob: bytes, video_id: str):
    init_db()
    self.update_state(state="STARTED", meta={"status":"saving_upload", "video_id": video_id})
    db = _db()
    try:
        vdir = video_dir(video_id)
        vdir.mkdir(parents=True, exist_ok=True)
        vpath = vdir / "video.mp4"
        with open(vpath, "wb") as f:
            f.write(blob)
        vrow = Video(video_id=video_id, title=filename, duration=0.0, source_url="upload")
        db.add(vrow); db.commit(); db.refresh(vrow)

        self.update_state(state="PROGRESS", meta={"status":"audio_extract", "video_id": video_id})
        apath = extract_audio(str(vpath))

        self.update_state(state="PROGRESS", meta={"status":"transcribing", "video_id": video_id})
        tdict = transcribe(apath)
        _save_transcript(db, vrow, tdict)

        self.update_state(state="PROGRESS", meta={"status":"slide_detect", "video_id": video_id})
        slides = detect_slides(str(vpath))

        self.update_state(state="PROGRESS", meta={"status":"ocr_slides", "video_id": video_id})
        ocr_map = ocr_slides(slides)
        _save_slides(db, vrow, slides, ocr_map)

        self.update_state(state="PROGRESS", meta={"status":"chunk_embed", "video_id": video_id})
        chunks = build_chunks(video_id, tdict, ocr_map)
        _save_chunks(db, vrow, chunks)
        upsert_chunks(video_id, chunks)

        return {"status":"completed", "video_id": video_id}
    except Exception as e:
        self.update_state(state=states.FAILURE, meta={"status":"error", "detail": str(e), "video_id": video_id})
        raise
    finally:
        db.close()

def get_task_state(job_id: str) -> dict:
    res = AsyncResult(job_id, app=celery_app)
    # Safely read state; Celery may raise if previous meta was malformed
    try:
        state = res.state
    except Exception as e:
        return {"status": "UNKNOWN", "detail": f"could not read task state: {e}"}

    info = {}
    try:
        raw_info = res.info  # may be exception, string, or dict
        if isinstance(raw_info, dict):
            info = raw_info
        else:
            info = {"detail": str(raw_info)}
    except Exception as e:
        info = {"detail": f"could not decode task info: {e}"}

    # If failed, try to add human-readable detail
    if state == "FAILURE":
        try:
            detail = str(res.result)  # underlying exception
            if detail and "detail" not in info:
                info["detail"] = detail
        except Exception:
            pass

    return {"status": state, "video_id": info.get("video_id"), **info}
