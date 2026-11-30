import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.database.session import get_db
from app.models.entities import Classroom, ClassroomEnrollment, LearningProgress, QuizAttempt, StudentProfile, User
from app.schemas.learning import ClassroomCreate, ClassroomJoin, ClassroomResponse, StudentClassroomStatus

router = APIRouter(tags=["classrooms"])


@router.post("/teacher/classrooms", status_code=201)
def create_classroom(payload: ClassroomCreate, teacher: User = Depends(require_roles("teacher")), db: Session = Depends(get_db)) -> dict[str, int | str]:
    """Create a teacher-owned class and a short code students can use to join."""
    while True:
        invite_code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
        if db.scalar(select(Classroom.id).where(Classroom.invite_code == invite_code)) is None:
            break
    classroom = Classroom(teacher_id=teacher.id, name=payload.name.strip(), grade=payload.grade, invite_code=invite_code)
    db.add(classroom)
    db.commit()
    db.refresh(classroom)
    return {"id": classroom.id, "name": classroom.name, "grade": classroom.grade, "invite_code": classroom.invite_code}


@router.get("/teacher/classrooms", response_model=list[ClassroomResponse])
def teacher_classrooms(teacher: User = Depends(require_roles("teacher")), db: Session = Depends(get_db)) -> list[dict]:
    classrooms = db.scalars(select(Classroom).where(Classroom.teacher_id == teacher.id).order_by(Classroom.created_at.desc())).all()
    results = []
    for classroom in classrooms:
        enrolled = db.scalars(
            select(User)
            .join(ClassroomEnrollment, ClassroomEnrollment.student_id == User.id)
            .where(ClassroomEnrollment.classroom_id == classroom.id, User.role == "student")
            .order_by(User.name)
        ).all()
        students = []
        for student in enrolled:
            mastery_values = db.scalars(select(LearningProgress.mastery).where(LearningProgress.user_id == student.id)).all()
            latest_score = db.scalar(select(QuizAttempt.score).where(QuizAttempt.user_id == student.id).order_by(QuizAttempt.created_at.desc()).limit(1))
            students.append({
                "id": student.id,
                "name": student.name,
                "grade": classroom.grade,
                "completed_topics": sum(value >= 0.8 for value in mastery_values),
                "average_mastery": round(sum(mastery_values) * 100 / len(mastery_values)) if mastery_values else 0,
                "latest_quiz_score": latest_score,
            })
        results.append({"id": classroom.id, "name": classroom.name, "grade": classroom.grade, "invite_code": classroom.invite_code, "students": students})
    return results


@router.get("/students/me/classroom", response_model=StudentClassroomStatus | None)
def student_classroom(student: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> dict | None:
    row = db.execute(
        select(Classroom.name, Classroom.grade)
        .join(ClassroomEnrollment, ClassroomEnrollment.classroom_id == Classroom.id)
        .where(ClassroomEnrollment.student_id == student.id)
    ).first()
    return {"name": row.name, "grade": row.grade} if row else None


@router.post("/students/me/classroom", response_model=StudentClassroomStatus)
def join_classroom(payload: ClassroomJoin, student: User = Depends(require_roles("student")), db: Session = Depends(get_db)) -> StudentClassroomStatus:
    invite_code = payload.invite_code.strip().replace(" ", "").upper()
    classroom = db.scalar(select(Classroom).where(Classroom.invite_code == invite_code))
    if classroom is None:
        raise HTTPException(status_code=404, detail="That class code was not found. Check it with your teacher and try again.")
    enrollment = db.scalar(select(ClassroomEnrollment).where(ClassroomEnrollment.student_id == student.id))
    if enrollment is None:
        db.add(ClassroomEnrollment(classroom_id=classroom.id, student_id=student.id))
    else:
        enrollment.classroom_id = classroom.id
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == student.id))
    if profile is not None:
        profile.grade = classroom.grade
    db.commit()
    return StudentClassroomStatus(name=classroom.name, grade=classroom.grade)


@router.get("/admin/classrooms", response_model=list[ClassroomResponse])
def admin_classrooms(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)) -> list[dict]:
    """Give admins a read-only view of classes and their student progress."""
    classrooms = db.scalars(select(Classroom).order_by(Classroom.created_at.desc())).all()
    response = []
    for classroom in classrooms:
        students = db.scalars(
            select(User)
            .join(ClassroomEnrollment, ClassroomEnrollment.student_id == User.id)
            .where(ClassroomEnrollment.classroom_id == classroom.id, User.role == "student")
            .order_by(User.name)
        ).all()
        student_rows = []
        for student in students:
            mastery_values = db.scalars(select(LearningProgress.mastery).where(LearningProgress.user_id == student.id)).all()
            latest_score = db.scalar(select(QuizAttempt.score).where(QuizAttempt.user_id == student.id).order_by(QuizAttempt.created_at.desc()).limit(1))
            student_rows.append({"id": student.id, "name": student.name, "grade": classroom.grade, "completed_topics": sum(value >= 0.8 for value in mastery_values), "average_mastery": round(sum(mastery_values) * 100 / len(mastery_values)) if mastery_values else 0, "latest_quiz_score": latest_score})
        response.append({"id": classroom.id, "name": classroom.name, "grade": classroom.grade, "invite_code": classroom.invite_code, "students": student_rows})
    return response
