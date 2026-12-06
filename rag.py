
from pathlib import Path
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import faiss
import numpy as np

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "data" / "documents"

# Load embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

documents = []
chunks = []
index = None
bm25 = None


def tokenize(text):
    """Convert text into lowercase tokens."""
    return text.lower().split()


def chunk_text(text, chunk_size=250, overlap=1):
    """Create chunks without breaking individual lines."""
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    result = []
    current_chunk = []
    current_length = 0

    for line in lines:
        line_length = len(line)

        if current_chunk and current_length + line_length + 1 > chunk_size:
            result.append("\n".join(current_chunk))

            current_chunk = current_chunk[-overlap:] if overlap else []
            current_length = sum(len(item) + 1 for item in current_chunk)

        current_chunk.append(line)
        current_length += line_length + 1

    if current_chunk:
        result.append("\n".join(current_chunk))

    return result


def ingest():
    """Load documents and build FAISS and BM25 indexes."""
    global documents, chunks, index, bm25

    documents = []
    chunks = []

    for file_path in DOCS_DIR.glob("*.txt"):
        text = file_path.read_text(encoding="utf-8")
        documents.append(text)

        for number, piece in enumerate(chunk_text(text)):
            chunks.append({
                "id": f"{file_path.stem}_{number}",
                "source": file_path.name,
                "text": piece
            })

    if not chunks:
        raise ValueError("No text documents found in data/documents.")

    texts = [item["text"] for item in chunks]

    # Create FAISS semantic search index
    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    # Create BM25 keyword search index
    tokenized_corpus = [tokenize(text) for text in texts]
    bm25 = BM25Okapi(tokenized_corpus)

    print(f"Successfully indexed {len(chunks)} chunks.")
    print("FAISS semantic index created.")
    print("BM25 keyword index created.")

    return chunks


def retrieve(query, k=3):
    """Retrieve results using hybrid FAISS and BM25 search."""
    if index is None or bm25 is None:
        raise RuntimeError("Run ingest() before retrieval.")

    total = len(chunks)
    candidate_k = min(max(k * 2, 5), total)

    # FAISS semantic search
    query_vector = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    _, faiss_indices = index.search(query_vector, candidate_k)

    # BM25 keyword search
    query_tokens = tokenize(query)
    bm25_scores = bm25.get_scores(query_tokens)

    bm25_indices = np.argsort(bm25_scores)[::-1][:candidate_k]

    # Combine rankings using Reciprocal Rank Fusion
    hybrid_scores = {}

    for rank, idx in enumerate(faiss_indices[0], start=1):
        if idx >= 0:
            hybrid_scores[idx] = hybrid_scores.get(idx, 0) + 0.5 / rank

    for rank, idx in enumerate(bm25_indices, start=1):
        hybrid_scores[idx] = hybrid_scores.get(idx, 0) + 0.5 / rank

    ranked_results = sorted(
        hybrid_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    results = []

    for idx, score in ranked_results[:k]:
        item = chunks[idx].copy()
        item["score"] = float(score)
        results.append(item)

    return results


def answer(query):
    """Return retrieved context with source citations."""
    results = retrieve(query, k=3)

    if not results or results[0]["score"] < 0.25:
        return "Not found in the provided documents."

    context = "\n".join(item["text"] for item in results)
    citations = ", ".join(item["id"] for item in results)

    return (
        f"Relevant information:\n{context}\n\n"
        f"Sources: {citations}"
    )


if __name__ == "__main__":
    ingest()

    question = "How many casual leaves are employees eligible for?"

    print("\nQuestion:", question)
    print("\nHybrid Search Answer:", answer(question))
