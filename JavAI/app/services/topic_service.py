from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette import status

from app.core.errors import ServiceError
from app.models.classroom import ClassTopic, Classroom
from app.models.exercise import Question
from app.models.user import Topic, User
from app.schemas.topic_schemas import CreateTopic, UpdateTopic


def _topic_view(topic: Topic, description_override: Optional[str] = None) -> dict:
    return {
        "id": topic.id,
        "name": topic.name,
        "description": description_override or topic.description or "",
        "is_default": bool(topic.is_default),
    }


def get_default_topics(db: Session) -> list[dict]:
    topics = db.query(Topic).filter(Topic.is_default == True).order_by(Topic.id.asc()).all()
    return [_topic_view(t) for t in topics]


def get_class_topics(db: Session, class_id: int) -> list[dict]:
    rows = db.query(Topic, ClassTopic.description_override).join(
        ClassTopic, ClassTopic.topic_id == Topic.id
    ).filter(ClassTopic.class_id == class_id).order_by(Topic.id.asc()).all()
    return [_topic_view(topic, override) for topic, override in rows]


def get_topics_for_user(db: Session, user: User) -> list[dict]:
    assigned = user.assigned_class
    if assigned is not None:
        return get_class_topics(db, assigned.id)
    return get_default_topics(db)


def get_class_topic_ids(db: Session, class_id: int) -> set[int]:
    rows = db.query(ClassTopic.topic_id).filter(ClassTopic.class_id == class_id).all()
    return {r[0] for r in rows}


def topics_to_prompt(topics: list[dict]) -> str:
    return "".join([f"{t['id']}: {t['name']} ({t['description']})\n" for t in topics])


def create_topic(db: Session, classroom: Classroom, professor: User, new_topic: CreateTopic) -> dict:
    name = new_topic.name.strip()
    description = new_topic.description.strip()

    already_in_class = db.query(Topic).join(ClassTopic, ClassTopic.topic_id == Topic.id).filter(
        ClassTopic.class_id == classroom.id,
        func.lower(Topic.name) == name.lower()
    ).first()
    if already_in_class:
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Το συγκεκριμένο topic υπάρχει ήδη στην τάξη σας.")

    # Αν υπάρχει default topic με το ίδιο όνομα το επαναχρησιμοποιούμε
    topic = db.query(Topic).filter(
        Topic.is_default == True,
        func.lower(Topic.name) == name.lower()
    ).first()

    override = None
    if topic:
        if (topic.description or "").strip() != description:
            override = description
    else:
        topic = Topic(name=name, description=description, is_default=False, created_by=professor.id)
        db.add(topic)
        db.flush()

    db.add(ClassTopic(class_id=classroom.id, topic_id=topic.id, description_override=override))
    db.commit()
    db.refresh(topic)
    return _topic_view(topic, override)


def update_topic(db: Session, classroom: Classroom, topic_id: int, updated_data: UpdateTopic) -> Optional[dict]:
    link = db.query(ClassTopic).filter(
        ClassTopic.class_id == classroom.id,
        ClassTopic.topic_id == topic_id
    ).first()
    if not link:
        return None

    topic = link.topic
    description = updated_data.description  # ήδη stripped από το schema, None = δεν αλλάζει
    new_name = updated_data.name

    if topic.is_default:
        if new_name is not None and new_name != topic.name:
            raise ServiceError(status.HTTP_403_FORBIDDEN,
                               "Δεν επιτρέπεται η αλλαγή ονόματος σε προεπιλεγμένο topic.")
        if description is not None:
            link.description_override = None if description == (topic.description or "").strip() else description
    else:
        if new_name is not None and new_name.lower() != topic.name.lower():
            duplicate_in_class = db.query(Topic.id).join(ClassTopic, ClassTopic.topic_id == Topic.id).filter(
                ClassTopic.class_id == classroom.id,
                Topic.id != topic.id,
                func.lower(Topic.name) == new_name.lower()
            ).first()
            if duplicate_in_class:
                raise ServiceError(status.HTTP_400_BAD_REQUEST, "Το συγκεκριμένο topic υπάρχει ήδη στην τάξη σας.")

            duplicate_default = db.query(Topic.id).filter(
                Topic.is_default == True,
                func.lower(Topic.name) == new_name.lower()
            ).first()
            if duplicate_default:
                raise ServiceError(status.HTTP_400_BAD_REQUEST,
                                   "Υπάρχει ήδη προεπιλεγμένο topic με αυτό το όνομα.")
        if new_name is not None:
            topic.name = new_name
        if description is not None:
            topic.description = description
            link.description_override = None

    db.commit()
    db.refresh(link)
    return _topic_view(link.topic, link.description_override)


def delete_topic(db: Session, classroom: Classroom, topic_id: int) -> bool:
    link = db.query(ClassTopic).filter(
        ClassTopic.class_id == classroom.id,
        ClassTopic.topic_id == topic_id
    ).first()
    if not link:
        return False

    topic = link.topic
    if topic.is_default:
        raise ServiceError(status.HTTP_403_FORBIDDEN, "Τα προεπιλεγμένα topics δεν μπορούν να διαγραφούν.")

    db.delete(link)
    db.flush()

    used_elsewhere = db.query(ClassTopic).filter(ClassTopic.topic_id == topic_id).first()
    has_questions = db.query(Question.id).filter(Question.topic_id == topic_id).first()
    if not used_elsewhere and not has_questions:
        db.delete(topic)

    db.commit()
    return True
