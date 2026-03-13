"""Multi-Agent Research & Synthesis System — Streamlit entry point."""
import streamlit as st

st.set_page_config(
    page_title="Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Multi-Agent Research & Synthesis System")
st.markdown(
    """
Welcome to the **Multi-Agent Research Assistant**. This system uses specialized
AI agents to research your question, retrieve evidence, synthesize findings,
and produce cited reports.

Use the sidebar to navigate between pages:
- **Research** — Submit a research query and watch agents work
- **Documents** — Upload and manage your document corpus
- **Reports** — Browse and export generated reports
- **Evaluation** — View RAGAS quality metrics
"""
)
