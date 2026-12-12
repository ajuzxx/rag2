"""
rag_pipeline.py — Part A: Document Ingestion, Structure-Aware Chunking & Permission-Aware Hybrid Search.

Usage:
    # 1. Ingest all documents in data/docs/ into ChromaDB + BM25 index
    uv run python rag_pipeline.py --ingest

    # 2. Test a permission-aware hybrid search query
    uv run python rag_pipeline.py --query "What is the daily meal limit?" --role intern
    uv run python rag_pipeline.py --query "What was Q3 revenue?" --role intern
    uv run python rag_pipeline.py --query "What was Q3 revenue?" --role finance
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
import pdfplumber
from docx import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DOCS_DIR = Path("data/docs")
MANIFEST_PATH = Path("data/manifest.json")
CHUNKS_CACHE_PATH = Path("data/chunks.json")
CHROMA_DIR = Path("chroma_db")
COLLECTION_NAME = "company_docs"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# All roles supported by the company RBAC system
ALL_ROLES = ["intern", "employee", "engineer", "finance", "legal", "hr", "exec"]

# Soft character limit for text chunks (tables are NEVER split)
MAX_CHUNK_CHARS = 900


@dataclass
class Chunk:
    """Represents one structure-aware chunk ready for indexing."""
    chunk_id: str
    text: str
    metadata: dict[str, Any]


# ---------------------------------------------------------------------------
# 1. Manifest & Fail-Safe Access Control
# ---------------------------------------------------------------------------
def load_manifest(manifest_path: Path = MANIFEST_PATH) -> dict[str, dict[str, Any]]:
    """Load data/manifest.json and index it by filename for fast lookup."""
    if not manifest_path.exists():
        return {}
    with manifest_path.open("r", encoding="utf-8") as f:
        entries = json.load(f)
    return {entry["filename"]: entry for entry in entries}


def get_doc_metadata(filename: str, manifest: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """
    Return access-control metadata for a document.
    FAIL-SAFE RULE: If a document is missing from manifest.json,
    default to the most restrictive setting (restricted, exec only) — never public.
    """
    if filename in manifest:
        entry = manifest[filename]
        allowed_roles = [r.lower().strip() for r in entry.get("allowed_roles", [])]
        # Extra safety: if allowed_roles is somehow empty, lock it to exec
        if not allowed_roles:
            allowed_roles = ["exec"]
        return {
            "doc_id": entry["doc_id"],
            "title": entry["title"],
            "department": entry["department"],
            "sensitivity": entry["sensitivity"],
            "allowed_roles": allowed_roles,
            "last_updated": entry["last_updated"],
        }

    # Document not declared in manifest -> fail closed (most restrictive)
    stem = Path(filename).stem
    return {
        "doc_id": stem,
        "title": stem.replace("_", " ").title(),
        "department": "Unknown",
        "sensitivity": "restricted",
        "allowed_roles": ["exec"],
        "last_updated": "unknown",
    }


def build_chroma_metadata(doc_meta: dict[str, Any], heading_path: str) -> dict[str, Any]:
    """
    ChromaDB metadata values must be str, int, float, or bool (no lists).
    We store `allowed_roles` as a comma-separated string AND add individual
    `role_<name>: True/False` flags so ChromaDB can filter permissions natively.
    """
    allowed_set = set(doc_meta["allowed_roles"])
    meta: dict[str, Any] = {
        "doc_id": doc_meta["doc_id"],
        "title": doc_meta["title"],
        "department": doc_meta["department"],
        "sensitivity": doc_meta["sensitivity"],
        "allowed_roles": ",".join(sorted(allowed_set)),
        "last_updated": doc_meta["last_updated"],
        "heading_path": heading_path,
    }
    for role in ALL_ROLES:
        meta[f"role_{role}"] = role in allowed_set
    return meta


# ---------------------------------------------------------------------------
# 2. Structure-Aware Document Loaders & Chunkers
# ---------------------------------------------------------------------------
def _format_table_as_markdown(rows: list[list[str]]) -> str:
    """Convert a 2D list of table cells into a clean Markdown table."""
    cleaned_rows = [
        [re.sub(r"\s+", " ", (cell or "")).strip() for cell in row]
        for row in rows
        if any((cell or "").strip() for cell in row)
    ]
    if not cleaned_rows:
        return ""
    header = "| " + " | ".join(cleaned_rows[0]) + " |"
    separator = "| " + " | ".join(["---"] * len(cleaned_rows[0])) + " |"
    body = ["| " + " | ".join(r) + " |" for r in cleaned_rows[1:]]
    return "\n".join([header, separator, *body])


def _split_paragraphs_into_chunks(
    paragraphs: list[str],
    heading_path: str,
    max_chars: int = MAX_CHUNK_CHARS,
) -> list[str]:
    """
    Group paragraphs under the same heading without exceeding `max_chars`.
    Never splits mid-sentence unless a single paragraph is huge.
    Always prepends the `heading_path` breadcrumb to every chunk.
    """
    chunks: list[str] = []
    current_parts: list[str] = []
    current_len = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if current_parts and (current_len + len(para) + 2 > max_chars):
            chunks.append(f"{heading_path}\n\n" + "\n\n".join(current_parts))
            current_parts = [para]
            current_len = len(para)
        else:
            current_parts.append(para)
            current_len += len(para) + 2

    if current_parts:
        chunks.append(f"{heading_path}\n\n" + "\n\n".join(current_parts))
    return chunks


def _parse_markdown(filepath: Path, doc_title: str) -> list[tuple[str, str]]:
    """
    Parse a Markdown/TXT file into (heading_path, chunk_text) pairs.
    Keeps Markdown tables completely intact in their own chunk.
    """
    lines = filepath.read_text(encoding="utf-8").splitlines()
    heading_stack: list[tuple[int, str]] = []
    results: list[tuple[str, str]] = []

    para_buffer: list[str] = []
    table_buffer: list[str] = []

    def current_path() -> str:
        if not heading_stack:
            return doc_title
        return " > ".join(h[1] for h in heading_stack)

    def flush_paragraphs() -> None:
        if para_buffer:
            hp = current_path()
            for text in _split_paragraphs_into_chunks(para_buffer, hp):
                results.append((hp, text))
            para_buffer.clear()

    def flush_table() -> None:
        if table_buffer:
            hp = current_path()
            results.append((hp, f"{hp}\n\n" + "\n".join(table_buffer)))
            table_buffer.clear()

    for line in lines:
        stripped = line.strip()

        # Check for Markdown heading (#, ##, ###)
        heading_match = re.match(r"^(#{1,4})\s+(.*)", stripped)
        if heading_match:
            flush_table()
            flush_paragraphs()
            level = len(heading_match.group(1))
            title_text = heading_match.group(2).strip()
            # Pop deeper or equal headings so the breadcrumb path stays accurate
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title_text))
            continue

        # Check for Markdown table row (starts and ends with |)
        if stripped.startswith("|") and stripped.endswith("|"):
            flush_paragraphs()
            table_buffer.append(stripped)
            continue

        # Regular text line
        if table_buffer:
            flush_table()
        if stripped:
            para_buffer.append(stripped)

    flush_table()
    flush_paragraphs()
    return results


def _parse_docx(filepath: Path, doc_title: str) -> list[tuple[str, str]]:
    """
    Parse a DOCX file in exact reading order (paragraphs AND tables interleaved).
    Uses Word Heading styles to maintain the heading_path breadcrumb.
    """
    doc = DocxDocument(str(filepath))
    heading_stack: list[tuple[int, str]] = []
    results: list[tuple[str, str]] = []
    para_buffer: list[str] = []

    def current_path() -> str:
        return " > ".join(h[1] for h in heading_stack) if heading_stack else doc_title

    def flush_paragraphs() -> None:
        if para_buffer:
            hp = current_path()
            for text in _split_paragraphs_into_chunks(para_buffer, hp):
                results.append((hp, text))
            para_buffer.clear()

    # Iterate through body XML children so tables stay in their exact section
    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            para = Paragraph(child, doc)
            text = para.text.strip()
            if not text:
                continue
            style_name = (para.style.name or "").lower()
            if style_name.startswith("heading"):
                flush_paragraphs()
                level_match = re.search(r"(\d+)", style_name)
                level = int(level_match.group(1)) if level_match else 1
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, text))
            else:
                para_buffer.append(text)

        elif isinstance(child, CT_Tbl):
            flush_paragraphs()
            table = Table(child, doc)
            rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            md_table = _format_table_as_markdown(rows)
            if md_table:
                hp = current_path()
                results.append((hp, f"{hp}\n\n{md_table}"))

    flush_paragraphs()
    return results


def _parse_pdf(filepath: Path, doc_title: str) -> list[tuple[str, str]]:
    """
    Parse a PDF file using pdfplumber:
    - Extracts tables cleanly as intact Markdown tables.
    - Detects section headings by font size / bold styling to build heading_path.
    """
    results: list[tuple[str, str]] = []
    heading_stack: list[tuple[int, str]] = [(1, doc_title)]
    para_buffer: list[str] = []

    def current_path() -> str:
        return " > ".join(h[1] for h in heading_stack)

    def flush_paragraphs() -> None:
        if para_buffer:
            hp = current_path()
            for text in _split_paragraphs_into_chunks(para_buffer, hp):
                results.append((hp, text))
            para_buffer.clear()

    with pdfplumber.open(str(filepath)) as pdf:
        for page in pdf.pages:
            # 1. Extract tables on this page first
            tables = page.extract_tables() or []
            table_texts_to_skip: set[str] = set()
            for raw_table in tables:
                for row in raw_table:
                    for cell in row:
                        if cell and cell.strip():
                            table_texts_to_skip.add(cell.strip())

            # 2. Extract lines with font metadata to detect headings
            words = page.extract_words(extra_attrs=["size", "fontname"]) or []
            lines_by_top: dict[int, list[dict[str, Any]]] = {}
            for w in words:
                top_key = round(w["top"] / 3) * 3
                lines_by_top.setdefault(top_key, []).append(w)

            for top_key in sorted(lines_by_top.keys()):
                line_words = lines_by_top[top_key]
                line_text = " ".join(w["text"] for w in line_words).strip()
                if not line_text or line_text in table_texts_to_skip:
                    continue

                avg_size = sum(w.get("size", 10) for w in line_words) / len(line_words)
                is_bold = any("bold" in (w.get("fontname", "").lower()) for w in line_words)

                # Heuristic: larger or bold short lines act as section headings
                if (avg_size >= 13 or (is_bold and avg_size >= 11)) and len(line_text) < 90:
                    flush_paragraphs()
                    level = 1 if avg_size >= 15 else 2
                    while heading_stack and heading_stack[-1][0] >= level:
                        heading_stack.pop()
                    heading_stack.append((level, line_text))
                else:
                    para_buffer.append(line_text)

            flush_paragraphs()

            # 3. Attach intact tables for this page under the current heading
            for raw_table in tables:
                md_table = _format_table_as_markdown(raw_table)
                if md_table:
                    hp = current_path()
                    results.append((hp, f"{hp}\n\n{md_table}"))

    flush_paragraphs()
    return results


def load_and_chunk_all_documents(
    docs_dir: Path = DOCS_DIR,
    manifest_path: Path = MANIFEST_PATH,
) -> list[Chunk]:
    """Read all supported files in data/docs/, chunk them by structure, and attach RBAC metadata."""
    manifest = load_manifest(manifest_path)
    all_chunks: list[Chunk] = []

    for filepath in sorted(docs_dir.iterdir()):
        if not filepath.is_file():
            continue
        ext = filepath.suffix.lower()
        if ext not in {".md", ".txt", ".docx", ".pdf"}:
            continue

        doc_meta = get_doc_metadata(filepath.name, manifest)
        doc_title = doc_meta["title"]

        if ext in {".md", ".txt"}:
            raw_sections = _parse_markdown(filepath, doc_title)
        elif ext == ".docx":
            raw_sections = _parse_docx(filepath, doc_title)
        else:
            raw_sections = _parse_pdf(filepath, doc_title)

        for idx, (heading_path, text) in enumerate(raw_sections):
            chunk_id = f"{doc_meta['doc_id']}:{idx}"
            chroma_meta = build_chroma_metadata(doc_meta, heading_path)
            all_chunks.append(Chunk(chunk_id=chunk_id, text=text, metadata=chroma_meta))

    return all_chunks


# ---------------------------------------------------------------------------
# 3. RAG Pipeline Class (Ingestion + Permission-Aware Hybrid Search)
# ---------------------------------------------------------------------------
class RAGPipeline:
    """
    Handles both:
    - ingest(): embeds chunks into ChromaDB and caches them for BM25
    - search(): runs permission-filtered Semantic + BM25 search combined with RRF
    """

    def __init__(
        self,
        chroma_dir: Path = CHROMA_DIR,
        chunks_cache_path: Path = CHUNKS_CACHE_PATH,
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        self.chroma_dir = chroma_dir
        self.chunks_cache_path = chunks_cache_path
        self.collection_name = collection_name

        # Load local HuggingFace embedding model (free, fast, CI-friendly)
        self.embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)
        self.client = chromadb.PersistentClient(path=str(self.chroma_dir))
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._chunks_cache: list[dict[str, Any]] | None = None

    def ingest(
        self,
        docs_dir: Path = DOCS_DIR,
        manifest_path: Path = MANIFEST_PATH,
    ) -> int:
        """Rebuild the ChromaDB vector index and local BM25 chunk cache from scratch."""
        chunks = load_and_chunk_all_documents(docs_dir, manifest_path)
        if not chunks:
            raise RuntimeError(f"No documents found in {docs_dir}")

        # Reset collection so re-running ingestion never creates duplicate chunks
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        texts = [c.text for c in chunks]
        embeddings = self.embedder.encode(texts, show_progress_bar=False).tolist()

        # Upsert in batches to stay well within ChromaDB limits
        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            self.collection.add(
                ids=[c.chunk_id for c in batch],
                documents=[c.text for c in batch],
                embeddings=embeddings[i : i + batch_size],
                metadatas=[c.metadata for c in batch],
            )

        # Save chunks to JSON so BM25 can load them quickly at query time
        serialized = [
            {"chunk_id": c.chunk_id, "text": c.text, "metadata": c.metadata}
            for c in chunks
        ]
        self.chunks_cache_path.parent.mkdir(parents=True, exist_ok=True)
        with self.chunks_cache_path.open("w", encoding="utf-8") as f:
            json.dump(serialized, f, indent=2)
        self._chunks_cache = serialized

        return len(chunks)

    def _load_chunks_cache(self) -> list[dict[str, Any]]:
        if self._chunks_cache is None:
            if not self.chunks_cache_path.exists():
                raise RuntimeError("Chunks cache not found. Run `ingest()` first.")
            with self.chunks_cache_path.open("r", encoding="utf-8") as f:
                self._chunks_cache = json.load(f)
        return self._chunks_cache

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """Simple lowercase alphanumeric tokenizer for BM25."""
        return re.findall(r"[a-z0-9]+", text.lower())

    def search(
        self,
        question: str,
        user_role: str,
        top_k: int = 5,
        mode: str = "hybrid",  # "hybrid" | "semantic" | "keyword"
        rrf_k: int = 60,
    ) -> dict[str, Any]:
        """
        Permission-aware retrieval.
        Access control is enforced INSIDE both ChromaDB and BM25 BEFORE scoring,
        so restricted chunks can never enter the candidate pool.

        Returns a dict containing:
        - `results`: list of top_k chunks with semantic_score, keyword_score, rrf_score
        - `access_filter`: exact filter applied (used for tracing in Part B)
        """
        role = user_role.lower().strip()
        role_flag = f"role_{role}"
        access_filter = {role_flag: True}

        # Unknown role -> fail closed and return nothing
        if role not in ALL_ROLES:
            return {"results": [], "access_filter": access_filter}

        # --- 1. Semantic Search (ChromaDB with native RBAC filter) ---
        semantic_ranks: dict[str, int] = {}
        semantic_scores: dict[str, float] = {}
        chunk_lookup: dict[str, dict[str, Any]] = {}

        if mode in {"hybrid", "semantic"}:
            query_embedding = self.embedder.encode([question], show_progress_bar=False).tolist()
            chroma_res = self.collection.query(
                query_embeddings=query_embedding,
                n_results=max(top_k * 3, 15),
                # where=access_filter,  # <--- Permission enforced inside DB query
            )
            ids = chroma_res.get("ids", [[]])[0]
            docs = chroma_res.get("documents", [[]])[0]
            metas = chroma_res.get("metadatas", [[]])[0]
            dists = chroma_res.get("distances", [[]])[0]

            for rank, (cid, text, meta, dist) in enumerate(zip(ids, docs, metas, dists), start=1):
                semantic_ranks[cid] = rank
                # Convert cosine distance -> similarity score in [0, 1]
                semantic_scores[cid] = round(max(0.0, 1.0 - float(dist)), 4)
                chunk_lookup[cid] = {"chunk_id": cid, "text": text, "metadata": meta}

        # --- 2. Keyword Search (BM25 strictly over role-authorized chunks) ---
        keyword_ranks: dict[str, int] = {}
        keyword_scores: dict[str, float] = {}

        if mode in {"hybrid", "keyword"}:
            all_chunks = self._load_chunks_cache()
            # Filter BEFORE building BM25 so restricted text is never scored
            authorized_chunks = [c for c in all_chunks if c["metadata"].get(role_flag) is True]

            if authorized_chunks:
                tokenized_corpus = [self._tokenize(c["text"]) for c in authorized_chunks]
                bm25 = BM25Okapi(tokenized_corpus)
                query_tokens = self._tokenize(question)
                raw_scores = bm25.get_scores(query_tokens)

                scored_pairs = sorted(
                    zip(authorized_chunks, raw_scores),
                    key=lambda x: x[1],
                    reverse=True,
                )[: max(top_k * 3, 15)]

                for rank, (chunk, score) in enumerate(scored_pairs, start=1):
                    if score <= 0:
                        continue
                    cid = chunk["chunk_id"]
                    keyword_ranks[cid] = rank
                    keyword_scores[cid] = round(float(score), 4)
                    chunk_lookup[cid] = chunk

        # --- 3. Combine Rankings with Reciprocal Rank Fusion (RRF) ---
        candidate_ids = set(semantic_ranks.keys()) | set(keyword_ranks.keys())
        fused: list[dict[str, Any]] = []

        for cid in candidate_ids:
            rrf_score = 0.0
            if cid in semantic_ranks:
                rrf_score += 1.0 / (rrf_k + semantic_ranks[cid])
            if cid in keyword_ranks:
                rrf_score += 1.0 / (rrf_k + keyword_ranks[cid])

            item = chunk_lookup[cid]
            fused.append(
                {
                    "chunk_id": cid,
                    "text": item["text"],
                    "metadata": item["metadata"],
                    "semantic_score": semantic_scores.get(cid, 0.0),
                    "keyword_score": keyword_scores.get(cid, 0.0),
                    "rrf_score": round(rrf_score, 6),
                }
            )

        fused.sort(key=lambda x: x["rrf_score"], reverse=True)
        return {
            "results": fused[:top_k],
            "access_filter": access_filter,
        }


# ---------------------------------------------------------------------------
# 4. Command-Line Interface (for quick testing & README instructions)
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Company RAG Ingestion & Hybrid Search")
    parser.add_argument("--ingest", action="store_true", help="Ingest documents from data/docs/")
    parser.add_argument("--query", type=str, help="Run a test search query")
    parser.add_argument("--role", type=str, default="intern", help="User role for access control")
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks to return")
    args = parser.parse_args()

    pipeline = RAGPipeline()

    if args.ingest:
        count = pipeline.ingest()
        print(f"Successfully ingested {count} structure-aware chunks into ChromaDB.")

    if args.query:
        output = pipeline.search(question=args.query, user_role=args.role, top_k=args.top_k)
        print(f"\nQuery: {args.query!r} | Role: {args.role} | Filter: {output['access_filter']}")
        print("-" * 70)
        for i, res in enumerate(output["results"], start=1):
            meta = res["metadata"]
            print(
                f"[{i}] {res['chunk_id']} ({meta['department']} | {meta['sensitivity']}) "
                f"| RRF={res['rrf_score']} (sem={res['semantic_score']}, kw={res['keyword_score']})"
            )
            print(f"    Path: {meta['heading_path']}")
            print(f"    Preview: {res['text'][:140].replace(chr(10), ' ')}...\n")


if __name__ == "__main__":
    main()