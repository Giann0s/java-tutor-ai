from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import settings
from app.core.errors import ServiceError
from app.models.classroom import Classroom, ClassTopic
from app.models.user import User, Topic
from app.schemas.class_schemas import CreateClass, UpdateClass


def _student_count(db: Session, class_id: int) -> int:
    return db.query(func.count(User.id)).filter(User.class_id == class_id, User.role == "student").scalar() or 0


def class_to_dict(db: Session, classroom: Classroom, include_students: bool = False) -> dict:
    data = {
        "id": classroom.id,
        "name": classroom.name,
        "max_students": classroom.max_students,
        "student_count": _student_count(db, classroom.id),
        "professor": classroom.professor,
        "created_at": classroom.created_at,
    }
    if include_students:
        data["students"] = db.query(User).filter(
            User.class_id == classroom.id, User.role == "student"
        ).order_by(User.last_name.asc(), User.first_name.asc()).all()
    return data


def get_class_or_404(db: Session, class_id: int) -> Classroom:
    classroom = db.query(Classroom).filter(Classroom.id == class_id).first()
    if not classroom:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Η τάξη δεν βρέθηκε.")
    return classroom


def get_all_classes(db: Session):
    return db.query(Classroom).order_by(Classroom.name.asc()).all()


def _validate_professor(db: Session, professor_id: int, current_class_id: Optional[int] = None) -> User:
    professor = db.query(User).filter(User.id == professor_id).first()
    if not professor or professor.role != "professor":
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Ο επιλεγμένος χρήστης δεν είναι καθηγητής.")

    other_class = db.query(Classroom).filter(Classroom.professor_id == professor_id).first()
    if other_class and other_class.id != current_class_id:
        raise ServiceError(
            status.HTTP_409_CONFLICT,
            f"Ο καθηγητής διδάσκει ήδη την τάξη «{other_class.name}». Κάθε καθηγητής μπορεί να έχει μόνο μία τάξη."
        )
    return professor


def _ensure_unique_name(db: Session, name: str, current_class_id: Optional[int] = None):
    existing = db.query(Classroom).filter(func.lower(Classroom.name) == name.lower()).first()
    if existing and existing.id != current_class_id:
        raise ServiceError(status.HTTP_409_CONFLICT, "Υπάρχει ήδη τάξη με αυτό το όνομα.")


def create_class(db: Session, data: CreateClass) -> Classroom:
    name = data.name.strip()
    _ensure_unique_name(db, name)

    if data.professor_id is not None:
        _validate_professor(db, data.professor_id)

    classroom = Classroom(
        name=name,
        max_students=data.max_students or settings.default_class_capacity,
        professor_id=data.professor_id
    )
    db.add(classroom)
    db.flush()

    default_topics = db.query(Topic).filter(Topic.is_default == True).all()
    for topic in default_topics:
        db.add(ClassTopic(class_id=classroom.id, topic_id=topic.id))

    db.commit()
    db.refresh(classroom)
    return classroom


def update_class(db: Session, class_id: int, data: UpdateClass) -> Classroom:
    classroom = get_class_or_404(db, class_id)

    if data.name is not None:
        name = data.name.strip()
        _ensure_unique_name(db, name, class_id)
        classroom.name = name

    if data.max_students is not None:
        current = _student_count(db, class_id)
        if data.max_students < current:
            raise ServiceError(
                status.HTTP_400_BAD_REQUEST,
                f"Η τάξη έχει ήδη {current} φοιτητές. Η χωρητικότητα δεν μπορεί να είναι μικρότερη."
            )
        classroom.max_students = data.max_students

    db.commit()
    db.refresh(classroom)
    return classroom


def delete_class(db: Session, class_id: int):
    classroom = get_class_or_404(db, class_id)
    db.query(User).filter(User.class_id == class_id).update({User.class_id: None}, synchronize_session=False)
    db.delete(classroom)
    db.commit()


def set_professor(db: Session, class_id: int, professor_id: Optional[int]) -> Classroom:
    classroom = get_class_or_404(db, class_id)
    if professor_id is not None:
        _validate_professor(db, professor_id, class_id)
    classroom.professor_id = professor_id
    db.commit()
    db.refresh(classroom)
    return classroom


def add_students(db: Session, class_id: int, student_ids: list[int]) -> Classroom:
    # Κλείδωμα της γραμμής της τάξης ώστε δύο ταυτόχρονες αναθέσεις να μην ξεπεράσουν το όριο
    classroom = db.query(Classroom).filter(Classroom.id == class_id).with_for_update().first()
    if not classroom:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Η τάξη δεν βρέθηκε.")

    unique_ids = list(dict.fromkeys(student_ids))
    students = db.query(User).filter(User.id.in_(unique_ids)).all()

    if len(students) != len(unique_ids):
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Ένας ή περισσότεροι χρήστες δεν βρέθηκαν.")

    non_students = [s for s in students if s.role != "student"]
    if non_students:
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Μόνο φοιτητές μπορούν να προστεθούν σε τάξη.")

    new_students = [s for s in students if s.class_id != class_id]
    current = _student_count(db, class_id)
    if current + len(new_students) > classroom.max_students:
        free = max(classroom.max_students - current, 0)
        raise ServiceError(
            status.HTTP_409_CONFLICT,
            f"Η τάξη «{classroom.name}» έχει {free} ελεύθερες θέσεις (μέγιστο {classroom.max_students} φοιτητές)."
        )

    for student in new_students:
        student.class_id = class_id

    db.commit()
    db.refresh(classroom)
    return classroom


def remove_student(db: Session, class_id: int, student_id: int) -> Classroom:
    classroom = get_class_or_404(db, class_id)
    student = db.query(User).filter(
        User.id == student_id, User.class_id == class_id, User.role == "student"
    ).first()
    if not student:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Ο φοιτητής δεν ανήκει σε αυτή την τάξη.")

    student.class_id = None
    db.commit()
    db.refresh(classroom)
    return classroom
