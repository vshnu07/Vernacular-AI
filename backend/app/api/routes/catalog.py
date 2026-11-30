from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_optional_current_user, require_roles
from app.database.session import get_db
from app.models.entities import Classroom, ClassroomEnrollment, LearningProgress, Lesson, Quiz, QuizAttempt, StudentProfile, Subject, Topic, User
from app.schemas.learning import DashboardResponse, LessonResponse, ProfileUpdate, QuizQuestion, QuizResponse, QuizResult, QuizSubmit, SubjectResponse

router = APIRouter(tags=["learning"])


@router.get("/subjects", response_model=list[SubjectResponse])
def list_subjects(db: Session = Depends(get_db)) -> list[Subject]:
    return list(db.scalars(select(Subject).where(Subject.is_active.is_(True)).order_by(Subject.id)).all())


@router.get("/lessons", response_model=list[LessonResponse])
def list_lessons(grade: int = 3, user: User | None = Depends(get_optional_current_user), db: Session = Depends(get_db)) -> list[dict]:
    if not 1 <= grade <= 5:
        raise HTTPException(status_code=422, detail="Grade must be between 1 and 5")
    rows = db.execute(select(Lesson, Topic, Subject).join(Topic, Lesson.topic_id == Topic.id).join(Subject, Topic.subject_id == Subject.id).where(Topic.grade == grade).order_by(Subject.name, Lesson.title, Lesson.id)).all()
    lessons = []
    completed_topic_ids = set()
    if user is not None and user.role == "student":
        completed_topic_ids = set(db.scalars(select(LearningProgress.topic_id).where(LearningProgress.user_id == user.id, LearningProgress.mastery >= 0.8)).all())
    seen: set[tuple[int, int, str]] = set()
    for lesson, topic, subject in rows:
        key = (subject.id, topic.grade, lesson.title)
        if key in seen:
            continue
        seen.add(key)
        lessons.append({"id": lesson.id, "topic_id": topic.id, "subject": subject.name, "grade": topic.grade, "title": lesson.title, "content": lesson.content, "language": lesson.language, "source_label": lesson.source_label, "is_completed": topic.id in completed_topic_ids})
    return lessons


@router.get("/lessons/{lesson_id}", response_model=LessonResponse)
def get_lesson(lesson_id: int, user: User | None = Depends(get_optional_current_user), db: Session = Depends(get_db)) -> dict:
    row = db.execute(select(Lesson, Topic, Subject).join(Topic, Lesson.topic_id == Topic.id).join(Subject, Topic.subject_id == Subject.id).where(Lesson.id == lesson_id)).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    lesson, topic, subject = row
    completed = False
    if user is not None and user.role == "student":
        completed = db.scalar(select(LearningProgress.id).where(LearningProgress.user_id == user.id, LearningProgress.topic_id == topic.id, LearningProgress.mastery >= 0.8)) is not None
    return {"id": lesson.id, "topic_id": topic.id, "subject": subject.name, "grade": topic.grade, "title": lesson.title, "content": lesson.content, "language": lesson.language, "source_label": lesson.source_label, "is_completed": completed}


@router.get("/quizzes", response_model=list[QuizResponse])
def list_quizzes(db: Session = Depends(get_db)) -> list[dict]:
    quizzes = db.scalars(select(Quiz).where(Quiz.is_active.is_(True)).order_by(Quiz.id)).all()
    return [_public_quiz(quiz) for quiz in quizzes]


@router.get("/quizzes/{quiz_id}", response_model=QuizResponse)
def get_quiz(quiz_id: int, db: Session = Depends(get_db)) -> dict:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None or not quiz.is_active:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return _public_quiz(quiz)


def _public_quiz(quiz: Quiz) -> dict:
    return {"id": quiz.id, "title": quiz.title, "difficulty": quiz.difficulty, "questions": [QuizQuestion(prompt=q["prompt"], options=q["options"]).model_dump() for q in quiz.questions]}


@router.post("/quizzes/{quiz_id}/attempts", response_model=QuizResult)
def submit_quiz(quiz_id: int, payload: QuizSubmit, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> QuizResult:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None or not quiz.is_active:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if len(payload.answers) != len(quiz.questions):
        raise HTTPException(status_code=422, detail="Provide one answer for every question")
    if any(answer < 0 or answer >= len(question["options"]) for answer, question in zip(payload.answers, quiz.questions, strict=True)):
        raise HTTPException(status_code=422, detail="An answer choice is outside the available options")
    correct = sum(answer == question["correct_index"] for answer, question in zip(payload.answers, quiz.questions, strict=True))
    score = round(correct / len(quiz.questions) * 100, 1)
    db.add(QuizAttempt(user_id=user.id, quiz_id=quiz.id, answers={str(i): answer for i, answer in enumerate(payload.answers)}, score=score))
    if quiz.topic_id:
        progress = db.scalar(select(LearningProgress).where(LearningProgress.user_id == user.id, LearningProgress.topic_id == quiz.topic_id))
        if progress is None:
            progress = LearningProgress(user_id=user.id, topic_id=quiz.topic_id, mastery=score / 100, attempts=1)
            db.add(progress)
        else:
            progress.mastery = round((progress.mastery * progress.attempts + score / 100) / (progress.attempts + 1), 3)
            progress.attempts += 1
    db.commit()
    explanations = [q["explanation"] for q in quiz.questions]
    correct_answers = [answer == question["correct_index"] for answer, question in zip(payload.answers, quiz.questions, strict=True)]
    return QuizResult(score=score, correct_count=correct, total_questions=len(quiz.questions), explanations=explanations, correct_answers=correct_answers)


@router.get("/students/me/dashboard", response_model=DashboardResponse)
def student_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardResponse:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Student dashboard is for student accounts")
    progress_rows = db.execute(select(LearningProgress, Topic, Subject).join(Topic, Topic.id == LearningProgress.topic_id).join(Subject, Subject.id == Topic.subject_id).where(LearningProgress.user_id == user.id).order_by(Subject.name, Topic.title)).all()
    attempts = db.execute(select(QuizAttempt, Quiz).outerjoin(Quiz, Quiz.id == QuizAttempt.quiz_id).where(QuizAttempt.user_id == user.id).order_by(QuizAttempt.created_at.desc()).limit(5)).all()
    classroom = db.execute(select(Classroom.name, Classroom.grade).join(ClassroomEnrollment, ClassroomEnrollment.classroom_id == Classroom.id).where(ClassroomEnrollment.student_id == user.id)).first()
    progress = [row[0] for row in progress_rows]
    weak_topic_ids = {p.topic_id for p in progress if p.mastery < .7}
    weak_subjects = db.scalars(select(Subject.name).join(Topic, Topic.subject_id == Subject.id).where(Topic.id.in_(weak_topic_ids))).all() if weak_topic_ids else []
    suggestions = list(dict.fromkeys(weak_subjects)) or ["Mathematics", "Science & Environmental Studies"]
    return DashboardResponse(
        name=user.name,
        role=user.role,
        grade=profile.grade if profile else None,
        preferred_language=profile.preferred_language if profile else None,
        completed_topics=sum(p.mastery >= .8 for p in progress),
        average_mastery=round(sum(p.mastery for p in progress) / len(progress), 2) if progress else 0,
        recommended_subjects=suggestions,
        recent_attempt_scores=[attempt.score for attempt, _quiz in attempts],
        topic_progress=[{"topic_id": topic.id, "subject": subject.name, "topic": topic.title, "mastery_percentage": round(progress_item.mastery * 100), "is_completed": progress_item.mastery >= .8} for progress_item, topic, subject in progress_rows],
        recent_quizzes=[{"title": quiz.title if quiz else "Practice quiz", "score": attempt.score, "created_at": attempt.created_at} for attempt, quiz in attempts],
        classroom={"name": classroom.name, "grade": classroom.grade} if classroom else None,
        generated_at=datetime.now(timezone.utc),
    )


@router.patch("/students/me/profile")
def update_student_profile(payload: ProfileUpdate, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> dict[str, int | str]:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
    if payload.grade is not None:
        profile.grade = payload.grade
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language
    db.commit()
    return {"grade": profile.grade, "preferred_language": profile.preferred_language}


@router.post("/students/me/lessons/{lesson_id}/complete")
def mark_lesson_complete(lesson_id: int, user: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> dict[str, str | int]:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    progress = db.scalar(select(LearningProgress).where(LearningProgress.user_id == user.id, LearningProgress.topic_id == lesson.topic_id))
    if progress is None:
        db.add(LearningProgress(user_id=user.id, topic_id=lesson.topic_id, mastery=0.8, attempts=1))
    else:
        progress.mastery = max(progress.mastery, 0.8)
        progress.attempts += 1
    db.commit()
    return {"status": "saved", "lesson_id": lesson.id}


@router.get("/teacher/overview")
def teacher_overview(user: User = Depends(require_roles("teacher")), db: Session = Depends(get_db)) -> dict[str, str | int]:
    linked_students = db.scalar(
        select(func.count(ClassroomEnrollment.student_id))
        .join(Classroom, Classroom.id == ClassroomEnrollment.classroom_id)
        .where(Classroom.teacher_id == user.id)
    ) or 0
    return {"teacher": user.name, "linked_students": linked_students, "message": "Create a class and share its join code to connect students." if linked_students == 0 else f"You have {linked_students} student(s) across your classes."}


@router.get("/admin/overview")
def admin_overview(user: User = Depends(require_roles("admin"))) -> dict[str, str]:
    return {"administrator": user.name, "message": "Administrative access verified."}
