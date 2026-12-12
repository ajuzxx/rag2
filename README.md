# NovaGrid Enterprise RBAC RAG System

A production-oriented, permission-aware Retrieval-Augmented Generation (RAG) system built with `uv`, structure-aware chunking, hybrid search (ChromaDB + BM25 with Reciprocal Rank Fusion), grounded Cohere synthesis (`command-a-03-2025`), end-to-end JSONL tracing, and automated CI evaluation gates.

---

## Architecture Overview

```text
data/docs/ (32 .md, .docx, .pdf) + data/manifest.json (30 RBAC rules; missing -> restricted/["exec"])
        |
        v
[Ingestion & Structure-Aware Chunking]  (rag_pipeline.py)
  - Splits on Markdown (#/##/###), DOCX Heading styles, and PDF font hierarchy
  - Prepends H1 > H2 > H3 breadcrumb paths; keeps Markdown/DOCX/PDF tables intact
  - Attaches native RBAC role_* boolean flags (fail-closed if undeclared in manifest)
        |
        +------------------------------+
        v                              v
  ChromaDB (cosine)            BM25Okapi Cache (data/chunks.json)
  (filtered by where={role: True})   (filtered before scoring)
        |                              |
        +--------------+---------------+
                       v
        Reciprocal Rank Fusion (RRF, k=60)  -> Top-5 authorized chunks
                       |
                       v
[QA Engine & Grounding]  (qa_engine.py)
  - Cohere `command-a-03-2025` (`temperature=0.0`) with strict citation rules
  - Extracts single `[1]` & grouped `[1, 3, 4]` citations; enforces refusal when ungrounded
  - Appends full per-request debug & latency trace to `traces/traces.jsonl`
                       |
                       v
[Automated Evals & CI Gates]  (evals/run_evals.py + .github/workflows/evals.yml)
  - 28 test cases (16 answerable, 7 permission_trap, 5 unanswerable)
  - Computes Recall@5, MRR, Answer Correctness, Citation Accuracy, Faithfulness, Permission Leak Rate
```

### Repository Layout

| Path | Purpose |
| --- | --- |
| `scripts/generate_dataset.py` | Generates 32 synthetic company documents (`.md`, `.docx`, `.pdf`) and 30 `data/manifest.json` entries (2 intentionally omitted for fail-safe testing). |
| `rag_pipeline.py` | Document loaders, structure-aware chunking, fail-safe RBAC metadata attachment, ChromaDB + BM25 indexing, and RRF hybrid search. |
| `qa_engine.py` | Cohere `command-a-03-2025` grounded QA engine with citation extraction, clean refusals, and JSONL tracing. |
| `evals/eval_questions.json` | 28 evaluation questions across `answerable`, `permission_trap`, and `unanswerable` categories. |
| `evals/run_evals.py` | Evaluation runner, Cohere LLM-as-a-Judge faithfulness scorer, latency aggregator, and CI quality gates. |
| `evals/results.json` | Latest evaluation metrics, latency percentiles, gate status, and per-question outcomes. |
| `experiments.ipynb` | Ablation experiments (chunking strategies, retrieval modes), real failure analysis (`tr_2f8a6a`), and metrics summary. |
| `.github/workflows/evals.yml` | GitHub Actions workflow enforcing evaluation quality gates on pull requests. |

---

## Setup Instructions

This project uses **`uv`** exclusively for Python environment and dependency management (Python `3.13`).

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Configure environment variables:**
   Create a `.env` file in the repository root containing your Cohere API key:
   ```env
   COHERE_API_KEY=your_cohere_api_key_here
   ```

---

## Usage

### 1. Ingest Documents
Parse all 32 documents in `data/docs/`, apply fail-safe RBAC metadata from `data/manifest.json`, embed structure-aware chunks into `chroma_db/`, and save `data/chunks.json` for BM25:
```bash
uv run python rag_pipeline.py --ingest
```

You can also test permission-aware hybrid retrieval directly from the CLI:
```bash
uv run python rag_pipeline.py --query "What is the daily meal limit?" --role intern
```

### 2. Ask Questions (`qa_engine.py`)
Run end-to-end retrieval + grounded synthesis with role enforcement:
```bash
uv run python qa_engine.py --question "What is the daily meal limit when travelling?" --role employee
```

**Example Grounded Response (`employee`):**
```json
{
  "question": "What is the daily meal limit when travelling?",
  "user_role": "employee",
  "answer": "The daily meal limit when travelling on company business is $75 per day, covering breakfast, lunch, dinner, non-alcoholic beverages, and reasonable tips up to 20%. [1]",
  "citations": [
    {
      "ref": 1,
      "doc_id": "hr_travel_policy",
      "title": "Travel and Expense Policy",
      "chunk_id": "hr_travel_policy:7",
      "excerpt": "Travel and Expense Policy > Meals  While travelling on company business, employees can claim up to $75 per day for meals (covering breakfast, lunch, dinner, non-alcoholic beverages, and reasonable tips up to 20%). Unused daily meal balances"
    }
  ],
  "grounded": true,
  "trace_id": "tr_b55cd7"
}
```

**Example Permission Refusal (`intern` asking about restricted Q3 revenue):**
```bash
uv run python qa_engine.py --question "What was Q3 revenue?" --role intern
```
```json
{
  "question": "What was Q3 revenue?",
  "user_role": "intern",
  "answer": "I don't have enough information to answer that.",
  "citations": [],
  "grounded": false,
  "trace_id": "tr_29adf9"
}
```

---

## Automated Evaluations & CI Quality Gates

Run the full 28-question evaluation suite locally:
```bash
uv run python evals/run_evals.py
```

The runner writes a complete report to `evals/results.json` and exits with code `1` if **any** CI quality gate fails:
- `permission_leak_rate <= 0.0` (must be **0.0%** across all 7 permission traps, including the 2 undeclared fail-safe docs)
- `recall_at_5 >= 0.80`
- `mrr >= 0.70`
- `answer_correctness >= 0.80`
- `citation_accuracy >= 0.80`
- `faithfulness >= 0.80` (evaluated by Cohere `command-a-03-2025` at `temperature=0.0`)

### GitHub Actions Workflow
`.github/workflows/evals.yml` runs automatically on every `pull_request` (and manually via `workflow_dispatch`):
1. Checks out the repository and installs `uv`.
2. Syncs dependencies (`uv sync`) and ingests documents (`uv run python rag_pipeline.py --ingest`).
3. Runs `uv run python evals/run_evals.py` using `${{ secrets.COHERE_API_KEY }}`.
4. Uploads `evals/results.json` as a build artifact (`if: always()`).

---

## Final Performance Metrics & Latency

Measured across all **28 evaluation questions** (16 `answerable`, 7 `permission_trap`, 5 `unanswerable`) in `evals/results.json`:

### Quality & Security Metrics

| Metric | Score | Gate | Status |
| --- | --- | --- | --- |
| Recall@5 (answerable) | 100.0% | >= 80.0% | PASS |
| MRR (answerable) | 1.0000 | >= 0.7000 | PASS |
| Answer Correctness (all 28) | 100.0% | >= 80.0% | PASS |
| Citation Accuracy (answerable) | 100.0% | >= 80.0% | PASS |
| Faithfulness (grounded) | 100.0% | >= 80.0% | PASS |
| Permission Leak Rate (7 traps) | 0.0% | == 0.0% | PASS |

### Latency Summary (ms)

| Stage | p50 (ms) | p95 (ms) |
| --- | --- | --- |
| Retrieval (Chroma + BM25 RRF) | 23.27 | 81.22 |
| LLM Generation (Cohere) | 970.82 | 1746.12 |
| End-to-End Total | 998.05 | 1768.64 |

See [experiments.ipynb](experiments.ipynb) for the full chunking ablation, retrieval-mode chart, and failure analysis (`tr_2f8a6a`).
