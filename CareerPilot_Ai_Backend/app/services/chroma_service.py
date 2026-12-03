import json
from pathlib import Path
import chromadb

from app.core.config import settings
from app.services.embedding_service import chunk_text, embed_text

KNOWLEDGE_PATH = Path(__file__).resolve().parent.parent / "data" / "interview_knowledge.json"
RESUME_COLLECTION_NAME = "careerpilot_resumes"

_chroma_client = None


def get_chroma_client(persist_dir: str | None = None):
    global _chroma_client
    if persist_dir is not None:
        return chromadb.PersistentClient(path=persist_dir)
    if _chroma_client is None:
        resolved = Path(settings.chroma_persist_dir)
        resolved.mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=str(resolved))
    return _chroma_client


def reset_chroma_client() -> None:
    global _chroma_client
    _chroma_client = None


def _current_target_model() -> str:
    if settings.google_genai_api_key and not settings.use_local_embeddings:
        return settings.gemini_embedding_model
    return "local-bow-384"


async def ensure_knowledge_collection(client=None, force_reingest: bool = False) -> tuple[object, dict]:
    """
    Returns the ChromaDB knowledge collection, seeding or re-indexing it if empty
    or if the configured embedding model dimension changed.
    """
    chroma = client or get_chroma_client()
    name = settings.chroma_collection_name
    collection = chroma.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )

    existing_count = collection.count()
    needs_ingest = force_reingest or existing_count == 0
    target_model = _current_target_model()

    if not needs_ingest and existing_count > 0:
        sample = collection.peek(limit=1)
        sample_meta = (sample.get("metadatas") or [{}])[0] or {}
        stored_model = sample_meta.get("embeddingModel")
        if stored_model and stored_model != target_model:
            needs_ingest = True

    if not needs_ingest:
        return collection, {"totalDocs": 0, "upserted": 0, "embeddingModel": target_model, "cached": True}

    if force_reingest or existing_count > 0:
        chroma.delete_collection(name=name)
        collection = chroma.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    docs = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    ids: list[str] = []
    documents: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict] = []
    model_used = "local-bow-384"

    for doc in docs:
        parts = chunk_text(doc["content"], max_chars=750, overlap_chars=120)
        for idx, content in enumerate(parts):
            chunk_id = f"{doc['docId']}#{idx + 1}"
            embed_input = (
                f"{doc['title']}\nCategory: {doc['category']}\n"
                f"Skills: {', '.join(doc.get('skills', []))}\n{content}"
            )
            vector, model_used = await embed_text(embed_input)

            ids.append(chunk_id)
            documents.append(content)
            embeddings.append(vector)
            metadatas.append(
                {
                    "docId": doc["docId"],
                    "chunkId": chunk_id,
                    "title": doc["title"],
                    "category": doc["category"],
                    "roleTags": ",".join(doc.get("roleTags", [])),
                    "skills": ",".join(doc.get("skills", [])),
                    "embeddingModel": model_used,
                }
            )

    if ids:
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    return collection, {
        "totalDocs": len(docs),
        "upserted": len(ids),
        "embeddingModel": model_used,
        "cached": False,
    }


async def index_resume_chunks_in_chroma(
    report_key: str,
    user_id: str,
    chunks: list[dict],
    client=None,
) -> list[dict]:
    """
    Stores candidate resume section chunks and their embeddings in ChromaDB (`careerpilot_resumes`).
    Returns the chunks enriched with their computed embedding vectors.
    """
    if not chunks:
        return []

    chroma = client or get_chroma_client()
    collection = chroma.get_or_create_collection(
        name=RESUME_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    ids: list[str] = []
    documents: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict] = []
    enriched: list[dict] = []

    for chunk in chunks:
        vector, model_used = await embed_text(chunk["content"])
        chroma_id = f"{report_key}:{chunk['chunkId']}"
        ids.append(chroma_id)
        documents.append(chunk["content"])
        embeddings.append(vector)
        metadatas.append(
            {
                "reportKey": report_key,
                "userId": user_id,
                "chunkId": chunk["chunkId"],
                "section": chunk["section"],
                "embeddingModel": model_used,
            }
        )
        enriched.append({**chunk, "embedding": vector, "embeddingModel": model_used})

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return enriched


async def query_resume_chunks_from_chroma(
    report_key: str,
    query_embedding: list[float],
    top_k: int = 4,
    client=None,
) -> list[dict]:
    chroma = client or get_chroma_client()
    collection = chroma.get_or_create_collection(
        name=RESUME_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    if collection.count() == 0:
        return []

    res = collection.query(
        query_embeddings=[query_embedding],
        n_results=max(top_k, 1),
        where={"reportKey": report_key},
        include=["documents", "metadatas", "distances"],
    )

    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]

    results = []
    for doc, meta, dist in zip(docs, metas, dists):
        results.append(
            {
                "chunkId": meta.get("chunkId", ""),
                "section": meta.get("section", "Profile"),
                "content": doc,
                "vectorScore": max(0.0, 1.0 - float(dist)),
            }
        )
    return results
