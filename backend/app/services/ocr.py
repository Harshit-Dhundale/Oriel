from pathlib import Path
import pytesseract
from PIL import Image, ImageFilter
from ..config import settings

def ocr_slides(slide_paths: list[str]) -> dict:
    out_dir = Path(slide_paths[0]).parent.parent / "ocr"
    out_dir.mkdir(parents=True, exist_ok=True)
    texts = {}
    for p in slide_paths:
        img = Image.open(p).convert("L")
        img = img.filter(ImageFilter.MedianFilter(size=3))
        txt = pytesseract.image_to_string(img, lang=settings.TESSERACT_LANG)
        texts[p] = txt.strip()
        with open(out_dir / (Path(p).stem + ".txt"), "w", encoding="utf-8") as f:
            f.write(texts[p])
    # merged file
    merged = "\n\n".join(texts[p] for p in slide_paths)
    with open(out_dir / "slides_ocr.txt", "w", encoding="utf-8") as f:
        f.write(merged)
    return texts
