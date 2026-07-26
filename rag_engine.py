"""
RAG Engine — loads cybersecurity PDFs into ChromaDB
and answers questions from them using Groq (Llama 3).
"""

import os
import hashlib
import chromadb
from chromadb.utils import embedding_functions
from groq import Groq
from pypdf import PdfReader

# ── Config ────────────────────────────────────────────────────
DOCS_FOLDER   = "docs"          # put your PDFs here
DB_FOLDER     = "chroma_db"     # vector DB saved here
CHUNK_SIZE    = 800             # characters per chunk
CHUNK_OVERLAP = 100

# Embedding model (runs locally, no API needed)
EMBED_MODEL = "all-MiniLM-L6-v2"   # ~80MB, downloads once

# ── ChromaDB client ───────────────────────────────────────────
_client = None
_collection = None

def _get_collection():
    global _client, _collection
    if _collection is None:
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBED_MODEL
        )
        _client = chromadb.PersistentClient(path=DB_FOLDER)
        _collection = _client.get_or_create_collection(
            name="cybersec_docs",
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"}
        )
    return _collection

# ── PDF helpers ───────────────────────────────────────────────
def _extract_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    return "\n".join(
        page.extract_text() or "" for page in reader.pages
    )

def _chunk_text(text: str, source: str):
    """Split text into overlapping chunks."""
    chunks, ids, metas = [], [], []
    start = 0
    idx = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()
        if chunk:
            uid = hashlib.md5(f"{source}_{idx}".encode()).hexdigest()
            chunks.append(chunk)
            ids.append(uid)
            metas.append({"source": os.path.basename(source), "chunk": idx})
        start = end - CHUNK_OVERLAP
        idx += 1
    return chunks, ids, metas

def ingest_pdfs(progress_callback=None):
    """Load all PDFs in docs/ into ChromaDB. Returns count of new docs."""
    col = _get_collection()
    pdf_files = [f for f in os.listdir(DOCS_FOLDER) if f.endswith(".pdf")]
    if not pdf_files:
        return 0

    new_docs = 0
    for i, fname in enumerate(pdf_files):
        path = os.path.join(DOCS_FOLDER, fname)
        if progress_callback:
            progress_callback(f"📄 Loading: {fname}", i / len(pdf_files))

        text = _extract_text(path)
        chunks, ids, metas = _chunk_text(text, fname)

        # Only add chunks not already in DB
        existing = col.get(ids=ids)["ids"]
        new_chunks = [(c, i, m) for c, i, m in zip(chunks, ids, metas) if i not in existing]

        if new_chunks:
            col.add(
                documents=[c for c, _, _ in new_chunks],
                ids=[i for _, i, _ in new_chunks],
                metadatas=[m for _, _, m in new_chunks]
            )
            new_docs += 1

    return new_docs

def get_doc_count():
    try:
        return _get_collection().count()
    except:
        return 0

def get_ingested_sources():
    try:
        results = _get_collection().get(include=["metadatas"])
        sources = set(m["source"] for m in results["metadatas"])
        return list(sources)
    except:
        return []

# ── RAG Query ─────────────────────────────────────────────────
def rag_query(question: str, api_key: str, n_results: int = 4) -> dict:
    """
    Retrieve relevant chunks from ChromaDB, then ask Groq
    to answer using only those chunks.
    Returns {"answer": str, "sources": [str]}
    """
    col = _get_collection()

    if col.count() == 0:
        return {
            "answer": "⚠️ No documents in the knowledge base yet. Please upload PDFs first.",
            "sources": []
        }

    # Retrieve top-k relevant chunks
    results = col.query(
        query_texts=[question],
        n_results=min(n_results, col.count())
    )

    chunks   = results["documents"][0]
    metadatas = results["metadatas"][0]
    sources  = list(set(m["source"] for m in metadatas))

    context = "\n\n---\n\n".join(
        f"[Source: {m['source']}]\n{chunk}"
        for chunk, m in zip(chunks, metadatas)
    )

    system_prompt = """You are CyberMind, an expert cybersecurity AI assistant.
Answer the user's question using ONLY the provided context from cybersecurity documents.
If the context doesn't contain enough information, say so clearly.
Always mention which document the information came from.
Give practical, structured answers with code examples when relevant.
You can use Hinglish (Hindi+English) naturally."""

    user_prompt = f"""Context from knowledge base:
{context}

Question: {question}

Answer based on the context above:"""

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt}
        ],
        temperature=0.3,
        max_tokens=1200
    )

    return {
        "answer": response.choices[0].message.content,
        "sources": sources
    }
