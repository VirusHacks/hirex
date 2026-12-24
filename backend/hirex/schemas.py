"""Pydantic contracts for every LLM output and for the persisted analysis."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel as _PydanticBase, Field, field_validator, model_validator

class BaseModel(_PydanticBase):
    """Lenient input normalisation for LLM output: null for a string field becomes "", null for a list becomes []."""

    @model_validator(mode="before")
    @classmethod
    def _nulls_to_defaults(cls, data):
        if isinstance(data, dict):
            for name, f in cls.model_fields.items():
                if name in data and data[name] is None:
                    ann = str(f.annotation)
                    if f.annotation is str:
                        data[name] = ""
                    elif ann.startswith("list"):
                        data[name] = []
        return data


Status = Literal["demonstrated", "related", "listed_only", "not_found"]
Importance = Literal["required", "preferred"]
ReqKind = Literal["skill", "experience", "education", "domain", "other"]


# ----------------------------------------------------------------- job requirements
class Requirement(BaseModel):
    id: str = ""
    text: str
    kind: ReqKind = "skill"
    importance: Importance = "required"
    keywords: list[str] = Field(default_factory=list)


class JobProfile(BaseModel):
    role: str = ""
    seniority: str = ""
    summary: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    requirements: list[Requirement] = Field(default_factory=list)
    min_years_experience: Optional[float] = None
    domain: str = ""


# ----------------------------------------------------------------- candidate profile
class ProfileEntry(BaseModel):
    title: str = ""
    organization: str = ""
    dates: str = ""
    summary: str = ""
    technologies: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class ProfileSkill(BaseModel):
    name: str
    evidence_ids: list[str] = Field(default_factory=list)


class ProfileText(BaseModel):
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    headline: str = ""
    skills: list[ProfileSkill] = Field(default_factory=list)
    experience: list[ProfileEntry] = Field(default_factory=list)
    projects: list[ProfileEntry] = Field(default_factory=list)
    education: list[ProfileEntry] = Field(default_factory=list)
    certifications: list[ProfileText] = Field(default_factory=list)
    achievements: list[ProfileText] = Field(default_factory=list)


# ----------------------------------------------------------------- specialist outputs
class Verdict(BaseModel):
    requirement_id: str
    status: Status
    evidence_ids: list[str] = Field(default_factory=list)
    quote: str = ""
    rationale: str = ""


class VerdictList(BaseModel):
    verdicts: list[Verdict] = Field(default_factory=list)


class RelevantItem(BaseModel):
    title: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    quote: str = ""
    why_relevant: str = ""


class ExperienceAssessment(BaseModel):
    verdicts: list[Verdict] = Field(default_factory=list)
    relevant_projects: list[RelevantItem] = Field(default_factory=list)


class AchievementAssessment(BaseModel):
    achievements: list[RelevantItem] = Field(default_factory=list)


# ----------------------------------------------------------------- synthesis
class EvidencePoint(BaseModel):
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class Clarification(BaseModel):
    requirement_id: str = ""
    requirement: str = ""
    what_to_clarify: str = ""


class InterviewQuestion(BaseModel):
    question: str
    requirement_id: str = ""
    purpose: str = ""


class Synthesis(BaseModel):
    grouped_summary: str
    strengths: list[EvidencePoint] = Field(default_factory=list)
    clarifications: list[Clarification] = Field(default_factory=list)
    interview_questions: list[InterviewQuestion] = Field(default_factory=list)
    key_observations: list[str] = Field(default_factory=list)

    @field_validator("interview_questions")
    @classmethod
    def _cap(cls, v):
        return v[:8]


# ----------------------------------------------------------------- assistant
class AssistantAnswer(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)
    insufficient_information: bool = False
