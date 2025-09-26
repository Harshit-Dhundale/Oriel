from pathlib import Path
from typing import Optional
from faster_whisper import WhisperModel

from ..config import settings
from ..utils.fileio import save_json


def _collect_segments(segments_iter):
    segs = []
    for s in segments_iter:
        segs.append({
            "start": float(s.start),
            "end": float(s.end),
            "text": s.text.strip()
        })
    return segs


def _transcribe_once(
    model: WhisperModel,
    audio_path: str,
    use_vad: bool,
    language: Optional[str] = None,
):
    kwargs = {}
    if use_vad:
        kwargs["vad_filter"] = True
        kwargs["vad_parameters"] = {
            "threshold": float(settings.WHISPER_VAD_THRESHOLD),
            "min_silence_duration_ms": int(settings.WHISPER_VAD_MIN_SIL_MS),
        }
    else:
        kwargs["vad_filter"] = False

    if language:
        kwargs["language"] = language

    segments_iter, info = model.transcribe(audio_path, **kwargs)
    segs = _collect_segments(segments_iter)
    return segs, info


def transcribe(audio_path: str) -> dict:
    # NOTE: compute_type="int8" keeps CPU path fast; change if you have GPU
    model = WhisperModel(settings.WHISPER_MODEL, compute_type="int8")

    # Attempt 1 — tuned VAD (less aggressive, but still filters background)
    try:
        segs, info = _transcribe_once(model, audio_path, use_vad=True)
        if not segs:
            raise RuntimeError("no_segments_after_vad")
    except Exception:
        # Attempt 2 — turn VAD off
        segs, info = _transcribe_once(model, audio_path, use_vad=False)
        if not segs:
            # Attempt 3 — optional language hint (still no VAD)
            hint = settings.WHISPER_LANGUAGE_HINT.strip() or None
            if hint:
                segs, info = _transcribe_once(model, audio_path, use_vad=False, language=hint)
            if not segs:
                # Clear, actionable error for callers (Celery will record it)
                raise RuntimeError("transcription_failed_no_speech_or_all_vad")

    out = {
        "language": getattr(info, "language", None),
        "duration": float(getattr(info, "duration", 0.0)),
        "segments": segs,
        "text": " ".join(s["text"] for s in segs).strip(),
    }

    # Persist artifacts for debugging & downstream steps
    p = Path(audio_path).parent / "transcript.json"
    save_json(p, out)
    with open(Path(audio_path).parent / "transcript.txt", "w", encoding="utf-8") as f:
        f.write(out["text"])

    return out
