import io
import chromadb
import docx
from fastapi import UploadFile

from app.core.config import settings
from app.schemas.interview import (
    ContactSchema,
    ProjectSchema,
    SkillGroupSchema,
    StructuredResumeSchema,
)
from app.scripts.eval_rag import run_rag_evaluation
from app.services import chroma_service
from app.services.embedding_service import (
    chunk_text,
    compute_local_embedding,
    cosine_similarity,
)
from app.services.pdf_builder import build_resume_pdf
from app.services.rag_service import (
    chunk_resume_sections,
    compute_hybrid_ats_score,
    extract_skills,
    retrieve_knowledge_chunks,
    retrieve_resume_chunks,
)
from app.services.resume_parser import extract_resume_text


def test_chunk_text_splits_with_overlap():
    text = " ".join(["token"] * 300)
    chunks = chunk_text(text, max_chars=200, overlap_chars=40)
    assert len(chunks) > 3
    assert all(len(c) <= 200 for c in chunks)


def test_extract_skills_canonicalizes_aliases():
    skills = extract_skills(
        "Built REST APIs using FastAPI, SQLite, ChromaDB, ReactJS, Postgres, and C++."
    )
    assert "fastapi" in skills
    assert "sqlite" in skills
    assert "chromadb" in skills
    assert "react" in skills
    assert "postgresql" in skills
    assert "c++" in skills


def test_chunk_resume_sections_extracts_headings():
    resume = """
Summary
Python and FastAPI developer focused on scalable RAG systems.

Experience
Software Intern at Acme Corp building REST APIs.

Projects
CareerPilot AI built with FastAPI, React, SQLite, and ChromaDB.
"""
    chunks = chunk_resume_sections(resume, "Strong focus on system design.")
    assert len(chunks) >= 3
    assert chunks[0]["section"] == "Summary"
    assert any(c["section"] == "Projects" for c in chunks)
    assert any(c["section"] == "Self Description" for c in chunks)


async def test_compute_hybrid_ats_score_ranks_strong_over_weak():
    settings.use_local_embeddings = True
    jd = "Looking for a Python FastAPI Backend Engineer with SQLite, ChromaDB, and Docker."
    strong = "Built production FastAPI services with Python, SQLite, ChromaDB, Docker, and REST APIs."
    weak = "Graphic designer skilled in Photoshop and typography."

    strong_res = await compute_hybrid_ats_score(jd, strong)
    weak_res = await compute_hybrid_ats_score(jd, weak)

    assert strong_res["matchScore"] > weak_res["matchScore"]
    assert strong_res["atsBreakdown"]["keywordScore"] == 100
    assert strong_res["atsBreakdown"]["missingSkills"] == []
    assert "fastapi" in weak_res["atsBreakdown"]["missingSkills"]


async def test_chromadb_knowledge_and_resume_retrieval(tmp_path, monkeypatch):
    settings.use_local_embeddings = True
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    monkeypatch.setattr(chroma_service, "_chroma_client", client)

    results = await retrieve_knowledge_chunks(
        "Backend engineer with Node.js event loop, SQL ACID transactions, and RAG vector search",
        top_k=4,
        chroma_client=client,
    )
    assert len(results) == 4
    doc_ids = {r["docId"] for r in results}
    assert doc_ids & {"KB-BE-01", "KB-BE-05", "KB-SD-01"}

    resume_hits = await retrieve_resume_chunks(
        query_text="FastAPI and SQLite experience",
        resume_text="Experience\nBuilt FastAPI backend services backed by SQLite and ChromaDB.\nProjects\nPortfolio website.",
        top_k=2,
        report_key="rep-1",
        user_id="user-1",
        chroma_client=client,
    )
    assert len(resume_hits) >= 1
    assert resume_hits[0]["section"] == "Experience"


def test_cosine_similarity_identical_vectors():
    vec = compute_local_embedding("fastapi python sqlite chromadb rag vector search")
    assert abs(cosine_similarity(vec, vec) - 1.0) < 1e-6


def test_reportlab_pdf_builder_escapes_and_outputs_valid_pdf():
    resume = StructuredResumeSchema(
        fullName='<script>alert("xss")</script>Alex & Co',
        headline="Backend & AI Engineer",
        contact=ContactSchema(email="alex@example.com", github="github.com/alexrivera"),
        summary="Built RAG pipelines with C++ <templates> & FastAPI.",
        skillGroups=[SkillGroupSchema(category="Backend", items=["Python", "FastAPI", "SQLite"])],
        projects=[
            ProjectSchema(
                name="CareerPilot AI",
                techStack=["FastAPI", "React", "ChromaDB"],
                bullets=["Engineered hybrid RAG pipeline with Recall@5 = 1.0."],
            )
        ],
    )
    pdf_bytes = build_resume_pdf(resume)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000


async def test_extract_resume_text_supports_docx():
    doc = docx.Document()
    doc.add_paragraph("Alex Rivera - FastAPI & React Engineer")
    doc.add_paragraph("Built RAG pipelines with SQLite, ChromaDB, and Gemini.")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    upload = UploadFile(filename="resume.docx", file=buf)
    text = await extract_resume_text(upload)
    assert "FastAPI & React Engineer" in text
    assert "ChromaDB" in text


async def test_rag_eval_meets_thresholds(tmp_path, monkeypatch):
    settings.use_local_embeddings = True
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma_eval"))
    monkeypatch.setattr(chroma_service, "_chroma_client", client)
    metrics = await run_rag_evaluation()
    assert metrics["recallAt5"] >= 0.85
    assert metrics["schemaPassRate"] == 1.0
