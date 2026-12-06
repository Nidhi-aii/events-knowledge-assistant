"""Read docs/*.txt -> chunk -> embed -> store in Chroma.
Usage: python ingest.py
Chunk size is in WORDS. These sample docs are short, so each becomes one chunk."""
import argparse
import pathlib
from common import embedder, get_collection


def chunk_words(text, size, overlap):
    words = text.split()
    step = max(size - overlap, 1)
    for start in range(0, len(words), step):
        piece = words[start:start + size]
        if len(piece) >= 10:
            yield " ".join(piece)
        if start + size >= len(words):
            break


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", type=int, default=300)
    ap.add_argument("--overlap", type=int, default=30)
    ap.add_argument("--docs", default="docs")
    a = ap.parse_args()

    ids, texts, metas = [], [], []
    for path in sorted(pathlib.Path(a.docs).glob("*.txt")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for j, ch in enumerate(chunk_words(text, a.chunk, a.overlap)):
            ids.append(f"{path.name}-{j}")
            texts.append(ch)
            metas.append({"source": path.name})
    print(f"{len(texts)} chunks from {len(set(m['source'] for m in metas))} documents")

    col = get_collection(a.chunk, a.overlap, create=True)
    emb = embedder().encode(texts, normalize_embeddings=True).tolist()
    col.add(ids=ids, documents=texts, metadatas=metas, embeddings=emb)
    print("indexed ->", f"events_c{a.chunk}_o{a.overlap}")


if __name__ == "__main__":
    main()
