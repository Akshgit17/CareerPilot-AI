import asyncio
import json
from time import perf_counter

from app.core.config import settings
from app.schemas.interview import (
    InterviewReportAIResponse,
    MockEvaluationSchema,
    StructuredResumeSchema,
)
from app.services.rag_service import retrieve_knowledge_chunks

BENCHMARK_CASES = [
    {
        "id": "EVAL-01",
        "query": "Senior Backend Engineer: Node.js event loop optimization, streams, async I/O, and Express REST APIs.",
        "expectedDocIds": ["KB-BE-01", "KB-BE-02"],
    },
    {
        "id": "EVAL-02",
        "query": "MongoDB database indexing, ESR rule, aggregation pipelines, and preventing IDOR authorization flaws.",
        "expectedDocIds": ["KB-BE-03", "KB-BE-04"],
    },
    {
        "id": "EVAL-03",
        "query": "Implement JWT authentication with HttpOnly cookies, bcrypt password hashing, and token revocation.",
        "expectedDocIds": ["KB-BE-04"],
    },
    {
        "id": "EVAL-04",
        "query": "PostgreSQL ACID transactions, MVCC isolation levels, normalization, and solving N+1 queries.",
        "expectedDocIds": ["KB-BE-05"],
    },
    {
        "id": "EVAL-05",
        "query": "High-throughput caching with Redis cache-aside, write-through, and mitigating thundering herd stampedes.",
        "expectedDocIds": ["KB-BE-06"],
    },
    {
        "id": "EVAL-06",
        "query": "Designing idempotent REST APIs with cursor pagination and Redis sliding window rate limiting.",
        "expectedDocIds": ["KB-BE-07", "KB-SD-04"],
    },
    {
        "id": "EVAL-07",
        "query": "Background job processing with BullMQ, RabbitMQ, dead-letter queues, and exponential backoff.",
        "expectedDocIds": ["KB-BE-08"],
    },
    {
        "id": "EVAL-08",
        "query": "Frontend React engineer skilled in hooks lifecycle, memoization, Vite code splitting, and accessibility.",
        "expectedDocIds": ["KB-FE-01", "KB-FE-02"],
    },
    {
        "id": "EVAL-09",
        "query": "Mitigating XSS vulnerabilities, configuring strict CORS with credentials, and validating file uploads.",
        "expectedDocIds": ["KB-FE-03"],
    },
    {
        "id": "EVAL-10",
        "query": "TypeScript API contracts paired with runtime Zod schema validation.",
        "expectedDocIds": ["KB-FE-04", "KB-AI-01"],
    },
    {
        "id": "EVAL-11",
        "query": "AI Engineer building production RAG pipelines with embeddings, vector search, and Reciprocal Rank Fusion.",
        "expectedDocIds": ["KB-SD-01", "KB-SD-02"],
    },
    {
        "id": "EVAL-12",
        "query": "Evaluating LLM retrieval Recall@k, MRR, and faithfulness/groundedness metrics.",
        "expectedDocIds": ["KB-SD-02"],
    },
    {
        "id": "EVAL-13",
        "query": "Hardening PDF generation against HTML injection and SSRF inside Docker.",
        "expectedDocIds": ["KB-SD-03", "KB-SD-05"],
    },
    {
        "id": "EVAL-14",
        "query": "Software Engineer DSA interview: sliding window, two pointers, BFS/DFS graphs, and dynamic programming.",
        "expectedDocIds": ["KB-DSA-01", "KB-DSA-02"],
    },
    {
        "id": "EVAL-15",
        "query": "Behavioral interview preparation: STAR method, ownership, conflict resolution, and postmortems.",
        "expectedDocIds": ["KB-BEH-01", "KB-BEH-02"],
    },
]


async def run_rag_evaluation() -> dict:
    recall_3 = 0
    recall_5 = 0
    mrr_sum = 0.0
    latencies_ms: list[float] = []

    for tc in BENCHMARK_CASES:
        t0 = perf_counter()
        results = await retrieve_knowledge_chunks(tc["query"], top_k=5)
        latencies_ms.append((perf_counter() - t0) * 1000.0)

        retrieved_ids = [r["docId"] for r in results]
        top3 = retrieved_ids[:3]

        if any(eid in top3 for eid in tc["expectedDocIds"]):
            recall_3 += 1
        if any(eid in retrieved_ids for eid in tc["expectedDocIds"]):
            recall_5 += 1

        for idx, doc_id in enumerate(retrieved_ids):
            if doc_id in tc["expectedDocIds"]:
                mrr_sum += 1.0 / (idx + 1)
                break

    schema_checks = []
    try:
        InterviewReportAIResponse.model_validate(
            {
                "matchScore": 84,
                "technicalQuestions": [{"question": "Q", "intention": "I", "answer": "A", "sourceIds": ["KB-BE-01"]}],
                "behavioralQuestions": [{"question": "Q", "intention": "I", "answer": "A", "sourceIds": ["KB-BEH-01"]}],
                "skillGaps": [{"skill": "Redis", "severity": "medium"}],
                "preparationPlan": [{"day": 1, "focus": "FastAPI", "tasks": ["Task"], "sourceIds": ["KB-BE-01"]}],
                "title": "Backend Engineer",
            }
        )
        schema_checks.append(True)
    except Exception:
        schema_checks.append(False)

    try:
        StructuredResumeSchema.model_validate(
            {
                "fullName": "Test User",
                "summary": "Backend engineer.",
                "skillGroups": [{"category": "Backend", "items": ["FastAPI", "Python"]}],
                "projects": [{"name": "API", "techStack": ["FastAPI"], "bullets": ["Built REST API"]}],
            }
        )
        schema_checks.append(True)
    except Exception:
        schema_checks.append(False)

    try:
        MockEvaluationSchema.model_validate(
            {
                "score": 8,
                "feedback": "Strong answer.",
                "strengths": ["Clear"],
                "missingPoints": ["Mention latency"],
                "improvedAnswer": "Improved...",
            }
        )
        schema_checks.append(True)
    except Exception:
        schema_checks.append(False)

    total = len(BENCHMARK_CASES)
    return {
        "totalCases": total,
        "recallAt3": round(recall_3 / total, 3),
        "recallAt5": round(recall_5 / total, 3),
        "mrr": round(mrr_sum / total, 3),
        "avgLatencyMs": round(sum(latencies_ms) / total, 2),
        "schemaPassRate": round(sum(schema_checks) / len(schema_checks), 3),
    }


if __name__ == "__main__":
    settings.use_local_embeddings = True
    summary = asyncio.run(run_rag_evaluation())
    print("=== CareerPilot-Ai FastAPI RAG Evaluation Summary ===")
    print(json.dumps(summary, indent=2))
