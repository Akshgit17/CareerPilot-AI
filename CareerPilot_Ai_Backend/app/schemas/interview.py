from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class CitationOut(BaseModel):
    sourceId: str
    title: str
    category: str = "knowledge"
    snippet: str = ""


class MockEvaluationSchema(BaseModel):
    score: int = Field(..., ge=1, le=10)
    feedback: str
    strengths: list[str] = Field(default_factory=list)
    missingPoints: list[str] = Field(default_factory=list)
    improvedAnswer: str


class MockEvaluationOut(MockEvaluationSchema):
    evaluatedAt: datetime | None = None


class RawQuestionAI(BaseModel):
    question: str
    intention: str
    answer: str = ""
    sourceIds: list[str] = Field(default_factory=list)


class RawPreparationDayAI(BaseModel):
    day: int
    focus: str
    tasks: list[str]
    sourceIds: list[str] = Field(default_factory=list)


class SkillGapSchema(BaseModel):
    skill: str
    severity: Literal["low", "medium", "high"]


class InterviewReportAIResponse(BaseModel):
    matchScore: float = Field(..., ge=0, le=100)
    technicalQuestions: list[RawQuestionAI]
    behavioralQuestions: list[RawQuestionAI]
    skillGaps: list[SkillGapSchema]
    preparationPlan: list[RawPreparationDayAI]
    title: str


class ContactSchema(BaseModel):
    email: str = ""
    phone: str = ""
    location: str = ""
    github: str = ""
    linkedin: str = ""
    portfolio: str = ""


class SkillGroupSchema(BaseModel):
    category: str
    items: list[str] = Field(default_factory=list)


class ExperienceSchema(BaseModel):
    role: str
    company: str
    duration: str = ""
    bullets: list[str] = Field(default_factory=list)


class ProjectSchema(BaseModel):
    name: str
    duration: str = ""
    techStack: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class EducationSchema(BaseModel):
    degree: str
    institution: str
    duration: str = ""
    score: str = ""


class StructuredResumeSchema(BaseModel):
    fullName: str = Field(..., min_length=1)
    headline: str = ""
    contact: ContactSchema = Field(default_factory=ContactSchema)
    summary: str = ""
    skillGroups: list[SkillGroupSchema] = Field(default_factory=list)
    experience: list[ExperienceSchema] = Field(default_factory=list)
    projects: list[ProjectSchema] = Field(default_factory=list)
    education: list[EducationSchema] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class EvaluateAnswerRequest(BaseModel):
    section: Literal["technical", "behavioral"]
    questionIndex: int = Field(..., ge=0)
    userAnswer: str = Field(..., min_length=10, max_length=5000)
