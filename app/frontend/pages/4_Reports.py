"""Report browser: view, format-switch, export."""
import os

import httpx
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Reports", layout="wide")
st.title("Research Reports")

try:
    reports = httpx.get(f"{API_URL}/reports", timeout=10).json()
except Exception:
    reports = []

if not reports:
    st.info("No reports yet. Run a research task first.")
else:
    titles = [r["title"] for r in reports]
    selected_title = st.selectbox("Select report", titles)
    selected_report = reports[titles.index(selected_title)]

    format_choice = st.radio("Format", ["Markdown", "HTML", "JSON"], horizontal=True)
    format_map = {"Markdown": "markdown", "HTML": "html", "JSON": "json"}

    try:
        report = httpx.get(
            f"{API_URL}/reports/{selected_report['id']}?format={format_map[format_choice]}",
            timeout=30,
        ).json()

        st.caption(
            f"Words: {report.get('word_count', 0)} | "
            f"Citations: {len(report.get('citations', []))} | "
            f"Created: {report.get('created_at', '')[:10]}"
        )

        if format_choice == "HTML":
            st.components.v1.html(report["body"], height=800, scrolling=True)
        elif format_choice == "JSON":
            st.json(report["body"])
        else:
            st.markdown(report["body"])

        with st.expander("Citations"):
            for i, cite in enumerate(report.get("citations", []), 1):
                st.text(
                    f"[{i}] {cite.get('source_file', 'Unknown')} "
                    f"— p.{cite.get('page_number', '?')} {cite.get('section', '')}"
                )

        # Download button
        st.download_button(
            "Download Report (Markdown)",
            data=report.get("body", ""),
            file_name=f"{selected_report['title'][:50]}.md",
            mime="text/markdown",
        )

    except Exception as e:
        st.error(f"Failed to load report: {e}")
