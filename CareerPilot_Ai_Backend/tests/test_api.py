import uuid
import chromadb
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.db_models import Base, InterviewReport, User
from app.services import chroma_service


@pytest.fixture
async def sqlite_session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    yield factory
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def isolated_chroma(tmp_path, monkeypatch):
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma_test"))
    monkeypatch.setattr(chroma_service, "_chroma_client", client)
    return client


async def test_health_endpoint(sqlite_session_factory):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"
    assert body["vectorStore"] == "chromadb"


async def test_register_login_get_me_and_logout_flow(sqlite_session_factory):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"username": "alex_user", "email": "alex@example.com", "password": "password123"},
        )
        assert reg.status_code == 201
        assert "token" in reg.cookies
        assert reg.json()["user"]["username"] == "alex_user"

        client.cookies.set("token", reg.cookies["token"])

        me = await client.get("/api/auth/get-me")
        assert me.status_code == 200
        assert me.json()["user"]["email"] == "alex@example.com"

        out = await client.get("/api/auth/logout")
        assert out.status_code == 200

        # Old revoked token must now be rejected
        client.cookies.set("token", reg.cookies["token"])
        me_after = await client.get("/api/auth/get-me")
        assert me_after.status_code == 401

        login = await client.post(
            "/api/auth/login",
            json={"email": "alex@example.com", "password": "password123"},
        )
        assert login.status_code == 200
        assert "token" in login.cookies


async def test_unauthenticated_interview_routes_return_401(sqlite_session_factory):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r1 = await client.get("/api/interview/")
        r2 = await client.post(f"/api/interview/resume/pdf/{uuid.uuid4()}")
    assert r1.status_code == 401
    assert r2.status_code == 401


async def test_create_report_validates_inputs_and_file_type(sqlite_session_factory):
    token = create_access_token("user-1", "alex_user")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        client.cookies.set("token", token)

        missing_jd = await client.post("/api/interview/", data={"selfDescription": "FastAPI dev"})
        assert missing_jd.status_code == 400
        assert "job description" in missing_jd.json()["message"].lower()

        missing_profile = await client.post("/api/interview/", data={"jobDescription": "Backend role"})
        assert missing_profile.status_code == 400

        bad_file = await client.post(
            "/api/interview/",
            data={"jobDescription": "Backend role"},
            files={"resume": ("notes.txt", b"hello world", "text/plain")},
        )
        assert bad_file.status_code == 400
        assert "pdf and docx" in bad_file.json()["message"].lower()


async def test_idor_protection_on_report_and_pdf_export(sqlite_session_factory):
    report_id = str(uuid.uuid4())
    owner_id = str(uuid.uuid4())
    async with sqlite_session_factory() as session:
        session.add(User(id=owner_id, username="owner", email="owner@example.com", password_hash="x"))
        session.add(
            InterviewReport(
                id=report_id,
                user_id=owner_id,
                title="Backend Engineer",
                job_description="FastAPI role",
                resume="FastAPI developer",
                self_description="",
                match_score=80,
            )
        )
        await session.commit()

    attacker_token = create_access_token(str(uuid.uuid4()), "attacker")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        client.cookies.set("token", attacker_token)
        get_res = await client.get(f"/api/interview/report/{report_id}")
        pdf_res = await client.post(f"/api/interview/resume/pdf/{report_id}")

    assert get_res.status_code == 404
    assert pdf_res.status_code == 404


async def test_full_interview_report_eval_and_pdf_with_sqlite_and_chroma(
    sqlite_session_factory, isolated_chroma, monkeypatch
):
    from app.routers import interview as interview_router

    user_id = str(uuid.uuid4())
    async with sqlite_session_factory() as session:
        session.add(User(id=user_id, username="alex_user", email="alex2@example.com", password_hash="x"))
        await session.commit()

    async def fake_generate_resume_pdf(**kwargs):
        from app.schemas.interview import StructuredResumeSchema
        from app.services.pdf_builder import build_resume_pdf

        return build_resume_pdf(
            StructuredResumeSchema(fullName="Alex Rivera", summary="FastAPI Engineer")
        )

    async def fake_evaluate_mock_answer(**kwargs):
        return {
            "score": 9,
            "feedback": "Accurate explanation of user-scoped SQL queries.",
            "strengths": ["Clear ownership check"],
            "missingPoints": ["Mention automated IDOR integration tests"],
            "improvedAnswer": "Scope every query with current_user['id'] and cover it with pytest.",
        }

    monkeypatch.setattr(interview_router, "generate_resume_pdf", fake_generate_resume_pdf)
    monkeypatch.setattr(interview_router, "evaluate_mock_answer", fake_evaluate_mock_answer)
    settings.use_local_embeddings = True

    token = create_access_token(user_id, "alex_user")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        client.cookies.set("token", token)

        create_res = await client.post(
            "/api/interview/",
            data={
                "jobDescription": "Python FastAPI Backend Engineer with SQLite, ChromaDB, and Docker.",
                "selfDescription": "Built Python FastAPI APIs using SQLite, ChromaDB, and Docker.",
            },
        )
        assert create_res.status_code == 201
        report = create_res.json()["interviewReport"]
        report_id = report["_id"]
        assert report["matchScore"] > 0
        assert len(report["technicalQuestions"]) > 0

        list_res = await client.get("/api/interview/")
        assert list_res.status_code == 200
        assert len(list_res.json()["interviewReports"]) == 1

        pdf_res = await client.post(f"/api/interview/resume/pdf/{report_id}")
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")

        eval_res = await client.post(
            f"/api/interview/report/{report_id}/evaluate-answer",
            json={
                "section": "technical",
                "questionIndex": 0,
                "userAnswer": "I enforce user ownership checks on every SQL query using the JWT user ID.",
            },
        )
        assert eval_res.status_code == 200
        assert eval_res.json()["evaluation"]["score"] == 9
