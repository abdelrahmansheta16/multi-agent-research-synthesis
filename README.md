# Multi-Agent Research Synthesis

An 8-node **LangGraph** multi-agent research synthesis system backed by **Qdrant** vector retrieval, **PostgreSQL/Alembic** run persistence, and automated **RAGAS v0.2** evaluation.

```text
Python 3.12 | FastAPI | LangGraph | Qdrant | PostgreSQL + Alembic | RAGAS v0.2 | Streamlit
```

---

## 8-Node LangGraph Workflow

```mermaid
flowchart TD
    S((START)) --> TI["1. task_intake"]
    TI -- "invalid / rejected" --> E((END))
    TI -- "valid" --> PL["2. planning<br/>(decompose into subquestions)"]
    PL --> SQ["3. search_query_generation"]
    SQ --> RT["4. retrieval<br/>(Qdrant + document corpus)"]
    RT --> ES["5. evidence_scoring<br/>(relevance & coverage)"]
    ES --> SY["6. synthesis<br/>(cited markdown draft)"]
    SY --> RV["7. review<br/>(quality & grounding check)"]
    RV -- "insufficient evidence / retry" --> SQ
    RV -- "approved" --> FO["8. finalize_output"]
    FO --> E
```

---

## Automated RAGAS v0.2 Evaluation (`app/evaluation/ragas_runner.py`)

Every completed research run is scored per subquestion (`SingleTurnSample`) against its retrieved evidence contexts:

| Metric | Library Primitive | What It Measures |
| :--- | :--- | :--- |
| **Faithfulness** | `ragas.metrics.Faithfulness` | Whether every synthesized claim is grounded in retrieved evidence |
| **Answer Relevancy** | `ragas.metrics.AnswerRelevancy` | How directly each report section answers its target subquestion |
| **Factual Correctness** | `ragas.metrics.FactualCorrectness` | Claim-level precision and recall against supporting evidence |
| **Evidence Grounding** | `ragas.metrics.AspectCritic` | Strict rubric check ensuring zero unsupported extrapolations |

---

## Key Capabilities

- **Iterative Review-Retry Loop:** The `review` node routes back to `search_query_generation` whenever evidence coverage or grounding falls below threshold before finalizing output.
- **Hybrid Corpus Ingestion:** Parses PDF (`pdfplumber` / `PyMuPDF`), DOCX, HTML, and Markdown into chunked Qdrant collections.
- **Persistent Run Tracking:** Stores sessions, runs, subquestions, evidence items, reports, and RAGAS scores via SQLAlchemy async + Alembic migrations.
- **Multi-Page Dashboard:** Streamlit UI covering corpus ingestion, research execution, report inspection, and evaluation analytics.

---

## Quickstart

### Docker Compose
```bash
cp .env.example .env
# Add OPENAI_API_KEY / ANTHROPIC_API_KEY
docker compose up --build
```

### Local Development
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.api.main:app --reload
```

---

## Testing

```bash
pytest -v
```

---

## License

MIT — see [LICENSE](./LICENSE).
