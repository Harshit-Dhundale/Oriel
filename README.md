
# Oriel — Video → Knowledge RAG

Convert long educational videos into a structured, searchable knowledge base with transcripts, slide OCR, embeddings, and a RAG chat UI.

## Quickstart
bash cp .env.example .env # Fill OPENAI_API_KEY (and GEMINI_API_KEY if using Gemini) make up
`

* Streamlit UI: [http://localhost:8501](http://localhost:8501)
* FastAPI docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Workflow

1. Ingest video (URL or upload)
2. Extract audio, transcribe (faster-whisper)
3. Detect slides (OpenCV + SSIM), OCR (Tesseract)
4. Clean & chunk text
5. Embed chunks (OpenAI), upsert to Qdrant
6. Ask questions — RAG uses top-k chunks for grounded answers

## Data Layout

* `/data/{video_id}/video.mp4`
* `/data/{video_id}/audio.wav`
* `/data/{video_id}/slides/slide_0001.png` ...
* `/data/{video_id}/slides.pdf`
* `/data/{video_id}/transcript.json` + `transcript.txt`
* `/data/{video_id}/ocr/slide_0001.txt` ...
* `/data/{video_id}/kb.jsonl` (merged, cleaned)