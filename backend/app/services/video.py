import subprocess
import re
import uuid
from pathlib import Path
from typing import Any, Optional, Tuple, cast

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

from ..config import settings
from ..utils.logging import logger


def _sanitize_filename(s: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_\-\.]', '_', s)[:64]


def new_video_id() -> str:
    return uuid.uuid4().hex[:12]


def video_dir(video_id: str) -> Path:
    return Path(settings.STORAGE_DIR) / video_id


def download_video(url: str, video_id: str, title_hint: Optional[str] = None) -> Tuple[str, str, float]:
    """
    Download a video from URL to /data/{video_id}/video.mp4 (converting if needed).
    Hardened for YouTube bot checks via optional cookies, UA, and player client.
    """
    out_dir = video_dir(video_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_tmpl = str(out_dir / "video.%(ext)s")

    # Build options (typed as dict[str, Any] to keep Pylance happy)
    ydl_opts: dict[str, Any] = {
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "retries": 3,
        "nocheckcertificate": True,
        "format": "mp4/best",
        "extractor_args": {
            "youtube": {
                # Using a more "human" player client helps bypass anti-bot interstitials
                "player_client": [settings.YTDLP_PLAYER_CLIENT or "android"]
            }
        },
    }

    if settings.YTDLP_UA:
        ydl_opts["http_headers"] = {"User-Agent": settings.YTDLP_UA}

    if settings.YTDLP_COOKIEFILE:
        ydl_opts["cookiefile"] = settings.YTDLP_COOKIEFILE

    logger.info("yt-dlp starting", url=url, video_id=video_id)

    try:
        # Pylance stub for YoutubeDL.__init__ is very strict; cast silences the false-positive
        ydl_params = cast(Any, ydl_opts)
        with YoutubeDL(ydl_params) as ydl:
            info = ydl.extract_info(url, download=True)
    except DownloadError as e:
        msg = str(e)
        hint = ""
        if "not a bot" in msg:
            hint = " (YouTube bot-check blocked download; provide cookies.txt or upload the file manually.)"
        logger.error("yt-dlp failed", url=url, video_id=video_id, error=msg)
        raise RuntimeError(f"yt-dlp download failed: {msg}{hint}")

    title = title_hint or info.get("title") or video_id
    duration = float(info.get("duration") or 0.0)

    # Normalize: convert mkv/webm/mov → mp4 if needed
    for ext in ("mp4", "mkv", "webm", "mov"):
        p = out_dir / f"video.{ext}"
        if p.exists():
            if ext != "mp4":
                mp4 = out_dir / "video.mp4"
                subprocess.run(
                    ["ffmpeg", "-y", "-i", str(p), "-c:v", "libx264", "-c:a", "aac", str(mp4)],
                    check=True
                )
                p.unlink(missing_ok=True)
                return str(mp4), title, duration
            return str(p), title, duration

    raise RuntimeError("Video file not found after download")
