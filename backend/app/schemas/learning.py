from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    name: str
    name_te: str | None


class LessonResponse(BaseModel):
    id: int
    topic_id: int
    subject: str
    grade: int
    title: str
    content: str
    language: str
    source_label: str | None
    is_completed: bool = False


class QuizQuestion(BaseModel):
    prompt: str
    options: list[str]


class QuizResponse(BaseModel):
    id: int
    title: str
    difficulty: str
    questions: list[QuizQuestion]


class QuizSubmit(BaseModel):
    answers: list[int] = Field(min_length=1, max_length=30)


class QuizResult(BaseModel):
    score: float
    correct_count: int
    total_questions: int
    explanations: list[str]
    correct_answers: list[bool]


class TopicProgressResponse(BaseModel):
    topic_id: int
    subject: str
    topic: str
    mastery_percentage: int
    is_completed: bool


class RecentQuizResponse(BaseModel):
    title: str
    score: float
    created_at: datetime


class ClassroomCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    grade: int = Field(ge=1, le=5)


class ClassroomJoin(BaseModel):
    invite_code: str = Field(min_length=6, max_length=12)


class StudentClassroomStatus(BaseModel):
    name: str
    grade: int


class ClassroomStudentResponse(BaseModel):
    id: int
    name: str
    grade: int
    completed_topics: int
    average_mastery: int
    latest_quiz_score: float | None


class ClassroomResponse(BaseModel):
    id: int
    name: str
    grade: int
    invite_code: str
    students: list[ClassroomStudentResponse]


class AdminUserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminActivityResponse(BaseModel):
    agent_name: str
    action: str
    outcome: str
    duration_ms: int
    created_at: datetime


class DashboardResponse(BaseModel):
    name: str
    role: str
    grade: int | None
    preferred_language: str | None
    completed_topics: int
    average_mastery: float
    recommended_subjects: list[str]
    recent_attempt_scores: list[float]
    topic_progress: list[TopicProgressResponse]
    recent_quizzes: list[RecentQuizResponse]
    classroom: StudentClassroomStatus | None
    generated_at: datetime


class ProfileUpdate(BaseModel):
    grade: int | None = Field(default=None, ge=1, le=5)
    preferred_language: str | None = Field(default=None, pattern="^(en|te)$")


class TutorRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    language: str = Field(default="en", pattern=r"^[a-z]{2,3}$")
    use_textbook: bool = False
    conversation_id: int | None = Field(default=None, gt=0)


class TutorResponse(BaseModel):
    conversation_id: int
    reply: str
    language: str
    sources: list[dict[str, str | int]]
    agents: list[str]
    recommendation: str | None = None


class TranslationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    source_language: Literal["en", "te"]
    target_language: Literal["en", "te"]


class SpeechSynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    language: str = Field(pattern=r"^[a-z]{2,3}$")


class SpeechSynthesisResponse(BaseModel):
    audio_base64: str
    mime_type: str
    language: str
