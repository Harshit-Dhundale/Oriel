import subprocess
from pathlib import Path

def extract_audio(video_path: str) -> str:
    vp = Path(video_path)
    ap = vp.parent / "audio.wav"
    cmd = ["ffmpeg", "-y", "-i", str(vp), "-ac", "1", "-ar", "16000", str(ap)]
    subprocess.run(cmd, check=True)
    return str(ap)
