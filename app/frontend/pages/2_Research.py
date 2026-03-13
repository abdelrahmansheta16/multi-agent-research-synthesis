"""Research workspace: submit queries, track agent progress, view results."""
import os
import time

import httpx
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Research", layout="wide")
st.title("Research Workspace")

# ── Input form ───────────────────────────────────────────────────

with st.form("research_form"):
    query = st.text_area(
        "Research query",
        height=100,
        placeholder="e.g., What are the key risks in deploying LLMs in healthcare?",
    )
    col1, col2 = st.columns(2)
    with col1:
        max_subquestions = st.slider("Max subquestions", 2, 8, 5)
    with col2:
        output_format = st.selectbox("Output format", ["markdown", "html", "json"])
    submitted = st.form_submit_button("Start Research")

if submitted and query:
    try:
        resp = httpx.post(
            f"{API_URL}/research/run",
            json={
                "query": query,
                "max_subquestions": max_subquestions,
                "format": output_format,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        st.session_state["current_run_id"] = data["run_id"]
        st.session_state["current_session_id"] = data["session_id"]
    except Exception as e:
        st.error(f"Failed to start research: {e}")

# ── Progress tracking ────────────────────────────────────────────

if "current_run_id" in st.session_state:
    run_id = st.session_state["current_run_id"]

    node_labels = {
        "task_intake": "Validating query",
        "planning": "Planning research structure",
        "search_query_generation": "Generating search queries",
        "retrieval": "Retrieving evidence",
        "evidence_scoring": "Scoring evidence quality",
        "synthesis": "Synthesizing draft report",
        "review": "Reviewing draft",
        "finalize_output": "Formatting final report",
    }

    with st.status("Research in progress...", expanded=True) as status_box:
        completed_nodes = set()
        run_status = "pending"
        while True:
            try:
                status_resp = httpx.get(f"{API_URL}/research/{run_id}", timeout=10).json()
            except Exception:
                time.sleep(2)
                continue

            current_node = status_resp.get("current_node")
            run_status = status_resp.get("status")

            if current_node and current_node not in completed_nodes:
                st.write(f"- {node_labels.get(current_node, current_node)}")
                completed_nodes.add(current_node)

            if run_status in ("completed", "failed"):
                if run_status == "completed":
                    status_box.update(label="Research complete!", state="complete")
                else:
                    status_box.update(label="Research failed", state="error")
                break
            time.sleep(2)

    # ── Display results ──────────────────────────────────────────

    if run_status == "completed":
        try:
            report_resp = httpx.get(
                f"{API_URL}/reports/by-run/{run_id}?format=markdown", timeout=30
            ).json()

            st.subheader(report_resp.get("title", "Research Report"))
            st.caption(
                f"Word count: {report_resp.get('word_count', 0)} | "
                f"Citations: {len(report_resp.get('citations', []))}"
            )

            with st.expander("Executive Summary", expanded=True):
                st.markdown(report_resp.get("executive_summary", ""))

            st.markdown("---")
            st.markdown(report_resp.get("body", ""))

            retry_count = status_resp.get("retry_count", 0)
            if retry_count > 0:
                st.info(f"Report quality improved through {retry_count} review iteration(s)")

            with st.expander("Citations"):
                for i, cite in enumerate(report_resp.get("citations", []), 1):
                    st.text(
                        f"[{i}] {cite.get('source_file', 'Unknown')} "
                        f"— {cite.get('section', '')}"
                    )
        except Exception as e:
            st.error(f"Failed to fetch report: {e}")
    elif run_status == "failed":
        st.error("Research run failed. Check API logs for details.")

# ── Recent runs ──────────────────────────────────────────────────

with st.expander("Recent Research Runs"):
    try:
        runs = httpx.get(f"{API_URL}/research", timeout=10).json()
        for run in runs[:10]:
            st.text(
                f"[{run['status']}] {run['query'][:60]}... "
                f"(retries: {run.get('retry_count', 0)})"
            )
    except Exception:
        st.info("No runs available yet.")
