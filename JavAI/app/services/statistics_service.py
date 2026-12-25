from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.classroom import Classroom
from app.models.user import StudentMastery, User
from app.services import topic_service


def get_class_overview(db: Session, classroom: Classroom):
    class_topics = topic_service.get_class_topics(db, classroom.id)
    student_ids = [r[0] for r in db.query(User.id).filter(
        User.class_id == classroom.id, User.role == "student"
    ).all()]

    averages = {}
    if student_ids and class_topics:
        rows = db.query(
            StudentMastery.topic_id,
            func.avg(StudentMastery.mastery_level).label("avg_mastery")
        ).filter(
            StudentMastery.user_id.in_(student_ids),
            StudentMastery.topic_id.in_([t["id"] for t in class_topics])
        ).group_by(StudentMastery.topic_id).all()
        averages = {row.topic_id: float(row.avg_mastery) for row in rows if row.avg_mastery is not None}

    topics_out = [{
        "topic_id": t["id"],
        "topic_name": t["name"],
        "average_mastery": averages.get(t["id"], 0.0)
    } for t in class_topics]

    return {
        "class_id": classroom.id,
        "class_name": classroom.name,
        "student_count": len(student_ids),
        "topics": topics_out
    }
