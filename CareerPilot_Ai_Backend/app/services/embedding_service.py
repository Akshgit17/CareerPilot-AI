import asyncio
import re
import numpy as np
from google import genai

from app.core.config import settings

LOCAL_DIM = 384
_ai_client: genai.Client | None = None


def get_ai_client() -> genai.Client | None:
    global _ai_client
    if not settings.google_genai_api_key:
        return None
    if _ai_client is None:
        _ai_client = genai.Client(api_key=settings.google_genai_api_key)
    return _ai_client


def normalize_vector(vec: np.ndarray) -> list[float]:
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        return vec.tolist()
    return (vec / norm).tolist()


def compute_local_embedding(text: str) -> list[float]:
    """Deterministic 384-d normalized unigram+bigram hashed vector for offline/local fallback."""
    vec = np.zeros(LOCAL_DIM, dtype=np.float64)
    cleaned = re.sub(r"[^a-z0-9.+#/]+", " ", str(text or "").lower()).strip()
    tokens = [t for t in cleaned.split() if t]
    if not tokens:
        return vec.tolist()

    def add_feature(feature: str, weight: float) -> None:
        h = 2166136261
        for ch in feature:
            h ^= ord(ch)
            h = (h * 16777619) & 0xFFFFFFFF
        idx = h % LOCAL_DIM
        sign = 1.0 if (h & 1) == 0 else -1.0
        vec[idx] += sign * weight

    for i, tok in enumerate(tokens):
        add_feature(f"u:{tok}", 1.0)
        if i + 1 < len(tokens):
            add_feature(f"b:{tok}_{tokens[i + 1]}", 0.65)

    return normalize_vector(vec)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float64)
    vb = np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def chunk_text(text: str, max_chars: int = 700, overlap_chars: int = 120) -> list[str]:
    cleaned = str(text or "").replace("\r\n", "\n").strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    length = len(cleaned)

    while start < length:
        end = min(start + max_chars, length)
        if end < length:
            last_break = max(
                cleaned.rfind("\n", start, end),
                cleaned.rfind(". ", start, end),
                cleaned.rfind(" ", start, end),
            )
            if last_break > start + int(max_chars * 0.5):
                end = last_break + 1
        part = cleaned[start:end].strip()
        if part:
            chunks.append(part)
        if end >= length:
            break
        start = max(end - overlap_chars, start + 1)

    return chunks


async def embed_text(text: str) -> tuple[list[float], str]:
    """Generates a normalized embedding via Gemini when API key is configured, else local 384-d fallback."""
    client = get_ai_client()
    if client is not None and not settings.use_local_embeddings:
        try:
            def _call_embed():
                return client.models.embed_content(
                    model=settings.gemini_embedding_model,
                    contents=str(text or "")[:8000],
                )

            response = await asyncio.to_thread(_call_embed)
            embeddings = getattr(response, "embeddings", None)
            if embeddings and len(embeddings) > 0:
                values = getattr(embeddings[0], "values", None)
                if values:
                    vec = np.asarray(values, dtype=np.float64)
                    return normalize_vector(vec), settings.gemini_embedding_model
        except Exception as exc:
            print(f"[embedding_service] Gemini embed_content failed, using local fallback: {exc}")

    return compute_local_embedding(text), "local-bow-384"
