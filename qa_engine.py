"""
qa_engine.py — Part B: Grounded Cited Answers, Permission-Aware Refusals & End-to-End Tracing.

Usage:
    # Ask as an intern (refuses finance questions)
    uv run python qa_engine.py --question "What was Q3 revenue?" --role intern

    # Ask as finance (answers with exact citations)
    uv run python qa_engine.py --question "What was Q3 revenue?" --role finance

    # Ask a general HR question as an employee
    uv run python qa_engine.py --question "What is the daily meal limit when travelling?" --role employee
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cohere
from dotenv import load_dotenv

from rag_pipeline import RAGPipeline

# Load COHERE_API_KEY from .env
load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
COHERE_MODEL = "command-a-03-2025"
TRACES_PATH = Path("traces/traces.jsonl")
REFUSAL_TEXT = "I don't have enough information to answer that."

SYSTEM_PROMPT = f"""You are a strict, accurate company knowledge assistant.
Follow these rules without exception:
1. Answer ONLY using the numbered context sources provided below. Never use outside knowledge.
2. Cite the source number in square brackets immediately after every factual claim, e.g. [1] or [2].
3. If the provided sources do NOT contain enough information to answer the question, reply with this EXACT sentence and nothing else:
   {REFUSAL_TEXT}
4. NEVER mention, hint at, or speculate about restricted, confidential, or missing documents.
5. Keep your answer concise, direct, and completely faithful to the cited excerpts."""


class QAEngine:
    """
    Turns permission-filtered retrieval into grounded, cited JSON answers
    and records a full debug trace for every call.
    """

    def __init__(
        self,
        pipeline: RAGPipeline | None = None,
        model: str = COHERE_MODEL,
        traces_path: Path = TRACES_PATH,
    ) -> None:
        self.pipeline = pipeline or RAGPipeline()
        self.model = model
        self.traces_path = traces_path

        api_key = os.getenv("COHERE_API_KEY") or os.getenv("CO_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Missing COHERE_API_KEY. Add COHERE_API_KEY=... to your .env file."
            )
        self.co = cohere.ClientV2(api_key=api_key)

    @staticmethod
    def _build_user_prompt(question: str, chunks: list[dict[str, Any]]) -> str:
        """Format retrieved chunks as numbered sources [1], [2], ... for the LLM."""
        context_blocks: list[str] = []
        for idx, chunk in enumerate(chunks, start=1):
            meta = chunk["metadata"]
            block = (
                f"[{idx}] Title: {meta['title']} | Doc ID: {meta['doc_id']} "
                f"| Chunk ID: {chunk['chunk_id']}\n"
                f"{chunk['text']}"
            )
            context_blocks.append(block)

        context_str = "\n\n---\n\n".join(context_blocks)
        return f"Context Sources:\n{context_str}\n\nQuestion: {question}\n\nAnswer:"

    @staticmethod
    def _extract_citations(
        answer_text: str, chunks: list[dict[str, Any]]
    ) -> tuple[list[dict[str, Any]], bool]:
        """
        Parse [1], [2], ... markers from the LLM answer and map them back
        to the exact retrieved chunks.
        Returns (citations_list, is_grounded).
        """
        normalized = answer_text.strip().lower()
        if "don't have enough information" in normalized or "do not have enough information" in normalized:
            return [], False

        # Find unique reference numbers in order of appearance
        # Match both single citations like [1] and grouped citations like [1, 3, 4]
        cited_nums: list[int] = []
        for group in re.findall(r"\[([\d,\s]+)\]", answer_text):
            for num_str in re.findall(r"\d+", group):
                num = int(num_str)
                if 1 <= num <= len(chunks) and num not in cited_nums:
                    cited_nums.append(num)
                    
        if not cited_nums:
            return [], False

        citations: list[dict[str, Any]] = []
        for num in cited_nums:
            chunk = chunks[num - 1]
            meta = chunk["metadata"]
            # Clean short excerpt for the JSON response
            excerpt = chunk["text"].replace("\n", " ").strip()[:240]
            citations.append(
                {
                    "ref": num,
                    "doc_id": meta["doc_id"],
                    "title": meta["title"],
                    "chunk_id": chunk["chunk_id"],
                    "excerpt": excerpt,
                }
            )

        return citations, True

    def _save_trace(self, trace_record: dict[str, Any]) -> None:
        """Append one complete JSON trace line to traces/traces.jsonl."""
        self.traces_path.parent.mkdir(parents=True, exist_ok=True)
        with self.traces_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(trace_record, ensure_ascii=False) + "\n")

    def ask(
        self,
        question: str,
        user_role: str,
        top_k: int = 5,
        search_mode: str = "hybrid",
    ) -> dict[str, Any]:
        """
        Main entry point:
        1. Retrieve top_k permission-filtered chunks
        2. Generate a grounded, cited answer with Cohere
        3. Save an end-to-end trace with per-stage latencies
        4. Return the exact assignment JSON response
        """
        total_start = time.perf_counter()
        trace_id = f"tr_{uuid.uuid4().hex[:6]}"

        # --- Stage 1: Permission-Aware Retrieval ---
        ret_start = time.perf_counter()
        search_out = self.pipeline.search(
            question=question,
            user_role=user_role,
            top_k=top_k,
            mode=search_mode,
        )
        retrieval_ms = round((time.perf_counter() - ret_start) * 1000, 2)

        chunks = search_out["results"]
        access_filter = search_out["access_filter"]

        # --- Stage 2: LLM Generation (Cohere ClientV2) ---
        llm_start = time.perf_counter()
        if not chunks:
            # No authorized chunks found -> refuse immediately without calling LLM
            user_prompt = ""
            answer_text = REFUSAL_TEXT
            citations: list[dict[str, Any]] = []
            grounded = False
        else:
            user_prompt = self._build_user_prompt(question, chunks)
            response = self.co.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,  # Deterministic, factual answers
            )
            answer_text = response.message.content[0].text.strip()
            citations, grounded = self._extract_citations(answer_text, chunks)

            # Enforce clean refusal text if the model refused
            if not grounded:
                answer_text = REFUSAL_TEXT
                citations = []

        llm_ms = round((time.perf_counter() - llm_start) * 1000, 2)
        total_ms = round((time.perf_counter() - total_start) * 1000, 2)

        # --- Stage 3: Build Final JSON Response ---
        result = {
            "question": question,
            "user_role": user_role,
            "answer": answer_text,
            "citations": citations,
            "grounded": grounded,
            "trace_id": trace_id,
        }

        # --- Stage 4: Record Full Trace ---
        trace_record = {
            "trace_id": trace_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "question": question,
            "user_role": user_role,
            "access_filter": access_filter,
            "retrieved_chunks": [
                {
                    "chunk_id": c["chunk_id"],
                    "doc_id": c["metadata"]["doc_id"],
                    "sensitivity": c["metadata"]["sensitivity"],
                    "allowed_roles": c["metadata"]["allowed_roles"],
                    "semantic_score": c["semantic_score"],
                    "keyword_score": c["keyword_score"],
                    "rrf_score": c["rrf_score"],
                }
                for c in chunks
            ],
            "prompt": user_prompt,
            "answer": answer_text,
            "citations": citations,
            "grounded": grounded,
            "latency_ms": {
                "retrieval_ms": retrieval_ms,
                "llm_ms": llm_ms,
                "total_ms": total_ms,
            },
        }
        self._save_trace(trace_record)

        return result


# ---------------------------------------------------------------------------
# Command-Line Interface
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Company RAG QA Engine (Cohere)")
    parser.add_argument("--question", type=str, required=True, help="Question to ask")
    parser.add_argument("--role", type=str, default="intern", help="User role")
    parser.add_argument("--top-k", type=int, default=5, help="Chunks to retrieve")
    args = parser.parse_args()

    engine = QAEngine()
    response = engine.ask(question=args.question, user_role=args.role, top_k=args.top_k)
    print(json.dumps(response, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()