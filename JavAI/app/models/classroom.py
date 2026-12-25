from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.db.database import Base


# Πίνακας τάξεων
class Classroom(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    professor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    max_students = Column(Integer, nullable=False, default=25)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    professor = relationship("User", foreign_keys=[professor_id], back_populates="taught_class")
    students = relationship("User", foreign_keys="User.class_id", back_populates="classroom")
    class_topics = relationship("ClassTopic", back_populates="classroom", cascade="all, delete-orphan")
    class_exercises = relationship("ClassExercise", back_populates="classroom", cascade="all, delete-orphan")


# Τα ξεχωριστά topics κάθε τάξης
class ClassTopic(Base):
    __tablename__ = "class_topics"
    __table_args__ = (UniqueConstraint("class_id", "topic_id", name="uq_class_topic"),)

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    description_override = Column(Text, nullable=True)

    classroom = relationship("Classroom", back_populates="class_topics")
    topic = relationship("Topic", back_populates="class_links")


# Πίνακας για τα τεστ κάθες τάξης
class ClassExercise(Base):
    __tablename__ = "class_exercises"
    __table_args__ = (UniqueConstraint("class_id", "exercise_id", name="uq_class_exercise"),)

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_id = Column(Integer, ForeignKey("exercise.id", ondelete="CASCADE"), nullable=False, index=True)
    added_at = Column(DateTime(timezone=True), server_default=func.now())

    classroom = relationship("Classroom", back_populates="class_exercises")
    exercise = relationship("Exercise", back_populates="class_links")
