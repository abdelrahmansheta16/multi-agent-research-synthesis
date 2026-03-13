"""Overview page: architecture and workflow diagram."""
import streamlit as st

st.set_page_config(page_title="Overview", layout="wide")
st.title("System Overview")

st.markdown("""
## Architecture

The system is built around a **LangGraph StateGraph** that orchestrates 6 specialist agents:

| Agent | Role |
|-------|------|
| **Planner** | Decomposes research queries into focused subquestions |
| **Searcher** | Generates and rewrites search queries per subquestion |
| **Retriever** | Executes vector search against Qdrant with deduplication |
| **Synthesizer** | Drafts structured reports with inline citations |
| **Reviewer** | Critiques drafts, identifies gaps, triggers retries |
| **Formatter** | Normalizes citations, produces Markdown/HTML/JSON output |

## Workflow

```
START -> task_intake -> planning -> search_query_generation -> retrieval
     -> evidence_scoring -> synthesis -> review
         |                                  |
         |<-- (retry if review fails) <-----|
         |                                  |
         |--> finalize_output -> END <------|
```

## Tech Stack

- **Orchestration**: LangGraph (StateGraph with retry edges)
- **Vector DB**: Qdrant (cosine similarity + payload filtering)
- **Relational DB**: PostgreSQL + SQLAlchemy + Alembic
- **LLM**: Configurable (OpenAI / Anthropic)
- **Evaluation**: RAGAS v0.2
- **API**: FastAPI
- **Frontend**: Streamlit
""")
