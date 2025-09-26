import cv2
import os
from pathlib import Path
from typing import List
from skimage.metrics import structural_similarity as ssim
from PIL import Image

def detect_slides(video_path: str, min_interval_sec: float = 1.0, ssim_drop: float = 0.25) -> List[str]:
    """Sample frames each second, create a slide image when SSIM drops sufficiently."""
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(int(fps * min_interval_sec), 1)

    slides_dir = Path(video_path).parent / "slides"
    slides_dir.mkdir(exist_ok=True, parents=True)

    prev_gray = None
    saved = []
    idx = 0
    slide_no = 1

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if prev_gray is None:
            # first frame
            out = slides_dir / f"slide_{slide_no:04d}.png"
            cv2.imwrite(str(out), frame)
            saved.append(str(out))
            prev_gray = gray
            slide_no += 1
        else:
            score = ssim(prev_gray, gray)
            if score < (1.0 - ssim_drop):
                out = slides_dir / f"slide_{slide_no:04d}.png"
                cv2.imwrite(str(out), frame)
                saved.append(str(out))
                prev_gray = gray
                slide_no += 1
        idx += step
    cap.release()

    # Export a single PDF too
    if saved:
        imgs = [Image.open(p).convert("RGB") for p in saved]
        pdf_path = slides_dir.parent / "slides.pdf"
        imgs[0].save(pdf_path, save_all=True, append_images=imgs[1:])
    return saved
