"""Shared helpers: local embedding model + Chroma collection + search."""
import chromadb
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # runs locally, no API key
_model = None


def embedder():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def collection_name(chunk, overlap):
    return f"events_c{chunk}_o{overlap}"


def get_collection(chunk, overlap, create=False):
    client = chromadb.PersistentClient(path="chroma_db")
    name = collection_name(chunk, overlap)
    if create:
        try:
            client.delete_collection(name)
        except Exception:
            pass
        return client.create_collection(name, metadata={"hnsw:space": "cosine"})
    return client.get_collection(name)


def search(query, k=4, chunk=300, overlap=30):
    col = get_collection(chunk, overlap)
    emb = embedder().encode([query], normalize_embeddings=True).tolist()
    res = col.query(query_embeddings=emb, n_results=k)
    return [
        {"text": d, "source": m["source"], "distance": dist}
        for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]
