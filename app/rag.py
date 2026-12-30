"""Vector retrieval over scheme guidelines (ChromaDB + MiniLM embeddings).

Embeddings are generated with the same SentenceTransformer instance used by
the matching engine and passed explicitly, so Chroma never downloads or runs
its own embedding function at query time.
"""
from __future__ import annotations

import os
import threading

from database import get_conn

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "..", "vectorstore", "chroma_db")
COLLECTION_NAME = "scheme_guidelines"

_client = None
_collection = None
_lock = threading.Lock()
_rag_failed = False


def _get_collection():
    global _client, _collection, _rag_failed
    if _collection is not None:
        return _collection
    if _rag_failed:
        return None
    with _lock:
        if _collection is None and not _rag_failed:
            try:
                import chromadb
                from chromadb.config import Settings

                _client = chromadb.PersistentClient(
                    path=CHROMA_PATH,
                    settings=Settings(anonymized_telemetry=False, allow_reset=False),
                )
                _collection = _client.get_or_create_collection(
                    name=COLLECTION_NAME,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception as exc:  # pragma: no cover - environment dependent
                print(f"[rag] Vector store unavailable ({exc}); falling back to SQLite context.")
                _rag_failed = True
    return _collection


def _embed(texts):
    from matching import encode_texts

    vectors = encode_texts(texts)
    if vectors is None:
        return None
    return vectors.tolist()


def index_all_schemes():
    """Upsert every active scheme into ChromaDB. Returns number indexed."""
    collection = _get_collection()
    if collection is None:
        return 0

    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, name, description, provider, level, deadline, "
            "min_percentage, max_income, eligible_states, eligible_categories, "
            "eligible_genders, course_streams, source_url "
            "FROM schemes WHERE is_active = 1 ORDER BY id"
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return 0

    documents, metadatas, ids = [], [], []
    for row in rows:
        details = (
            f"{row['name']} by {row['provider']}. {row['description'] or ''} "
            f"Level: {row['level']}. Deadline: {row['deadline'] or 'Not specified'}. "
            f"Minimum percentage: {row['min_percentage']}%. "
            f"Maximum family income: {row['max_income']}. "
            f"Eligible states: {row['eligible_states']}. "
            f"Eligible categories: {row['eligible_categories']}. "
            f"Eligible genders: {row['eligible_genders']}. "
            f"Course streams: {row['course_streams']}. "
            f"Official link: {row['source_url'] or 'Not provided'}."
        )
        documents.append(details)
        metadatas.append({"scheme_id": int(row["id"]), "name": row["name"]})
        ids.append(f"scheme_{row['id']}")

    embeddings = _embed(documents)
    if embeddings is None:
        return 0

    collection.upsert(
        documents=documents,
        metadatas=metadatas,
        ids=ids,
        embeddings=embeddings,
    )
    return len(documents)


def _ensure_indexed(collection):
    try:
        if collection.count() == 0:
            index_all_schemes()
    except Exception:
        pass


def search_scheme_text(scheme_id, query, top_k=5):
    """Return relevant context chunks for one scheme. Never raises."""
    try:
        collection = _get_collection()
        if collection is None:
            return []
        _ensure_indexed(collection)
        vectors = _embed([query])
        if vectors is None:
            return []
        results = collection.query(
            query_embeddings=vectors,
            n_results=top_k,
            where={"scheme_id": int(scheme_id)},
            include=["documents", "metadatas", "distances"],
        )
        docs = results.get("documents") or [[]]
        return docs[0] if docs and docs[0] else []
    except Exception as exc:  # pragma: no cover
        print(f"[rag] search failed: {exc}")
        return []


if __name__ == "__main__":
    print("Indexed", index_all_schemes(), "schemes.")
