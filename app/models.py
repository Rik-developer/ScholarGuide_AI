import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StudentProfile(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=254)
    academic_level: str = "UG"
    percentage: float = Field(ge=0, le=100)
    annual_income: int = Field(ge=0, le=1_000_000_000)
    category: str
    domicile_state: str
    gender: str
    course_stream: str

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Enter a valid email address")
        return value

    @field_validator("name", "academic_level", "category", "domicile_state", "gender", "course_stream")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be empty")
        return value.strip()


class SchemeMatch(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    name: str
    provider: str
    level: str
    deadline: str
    description: str
    source_url: Optional[str] = None
    score: float
    fit_reasons: List[str]
    # richer insight fields (optional for backwards compatibility)
    semantic_score: Optional[float] = None
    days_left: Optional[int] = None
    deadline_status: Optional[str] = None
    min_percentage: Optional[float] = None
    max_income: Optional[int] = None
    eligible_states: Optional[str] = None
    eligible_categories: Optional[str] = None
    eligible_genders: Optional[str] = None
    course_streams: Optional[str] = None
    checks: Optional[List[Dict[str, Any]]] = None


class MatchResponse(BaseModel):
    student_email: str
    total_eligible: int
    matches: List[SchemeMatch]
    total_schemes: Optional[int] = None
    total_active: Optional[int] = None
    urgent: Optional[int] = None
    expired: Optional[int] = None


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    scheme_id: int
    question: str = Field(min_length=1, max_length=2000)
    student_profile: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[str]
    ai_generated: bool = False


class EligibilityRequest(BaseModel):
    scheme_id: int
    profile: StudentProfile


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    student_email: str
    scheme_id: int
    status: str = "shortlisted"
    notes: str = ""


class ApplicationUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: Optional[str] = None
    notes: Optional[str] = None
    documents_submitted: Optional[List[str]] = None


class SchemeBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    name: str = Field(min_length=2, max_length=200)
    provider: str = "Central"
    level: str = "UG"
    min_percentage: float = Field(default=0, ge=0, le=100)
    max_income: int = Field(default=999999999, ge=0)
    eligible_states: str = "All"
    eligible_categories: str = "All"
    eligible_genders: str = "All"
    course_streams: str = "All"
    deadline: str = ""
    description: str = ""
    source_url: str = ""
    is_active: int = 1


class SchemeCreate(SchemeBase):
    pass


class SchemeUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    provider: Optional[str] = None
    level: Optional[str] = None
    min_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    max_income: Optional[int] = Field(default=None, ge=0)
    eligible_states: Optional[str] = None
    eligible_categories: Optional[str] = None
    eligible_genders: Optional[str] = None
    course_streams: Optional[str] = None
    deadline: Optional[str] = None
    description: Optional[str] = None
    source_url: Optional[str] = None
    is_active: Optional[int] = None
