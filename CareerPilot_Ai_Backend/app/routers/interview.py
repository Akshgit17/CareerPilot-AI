import uuid
from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import InterviewReport
from app.schemas.interview import EvaluateAnswerRequest
from app.services.ai_service import (
    evaluate_mock_answer,
    generate_interview_report,
    generate_resume_pdf,
)
from app.services.rag_service import (
    retrieve_interview_rag_context,
    retrieve_knowledge_chunks,
    retrieve_resume_chunks,
)
from app.services.resume_parser import extract_resume_text

router = APIRouter(prefix="/api/interview", tags=["interview"])
limiter = Limiter(key_func=get_remote_address)


def _serialize_report(report: InterviewReport, summary_only: bool = False) -> dict:
    base = {
        "_id": report.id,
        "user": report.user_id,
        "title": report.title,
        "matchScore": report.match_score,
        "atsBreakdown": report.ats_breakdown,
        "createdAt": report.created_at.isoformat() if report.created_at else None,
        "updatedAt": report.updated_at.isoformat() if report.updated_at else None,
    }
    if summary_only:
        return base

    return {
        **base,
        "resume": report.resume,
        "selfDescription": report.self_description,
        "jobDescription": report.job_description,
        "retrievedSources": report.retrieved_sources or [],
        "technicalQuestions": report.technical_questions or [],
        "behavioralQuestions": report.behavioral_questions or [],
        "skillGaps": report.skill_gaps or [],
        "preparationPlan": report.preparation_plan or [],
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
@limiter.limit("30/15minutes")
async def create_interview_report(
    request: Request,
    jobDescription: Annotated[str, Form()] = "",
    selfDescription: Annotated[str, Form()] = "",
    resume: UploadFile | None = File(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    jd = jobDescription.strip()
    self_desc = selfDescription.strip()

    if not jd:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target job description is required.",
        )

    if not resume and not self_desc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a resume (PDF/DOCX) or provide a self-description.",
        )

    resume_text = ""
    if resume is not None:
        resume_text = await extract_resume_text(resume)
        if not resume_text and not self_desc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract readable text from the uploaded resume.",
            )

    report_id = str(uuid.uuid4())
    rag_context = await retrieve_interview_rag_context(
        job_description=jd,
        resume_text=resume_text,
        self_description=self_desc,
        report_key=report_id,
        user_id=current_user["id"],
    )

    ai_report = await generate_interview_report(
        resume=resume_text,
        self_description=self_desc,
        job_description=jd,
        rag_context=rag_context,
    )
    if not ai_report:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI generated an invalid report format. Please try again.",
        )

    retrieved_sources = [
        {
            "docId": c["docId"],
            "chunkId": c["chunkId"],
            "title": c["title"],
            "category": c["category"],
            "score": c["score"],
            "snippet": c["content"][:200],
        }
        for c in rag_context["knowledgeChunks"]
    ] + [
        {
            "docId": r["chunkId"],
            "chunkId": r["chunkId"],
            "title": f"Candidate {r['section']}",
            "category": "candidate-resume",
            "score": r["score"],
            "snippet": r["content"][:200],
        }
        for r in rag_context["resumeChunks"]
    ]

    report = InterviewReport(
        id=report_id,
        user_id=current_user["id"],
        title=ai_report["title"],
        job_description=jd,
        resume=resume_text,
        self_description=self_desc,
        match_score=int(ai_report["matchScore"]),
        ats_breakdown=rag_context["atsBreakdown"],
        retrieved_sources=retrieved_sources,
        technical_questions=ai_report["technicalQuestions"],
        behavioral_questions=ai_report["behavioralQuestions"],
        skill_gaps=ai_report["skillGaps"],
        preparation_plan=ai_report["preparationPlan"],
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    return {
        "message": "Interview report generated successfully.",
        "interviewReport": _serialize_report(report),
    }


@router.get("/")
async def get_all_interview_reports(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(InterviewReport)
        .where(InterviewReport.user_id == current_user["id"])
        .order_by(desc(InterviewReport.created_at))
        .limit(100)
    )
    reports = result.scalars().all()
    return {
        "message": "Interview reports fetched successfully.",
        "interviewReports": [_serialize_report(r, summary_only=True) for r in reports],
    }


@router.get("/report/{interview_id}")
async def get_interview_report_by_id(
    interview_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(InterviewReport).where(
            InterviewReport.id == interview_id,
            InterviewReport.user_id == current_user["id"],
        )
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview report not found")

    return {
        "message": "Interview report fetched successfully",
        "interviewReport": _serialize_report(report),
    }


@router.post("/resume/pdf/{interview_report_id}")
@limiter.limit("30/15minutes")
async def export_resume_pdf(
    request: Request,
    interview_report_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(InterviewReport).where(
            InterviewReport.id == interview_report_id,
            InterviewReport.user_id == current_user["id"],
        )
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview report not found.")

    pdf_bytes = await generate_resume_pdf(
        resume=report.resume,
        self_description=report.self_description,
        job_description=report.job_description,
        rag_context={"atsBreakdown": report.ats_breakdown},
    )
    if not pdf_bytes:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI failed to generate structured resume data. Please try again.",
        )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=resume_{interview_report_id}.pdf"
        },
    )


@router.post("/report/{interview_id}/evaluate-answer")
@limiter.limit("30/15minutes")
async def evaluate_practice_answer(
    request: Request,
    interview_id: str,
    payload: EvaluateAnswerRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(InterviewReport).where(
            InterviewReport.id == interview_id,
            InterviewReport.user_id == current_user["id"],
        )
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview report not found.")

    attr_name = "technical_questions" if payload.section == "technical" else "behavioral_questions"
    questions = list(getattr(report, attr_name) or [])
    if payload.questionIndex >= len(questions):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in report.")

    q_item = questions[payload.questionIndex]
    knowledge_chunks = await retrieve_knowledge_chunks(
        query_text=f"{q_item['question']} {q_item['intention']}",
        top_k=3,
    )
    resume_chunks = await retrieve_resume_chunks(
        query_text=q_item["question"],
        resume_text=report.resume,
        self_description=report.self_description,
        top_k=2,
        report_key=report.id,
        user_id=current_user["id"],
    )

    evaluation = await evaluate_mock_answer(
        question=q_item["question"],
        intention=q_item["intention"],
        expected_answer=q_item.get("answer", ""),
        user_answer=payload.userAnswer.strip(),
        knowledge_chunks=knowledge_chunks,
        resume_chunks=resume_chunks,
    )
    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to evaluate answer. Please try again.",
        )

    evaluated_at = datetime.now(timezone.utc)
    evaluation_payload = {**evaluation, "evaluatedAt": evaluated_at.isoformat()}
    trimmed_answer = payload.userAnswer.strip()

    updated_question = {
        **q_item,
        "userPracticeAnswer": trimmed_answer,
        "evaluation": evaluation_payload,
    }
    questions[payload.questionIndex] = updated_question
    setattr(report, attr_name, questions)
    flag_modified(report, attr_name)
    report.updated_at = evaluated_at

    await db.commit()

    return {
        "message": "Practice answer evaluated successfully.",
        "evaluation": evaluation_payload,
        "userPracticeAnswer": trimmed_answer,
    }
