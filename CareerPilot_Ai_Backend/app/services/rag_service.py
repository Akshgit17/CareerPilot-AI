import asyncio
import math
import re
from collections import Counter

from app.services.chroma_service import (
    ensure_knowledge_collection,
    index_resume_chunks_in_chroma,
    query_resume_chunks_from_chroma,
)
from app.services.embedding_service import (
    chunk_text,
    compute_local_embedding,
    cosine_similarity,
    embed_text,
)

SKILL_ALIASES: dict[str, list[str]] = {
    "javascript": ["javascript", "js", "es6", "ecmascript"],
    "typescript": ["typescript", "ts"],
    "react": ["react", "reactjs", "react.js"],
    "next.js": ["next.js", "nextjs"],
    "node.js": ["node.js", "nodejs", "node"],
    "express": ["express", "expressjs", "express.js"],
    "python": ["python", "fastapi", "django", "flask"],
    "fastapi": ["fastapi"],
    "sqlite": ["sqlite", "aiosqlite"],
    "chromadb": ["chromadb", "chroma"],
    "postgresql": ["postgresql", "postgres", "psql"],
    "mysql": ["mysql"],
    "sql": ["sql", "rdbms"],
    "redis": ["redis"],
    "docker": ["docker", "dockerfile", "containers"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "gcp": ["gcp", "google cloud"],
    "ci/cd": ["ci/cd", "github actions", "jenkins", "gitlab ci"],
    "git": ["git", "github"],
    "rest api": ["rest api", "restful", "rest"],
    "graphql": ["graphql"],
    "java": ["java", "spring boot", "spring"],
    "c++": ["c++", "cpp"],
    "dsa": ["dsa", "data structures", "algorithms"],
    "system design": ["system design", "distributed systems", "scalability", "microservices"],
    "rag": ["rag", "retrieval augmented generation", "retrieval-augmented generation", "vector search", "embeddings"],
    "llm": ["llm", "generative ai", "genai", "gemini", "openai", "langchain"],
    "html": ["html", "html5"],
    "css": ["css", "css3", "scss", "sass", "tailwind"],
    "testing": ["pytest", "jest", "vitest", "mocha", "supertest", "cypress", "playwright", "unit testing"],
    "kafka": ["kafka", "rabbitmq", "bullmq", "celery", "message queue"],
    "security": ["jwt", "oauth", "rbac", "owasp", "xss", "csrf", "authentication"],
    "linux": ["linux", "bash", "shell"],
}


def extract_skills(text: str) -> list[str]:
    normalized = f" {str(text or '').lower()} "
    found: list[str] = []
    for canonical, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            if alias == "c++":
                if re.search(r"(^|[^a-z0-9])c\+\+([^a-z0-9]|$)", normalized):
                    found.append(canonical)
                    break
            else:
                pattern = rf"(^|[^a-z0-9]){re.escape(alias)}([^a-z0-9]|$)"
                if re.search(pattern, normalized):
                    found.append(canonical)
                    break
    return found


def _tokenize(text: str) -> list[str]:
    cleaned = re.sub(r"[^a-z0-9.+#/]+", " ", str(text or "").lower()).strip()
    return [t for t in cleaned.split() if len(t) > 1]


def compute_lexical_score(query_tokens: list[str], query_skills: list[str], chunk: dict) -> float:
    doc_text = f"{chunk.get('title', '')} {chunk.get('content', '')} {' '.join(chunk.get('skills', []))}"
    doc_tokens = _tokenize(doc_text)
    if not doc_tokens or not query_tokens:
        return 0.0

    doc_freq = Counter(doc_tokens)
    unique_query = list(dict.fromkeys(query_tokens))
    overlap = 0.0
    for qt in unique_query:
        tf = doc_freq.get(qt, 0)
        if tf > 0:
            overlap += 1.0 + math.log1p(tf) * 0.5

    chunk_skills = {s.lower() for s in chunk.get("skills", [])}
    skill_boost = sum(2.0 for qs in query_skills if qs.lower() in chunk_skills)
    return (overlap / math.sqrt(len(unique_query))) + skill_boost


def chunk_resume_sections(resume_text: str, self_description: str = "") -> list[dict]:
    chunks: list[dict] = []
    text = str(resume_text or "").strip()

    if text:
        heading_re = re.compile(
            r"^(summary|objective|experience|work experience|projects|technical skills|skills|education|certifications|achievements)\b[:\s]*$",
            re.IGNORECASE,
        )
        current_section = "Profile"
        buffer: list[str] = []

        def flush_buffer() -> None:
            joined = "\n".join(buffer).strip()
            buffer.clear()
            if not joined:
                return
            for part in chunk_text(joined, max_chars=650, overlap_chars=100):
                chunks.append(
                    {
                        "chunkId": f"RESUME-{len(chunks) + 1}",
                        "section": current_section,
                        "content": part,
                    }
                )

        for line in text.splitlines():
            if heading_re.match(line.strip()):
                flush_buffer()
                current_section = line.strip().rstrip(":")
            else:
                buffer.append(line)
        flush_buffer()

    if self_description and self_description.strip():
        for part in chunk_text(self_description.strip(), max_chars=650, overlap_chars=100):
            chunks.append(
                {
                    "chunkId": f"SELF-{len(chunks) + 1}",
                    "section": "Self Description",
                    "content": part,
                }
            )

    return chunks


def _fuse_hybrid_rankings(scored_items: list[dict], top_k: int) -> list[dict]:
    k = 60
    by_vector = sorted(scored_items, key=lambda x: x["vectorScore"], reverse=True)
    by_lexical = sorted(scored_items, key=lambda x: x["lexicalScore"], reverse=True)

    rrf_map: dict[str, dict] = {}
    for sorted_list, weight in ((by_vector, 0.6), (by_lexical, 0.4)):
        for idx, entry in enumerate(sorted_list):
            cid = entry["item"]["chunkId"]
            if cid not in rrf_map:
                rrf_map[cid] = {**entry, "rrfScore": 0.0}
            rrf_map[cid]["rrfScore"] += weight * (1.0 / (k + idx + 1))

    ranked = sorted(rrf_map.values(), key=lambda x: x["rrfScore"], reverse=True)[:top_k]
    return [
        {
            "docId": entry["item"]["docId"],
            "chunkId": entry["item"]["chunkId"],
            "title": entry["item"]["title"],
            "category": entry["item"]["category"],
            "skills": entry["item"].get("skills", []),
            "content": entry["item"]["content"],
            "score": round(entry["rrfScore"], 4),
            "vectorScore": round(entry["vectorScore"], 4),
            "lexicalScore": round(entry["lexicalScore"], 4),
        }
        for entry in ranked
    ]


async def retrieve_knowledge_chunks(
    query_text: str,
    top_k: int = 6,
    categories: list[str] | None = None,
    chroma_client=None,
) -> list[dict]:
    """
    Queries ChromaDB (`careerpilot_knowledge`) for dense cosine candidates and fuses
    vector similarity with lexical/skill overlap using Reciprocal Rank Fusion (RRF).
    """
    query_skills = extract_skills(query_text)
    query_tokens = _tokenize(query_text)
    expanded_query = f"{query_text}\nKey skills: {', '.join(query_skills)}"

    collection, _ = await ensure_knowledge_collection(client=chroma_client)
    query_vec, _ = await embed_text(expanded_query)

    total_docs = collection.count()
    if total_docs == 0:
        return []

    where_filter = {"category": {"$in": categories}} if categories else None
    n_results = min(total_docs, max(top_k * 4, 24))

    res = collection.query(
        query_embeddings=[query_vec],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]

    scored: list[dict] = []
    for content, meta, dist in zip(docs, metas, dists):
        skills = [s.strip() for s in (meta.get("skills") or "").split(",") if s.strip()]
        item = {
            "docId": meta.get("docId", ""),
            "chunkId": meta.get("chunkId", ""),
            "title": meta.get("title", ""),
            "category": meta.get("category", ""),
            "skills": skills,
            "content": content,
        }
        # Chroma cosine distance = 1 - cosine_similarity
        vector_score = 1.0 - float(dist)
        lexical_score = compute_lexical_score(query_tokens, query_skills, item)
        scored.append(
            {
                "item": item,
                "vectorScore": vector_score,
                "lexicalScore": lexical_score,
            }
        )

    return _fuse_hybrid_rankings(scored, top_k)


async def retrieve_resume_chunks(
    query_text: str,
    resume_text: str,
    self_description: str = "",
    top_k: int = 4,
    report_key: str | None = None,
    user_id: str = "",
    chroma_client=None,
) -> list[dict]:
    chunks = chunk_resume_sections(resume_text, self_description)
    if not chunks:
        return []

    query_skills = extract_skills(query_text)
    query_tokens = _tokenize(query_text)
    query_vec, _ = await embed_text(query_text)

    if report_key:
        await index_resume_chunks_in_chroma(
            report_key=report_key,
            user_id=user_id,
            chunks=chunks,
            client=chroma_client,
        )
        candidates = await query_resume_chunks_from_chroma(
            report_key=report_key,
            query_embedding=query_vec,
            top_k=len(chunks),
            client=chroma_client,
        )
    else:
        candidates = []
        for chunk in chunks:
            chunk_vec, _ = await embed_text(chunk["content"])
            candidates.append(
                {
                    "chunkId": chunk["chunkId"],
                    "section": chunk["section"],
                    "content": chunk["content"],
                    "vectorScore": max(cosine_similarity(query_vec, chunk_vec), 0.0),
                }
            )

    scored: list[dict] = []
    for cand in candidates:
        lex_score = compute_lexical_score(
            query_tokens,
            query_skills,
            {
                "title": cand["section"],
                "content": cand["content"],
                "skills": extract_skills(cand["content"]),
            },
        )
        combined = 0.65 * max(cand["vectorScore"], 0.0) + 0.35 * min(lex_score / 5.0, 1.0)
        scored.append(
            {
                "chunkId": cand["chunkId"],
                "section": cand["section"],
                "content": cand["content"],
                "score": round(combined, 4),
            }
        )

    return sorted(scored, key=lambda x: x["score"], reverse=True)[:top_k]


async def compute_hybrid_ats_score(
    job_description: str,
    resume_text: str,
    self_description: str = "",
) -> dict:
    candidate_profile = f"{resume_text or ''}\n{self_description or ''}".strip()
    jd_skills = extract_skills(job_description)
    candidate_skills = set(extract_skills(candidate_profile))

    matched_skills = [s for s in jd_skills if s in candidate_skills]
    missing_skills = [s for s in jd_skills if s not in candidate_skills]

    if jd_skills:
        keyword_score = round((len(matched_skills) / len(jd_skills)) * 100)
    else:
        jd_tokens = set(_tokenize(job_description))
        cand_tokens = set(_tokenize(candidate_profile))
        hits = len(jd_tokens & cand_tokens)
        keyword_score = min(100, round((hits / len(jd_tokens)) * 140)) if jd_tokens else 50

    semantic_score = 0
    if candidate_profile:
        (jd_vec, jd_model), (cand_vec, cand_model) = await asyncio.gather(
            embed_text(job_description),
            embed_text(candidate_profile),
        )
        if jd_model == cand_model and len(jd_vec) == len(cand_vec):
            sim = cosine_similarity(jd_vec, cand_vec)
        else:
            sim = cosine_similarity(
                compute_local_embedding(job_description),
                compute_local_embedding(candidate_profile),
            )
        semantic_score = max(0, min(100, round(((sim - 0.15) / 0.63) * 100)))

    match_score = max(0, min(100, round(0.6 * keyword_score + 0.4 * semantic_score)))

    return {
        "matchScore": match_score,
        "atsBreakdown": {
            "keywordScore": keyword_score,
            "semanticScore": semantic_score,
            "matchedSkills": matched_skills,
            "missingSkills": missing_skills,
        },
    }


async def retrieve_interview_rag_context(
    job_description: str,
    resume_text: str,
    self_description: str = "",
    report_key: str | None = None,
    user_id: str = "",
    chroma_client=None,
) -> dict:
    knowledge_chunks, resume_chunks, ats_result = await asyncio.gather(
        retrieve_knowledge_chunks(job_description, top_k=6, chroma_client=chroma_client),
        retrieve_resume_chunks(
            job_description,
            resume_text,
            self_description,
            top_k=4,
            report_key=report_key,
            user_id=user_id,
            chroma_client=chroma_client,
        ),
        compute_hybrid_ats_score(job_description, resume_text, self_description),
    )
    return {
        "knowledgeChunks": knowledge_chunks,
        "resumeChunks": resume_chunks,
        **ats_result,
    }
