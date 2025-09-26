import os
import time
import requests
import streamlit as st

API = os.environ.get("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="Oriel", layout="wide")
st.title("🎓 Oriel — Learn Videos Faster with RAG")

tab1, tab2 = st.tabs(["➕ Ingest Video", "💬 Ask & Explore"])

with tab1:
    st.subheader("Ingest from URL")
    url = st.text_input("YouTube/Direct video URL")
    title = st.text_input("Title (optional)")

    url_btn_disabled = not bool(url)
    if st.button("Ingest URL", type="primary", disabled=url_btn_disabled):
        r = requests.post(f"{API}/api/ingest/url", json={"url": url, "title": title})
        if r.ok:
            data = r.json()
            st.success(f"Job started. Job ID: {data['job_id']} | Video ID: {data['video_id']}")
            st.session_state["last_job"] = data
        else:
            st.error(r.text)

    st.divider()
    st.subheader("Upload a video")
    up = st.file_uploader("Choose video file (mp4 preferred)", type=["mp4", "mov", "mkv", "webm"])
    if up is not None:
        if st.button("Upload & Ingest", type="primary"):
            files = {"file": (up.name, up.getvalue(), up.type or "application/octet-stream")}
            r = requests.post(f"{API}/api/ingest/upload", files=files)
            if r.ok:
                data = r.json()
                st.success(f"Job started. Job ID: {data['job_id']} | Video ID: {data['video_id']}")
                st.session_state["last_job"] = data
            else:
                st.error(r.text)

    st.divider()
    last = st.session_state.get("last_job")
    if last:
        st.subheader("Track Last Job")
        placeholder = st.empty()
        for _ in range(120):
            r = requests.get(f"{API}/api/jobs/{last['job_id']}")
            if r.ok:
                try:
                    j = r.json()
                except Exception:
                    placeholder.error(f"Job status parse error: {r.text[:200]}...")
                    break
                placeholder.info(f"Status: **{j['status']}** | Detail: {j.get('detail','')} | Video: {j.get('video_id','')}")
                if j["status"] in ("SUCCESS", "completed", "FAILURE", "error", "REVOKED"):
                    break
            else:
                placeholder.error(f"Job status HTTP {r.status_code}: {r.text[:200]}...")
                break
            time.sleep(2)

with tab2:
    st.subheader("Ask a question")
    query = st.text_input("Your question")
    video_id = st.text_input("Restrict to Video ID (optional)")
    top_k = st.slider("Top-k context chunks", 1, 10, 5)

    # NEW: knowledge policy + style
    col1, col2 = st.columns([1,1])
    with col1:
        allow_outside = st.checkbox("Allow outside knowledge", value=False,
                                    help="If checked, the AI can use general knowledge in addition to the video.")
    with col2:
        style = st.selectbox("Style", ["Default", "ELI5", "Concise", "Detailed"], index=0)

    if st.button("Ask", type="primary", disabled=not query):
        payload = {
            "query": query,
            "top_k": top_k,
            "video_id": video_id or None,
            "allow_outside_knowledge": allow_outside,
            "style": (style.lower() if style != "Default" else None),
        }
        r = requests.post(f"{API}/api/query", json=payload)
        if r.ok:
            res = r.json()
            st.markdown("### Answer")
            st.write(res["answer"])
            st.markdown("### References")
            for ref in res["references"]:
                with st.expander(f"{ref['source']} | {ref['chunk_id']} | {ref['start']:.0f}-{ref['end']:.0f}s"):
                    st.write(ref["text_snippet"])
        else:
            st.error(r.text)