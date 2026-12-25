from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


# Πίνακας για τις ασκήσεις που κάνει generate ο καθηγητής ή ένας μαθητής
class Exercise(Base):
    __tablename__ = "exercise"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    keywords = Column(String, nullable=True)
    creator_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime)
    class_id = Column(Integer, ForeignKey("classes.id", ondelete="SET NULL"), nullable=True, index=True)
    is_official = Column(Boolean, nullable=False, default=False, server_default="false")
    shared_with_professors = Column(Boolean, nullable=False, default=False, server_default="false")

    creator = relationship("User", back_populates="exercises")
    questions = relationship("Question", back_populates="exercise", cascade="all, delete-orphan",
                             order_by="Question.id")
    exercise_attempts = relationship("ExerciseAttempt", back_populates="exercise", cascade="all, delete-orphan")
    class_links = relationship("ClassExercise", back_populates="exercise", cascade="all, delete-orphan")


# Πίνακας για τις ερωτήσεις/ζητούμενα μιας άσκησης
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    exercise_id = Column(Integer, ForeignKey("exercise.id"), nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.id"))
    question_type = Column(String)  # Είδος ερώτησης (πολλαπλής, συγγραφή κώδικα)
    content = Column(Text)
    correct_answer = Column(Text, nullable=True)  # Ενδεικτική σωστή απάντηση (για ασκήσεις ανάπτυξης κώδικα)
    points = Column(Integer)

    exercise = relationship("Exercise", back_populates="questions")
    topic = relationship("Topic", back_populates="questions")
    choices = relationship("Choice", back_populates="question", cascade="all, delete-orphan",
                           order_by="Choice.id")
    student_answers = relationship("StudentAnswer", back_populates="question", cascade="all, delete-orphan")


# Πίνακας για τις επιλογές που δίνονται ως πιθανές απαντήσεις
# (αν η άσκηση είναι πολλαπλής επιλογής)
class Choice(Base):
    __tablename__ = "choices"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"))
    text = Column(String)
    is_correct = Column(Boolean)

    question = relationship("Question", back_populates="choices")
