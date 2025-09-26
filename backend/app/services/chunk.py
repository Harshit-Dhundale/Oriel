from typing import Iterable, List, Dict
import re
import hashlib

def clean_text(s: str) -> str:
    s = s.replace("\u200b", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def hash_text(s: str) -> str:
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:16]

def chunk_text(text: str, max_tokens: int = 500) -> List[str]:
    # naive char-based approx; good enough w/ OpenAI short context
    # ~4 chars ~ 1 token, so 500 tokens ≈ 2000 chars
    window = 2000
    overlap = 250
    chunks = []
    i = 0
    while i < len(text):
        chunk = text[i:i+window]
        if not chunk:
            break
        chunks.append(chunk)
        i += (window - overlap)
    return chunks

def build_chunks(video_id: str, transcript: dict | None, slide_texts: Dict[str, str] | None) -> List[dict]:
    out = []
    # transcript chunks
    if transcript and transcript.get("segments"):
        # stitch into ~500-token blocks using running concat until threshold
        buf = []
        start = None
        cur_len = 0
        target_chars = 2000
        t_counter = 0
        for seg in transcript["segments"]:
            t = clean_text(seg["text"])
            if not t:
                continue
            if start is None:
                start = float(seg["start"])
            buf.append(t)
            cur_len += len(t) + 1
            end = float(seg["end"])
            if cur_len >= target_chars:
                text = clean_text(" ".join(buf))
                t_counter += 1
                h8 = hash_text(text)[:8]
                out.append({
                    "source": "transcript",
                    "start": start,
                    "end": end,
                    "text": text,
                    "chunk_id": f"{video_id}:t:{t_counter:04d}:{h8}"
                })
                buf, start, cur_len = [], None, 0
        if buf:
            text = clean_text(" ".join(buf))
            end = transcript["segments"][-1]["end"]
            t_counter += 1
            h8 = hash_text(text)[:8]
            out.append({
                "source": "transcript",
                "start": start or 0.0,
                "end": float(end),
                "text": text,
                "chunk_id": f"{video_id}:t:{t_counter:04d}:{h8}"
            })
    # slides chunks
    if slide_texts:
        merged = []
        for path, txt in slide_texts.items():
            merged.append(clean_text(txt))
        merged_text = clean_text("\n\n".join(merged))
        s_counter = 0
        for ch in chunk_text(merged_text):
            s_counter += 1
            h8 = hash_text(ch)[:8]
            out.append({
                "source": "slide",
                "start": 0.0,
                "end": 0.0,
                "text": ch,
                "chunk_id": f"{video_id}:s:{s_counter:04d}:{h8}"
            })
    # Deduplicate by chunk_id just in case
    seen = set()
    unique_out = []
    for c in out:
        if c["chunk_id"] in seen:
            continue
        seen.add(c["chunk_id"])
        unique_out.append(c)
    return unique_out
