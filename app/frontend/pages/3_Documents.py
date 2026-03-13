"""Document management: upload, list, delete."""
import os

import httpx
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Documents", layout="wide")
st.title("Document Management")

# ── Upload ───────────────────────────────────────────────────────

st.subheader("Upload Document")
uploaded_file = st.file_uploader(
    "Choose a file",
    type=["pdf", "docx", "txt", "md", "html"],
    help="Supported formats: PDF, DOCX, TXT, Markdown, HTML",
)
tags = st.text_input("Tags (comma-separated)", placeholder="e.g., policy, compliance")

if st.button("Upload") and uploaded_file:
    with st.spinner("Ingesting document..."):
        try:
            files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
            data = {"tags": tags}
            resp = httpx.post(
                f"{API_URL}/documents/upload",
                files=files,
                data=data,
                timeout=120,
            )
            resp.raise_for_status()
            result = resp.json()
            st.success(
                f"Uploaded **{result['filename']}**: "
                f"{result['chunk_count']} chunks indexed"
            )
        except Exception as e:
            st.error(f"Upload failed: {e}")

# ── Document list ────────────────────────────────────────────────

st.subheader("Indexed Documents")
try:
    docs = httpx.get(f"{API_URL}/documents", timeout=10).json()
    if not docs:
        st.info("No documents indexed yet. Upload one above.")
    else:
        for doc in docs:
            col1, col2, col3 = st.columns([4, 1, 1])
            with col1:
                st.text(
                    f"{doc['filename']} ({doc['file_type']}) — "
                    f"{doc['chunk_count']} chunks"
                )
            with col2:
                st.caption(", ".join(doc.get("tags", [])) or "no tags")
            with col3:
                if st.button("Delete", key=f"del_{doc['id']}"):
                    httpx.delete(f"{API_URL}/documents/{doc['id']}", timeout=10)
                    st.rerun()
except Exception as e:
    st.error(f"Failed to load documents: {e}")
