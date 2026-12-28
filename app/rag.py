import os
import chromadb
from sentence_transformers import SentenceTransformer
from database import get_conn

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "..", "vectorstore", "chroma_db")
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"

_model = None
_client = None
_collection = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL_NAME)
    return _model

def _get_collection():
    global _client, _collection
    if _client is None:
        _client = chromadb.PersistentClient(path=CHROMA_PATH)
        _collection = _client.get_or_create_collection(name="scheme_guidelines")
    return _collection

def index_all_schemes():
    """Read all schemes from SQLite and index them into ChromaDB."""
    model = _get_model()
    collection = _get_collection()

    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, name, description FROM schemes WHERE is_active = 1")
    rows = c.fetchall()
    conn.close()

    documents = []
    metadatas = []
    ids = []

    for row in rows:
        scheme_id = row["id"]
        text = f"{row['name']}. {row['description']}"
        documents.append(text)
        metadatas.append({"scheme_id": scheme_id, "name": row["name"]})
        ids.append(f"scheme_{scheme_id}")

    if documents:
        embeddings = model.encode(documents).tolist()
        collection.add(documents=documents, metadatas=metadatas, ids=ids, embeddings=embeddings)
        print(f"Indexed {len(documents)} schemes into ChromaDB.")
    else:
        print("No schemes to index.")

def search_scheme_text(scheme_id, query, top_k=5):
    """Search within chunks of a specific scheme. Returns list of text chunks."""
    collection = _get_collection()
    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"scheme_id": scheme_id},
        include=["documents", "metadatas", "distances"]
    )
    docs = results.get("documents", [[]])
    return docs[0] if docs and docs[0] else []

if __name__ == "__main__":
    index_all_schemes()
