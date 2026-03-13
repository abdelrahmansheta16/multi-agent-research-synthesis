"""RAGAS Evaluation dashboard."""
import os

import httpx
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Evaluation", layout="wide")
st.title("RAGAS Evaluation")

st.markdown("""
Evaluate completed research runs using [RAGAS](https://docs.ragas.io) metrics:
- **Faithfulness** — Does the answer stick to the retrieved context?
- **Answer Relevancy** — Is the answer relevant to the question?
- **Factual Correctness** — Are the facts in the answer correct?
- **Evidence Grounding** — Are claims supported by retrieved contexts?
""")

# ── Trigger evaluation ───────────────────────────────────────────

st.subheader("Run Evaluation")

# Try to list recent runs for selection
try:
    runs = httpx.get(f"{API_URL}/research", timeout=10).json()
    completed_runs = [r for r in runs if r["status"] == "completed"]
    if completed_runs:
        run_options = {
            f"{r['query'][:60]}... ({r['run_id'][:8]})": r["run_id"]
            for r in completed_runs
        }
        selected = st.selectbox("Select a completed run", list(run_options.keys()))
        run_id = run_options[selected]
    else:
        run_id = st.text_input("Research Run ID")
except Exception:
    run_id = st.text_input("Research Run ID")

if st.button("Evaluate") and run_id:
    with st.spinner("Running RAGAS evaluation..."):
        try:
            result = httpx.post(
                f"{API_URL}/evaluation/run/{run_id}", timeout=120
            ).json()

            if "error" in result:
                st.error(result["error"])
            else:
                scores = result.get("scores", {})
                thresholds = result.get("thresholds", {})

                col1, col2, col3, col4 = st.columns(4)
                col1.metric(
                    "Faithfulness",
                    f"{scores.get('faithfulness', 0):.2f}",
                    delta=f"threshold: {thresholds.get('faithfulness', 0)}",
                )
                col2.metric(
                    "Answer Relevancy",
                    f"{scores.get('answer_relevancy', 0):.2f}",
                    delta=f"threshold: {thresholds.get('answer_relevancy', 0)}",
                )
                col3.metric(
                    "Factual Correctness",
                    f"{scores.get('factual_correctness', 0):.2f}",
                    delta=f"threshold: {thresholds.get('factual_correctness', 0)}",
                )
                col4.metric(
                    "Evidence Grounding",
                    f"{scores.get('evidence_grounding', 0):.2f}",
                    delta=f"threshold: {thresholds.get('evidence_grounding', 0)}",
                )

                gate_status = "PASSED" if result.get("gate_passed") else "FAILED"
                if result.get("gate_passed"):
                    st.success(f"Quality gate: {gate_status}")
                else:
                    st.error(f"Quality gate: {gate_status}")

                with st.expander("Per-sample scores"):
                    st.json(scores.get("per_sample", []))

        except Exception as e:
            st.error(f"Evaluation failed: {e}")
