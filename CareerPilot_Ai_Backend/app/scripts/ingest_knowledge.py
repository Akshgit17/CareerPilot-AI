import asyncio
from app.services.chroma_service import ensure_knowledge_collection


async def ingest_knowledge_base() -> dict:
    _, summary = await ensure_knowledge_collection(force_reingest=True)
    return summary


if __name__ == "__main__":
    summary = asyncio.run(ingest_knowledge_base())
    print("ChromaDB knowledge base ingestion complete:", summary)
