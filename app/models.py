from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class StudentProfile(BaseModel):
    name: str
    email: str
    academic_level: str = "UG"
    percentage: float
    annual_income: int
    category: str
    domicile_state: str
    gender: str
    course_stream: str

class SchemeMatch(BaseModel):
    id: int
    name: str
    provider: str
    level: str
    deadline: str
    description: str
    source_url: Optional[str] = None
    score: float
    fit_reasons: List[str]

class MatchResponse(BaseModel):
    student_email: str
    total_eligible: int
    matches: List[SchemeMatch]

class ChatRequest(BaseModel):
    scheme_id: int
    question: str
    student_profile: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[str]
