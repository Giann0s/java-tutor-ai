import json
from datetime import datetime
from types import SimpleNamespace
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from starlette import status

from app.core.errors import ServiceError
from app.models.attempt import ExerciseAttempt, StudentAnswer
from app.models.classroom import ClassExercise
from app.models.exercise import Exercise, Question, Choice
from app.models.user import StudentMastery, User
from app.schemas.exercise_schemas import CreatedExercise, ExerciseSubmission
from app.services import llm_service, student_mastery_service, topic_service


def get_target_topic(db: Session, user: User, requested_topic_id: Optional[int] = None):
    allowed_topics = {t["id"]: t for t in topic_service.get_topics_for_user(db, user)}
    if not allowed_topics:
        return None

    # Αν ο φοιτητής διάλεξε topic μόνος του
    if requested_topic_id:
        topic = allowed_topics.get(requested_topic_id)
        return SimpleNamespace(**topic) if topic else None

    # Αν άφησε το LLM να διαλέξει topic
    weakest_mastery = db.query(StudentMastery).filter(
        StudentMastery.user_id == user.id,
        StudentMastery.topic_id.in_(list(allowed_topics.keys()))
    ).order_by(StudentMastery.mastery_level.asc()).first()

    if weakest_mastery:
        return SimpleNamespace(**allowed_topics[weakest_mastery.topic_id])

    # Cold start: Αν δεν έχει καθόλου σκορ επιστρέφεται το πρώτο topic της ύλης του
    return SimpleNamespace(**next(iter(allowed_topics.values())))


def generate_code_exercise(db: Session, user: User, topic_id: Optional[int] = None):
    user_id = user.id
    target_topic = get_target_topic(db, user, topic_id)

    if not target_topic:
        return None

    difficulty = student_mastery_service.get_difficulty_for_topic(db, user_id, target_topic.id)
    llm_exercise_data = llm_service.create_code_exercise(target_topic.name, target_topic.description, difficulty)

    new_exercise = Exercise(
        title=llm_exercise_data.title,
        keywords=target_topic.name,
        creator_id=user_id,
        class_id=user.class_id,
        created_at=datetime.now()
    )

    db.add(new_exercise)
    db.commit()
    db.refresh(new_exercise)

    question_content_dict = {
        "description": llm_exercise_data.description,
        "starting_code": llm_exercise_data.starting_code,
        "difficulty": llm_exercise_data.difficulty
    }

    new_question = Question(
        exercise_id=new_exercise.id,
        topic_id=target_topic.id,
        question_type="code",
        content=json.dumps(question_content_dict, ensure_ascii=False),
        correct_answer=llm_exercise_data.reference_solution,
        points=10
    )

    db.add(new_question)
    db.commit()

    safe_data = llm_exercise_data.model_dump()
    safe_data.pop("reference_solution", None)  # αφαιρούμε την ενδεικτική λύση

    return CreatedExercise(
        exercise_id=new_exercise.id,
        topic=target_topic.name,
        type="code",
        data=safe_data
    )


def generate_mcq_exercise(db: Session, user: User, topic_id: Optional[int] = None, num_questions: int = 1):
    user_id = user.id
    target_topic = get_target_topic(db, user, topic_id)

    if not target_topic:
        return None

    difficulty = student_mastery_service.get_difficulty_for_topic(db, user_id, target_topic.id)
    llm_mcq_set = llm_service.create_mcq_exercise(target_topic.name, target_topic.description, difficulty,
                                                  num_questions)

    new_exercise = Exercise(
        title=f"Multiple Choice - {target_topic.name}",
        keywords=target_topic.name,
        creator_id=user_id,
        class_id=user.class_id,
        created_at=datetime.now()
    )

    db.add(new_exercise)
    db.flush()

    safe_questions = []

    for llm_mcq_data in llm_mcq_set.questions:
        question_content_dict = {
            "text": llm_mcq_data.question_text,
            "explanation": llm_mcq_data.explanation,
            "difficulty": difficulty
        }

        new_question = Question(
            exercise_id=new_exercise.id,
            topic_id=target_topic.id,
            question_type="mcq",
            content=json.dumps(question_content_dict, ensure_ascii=False),
            correct_answer=None,
            points=5
        )

        db.add(new_question)
        db.flush()

        options_mapping = {
            "A": llm_mcq_data.option_a,
            "B": llm_mcq_data.option_b,
            "C": llm_mcq_data.option_c,
            "D": llm_mcq_data.option_d
        }

        # Ελέγχουμε δυναμικά ποιο γράμμα είναι η σωστή επιλογή
        safe_correct_option = str(llm_mcq_data.correct_option).strip().upper()

        for letter, text in options_mapping.items():
            new_choice = Choice(
                question_id=new_question.id,
                text=text,
                is_correct=(letter == safe_correct_option)
            )
            db.add(new_choice)

        safe_question = llm_mcq_data.model_dump()
        safe_question.pop("correct_option", None)
        safe_question.pop("explanation", None)
        safe_questions.append(safe_question)

    db.commit()

    return CreatedExercise(
        exercise_id=new_exercise.id,
        topic=target_topic.name,
        type="mcq",
        data={
            "difficulty": difficulty,
            "questions": safe_questions
        }
    )


def _class_exercise_ids(db: Session, class_id: int):
    return db.query(ClassExercise.exercise_id).filter(ClassExercise.class_id == class_id)


def _exercise_topic_ids(exercise: Exercise) -> set[int]:
    return {q.topic_id for q in exercise.questions if q.topic_id}


def _is_in_class(db: Session, exercise_id: int, class_id: Optional[int]) -> bool:
    if class_id is None:
        return False
    return db.query(ClassExercise.id).filter(
        ClassExercise.class_id == class_id,
        ClassExercise.exercise_id == exercise_id
    ).first() is not None


def _is_shared_eligible(exercise: Exercise, class_topic_ids: set[int]) -> bool:
    return bool(exercise.is_official and exercise.shared_with_professors) and \
        _exercise_topic_ids(exercise).issubset(class_topic_ids)


def can_access_exercise(db: Session, exercise: Exercise, user: User) -> bool:
    if exercise.creator_id == user.id:
        return True

    assigned = user.assigned_class
    if assigned is None:
        return False

    if _is_in_class(db, exercise.id, assigned.id):
        return True

    if user.role == "professor":
        return _is_shared_eligible(exercise, topic_service.get_class_topic_ids(db, assigned.id))

    return False


def get_exercises(db: Session, user: User):
    filters = [Exercise.creator_id == user.id]
    assigned = user.assigned_class
    if assigned is not None:
        filters.append(Exercise.id.in_(_class_exercise_ids(db, assigned.id)))

    exercises = db.query(Exercise).filter(or_(*filters)).order_by(Exercise.created_at.desc()).all()

    return exercises


def _serialize_question(q: Question, can_view_answers: bool, submitted_answer: Optional[str] = None) -> dict:
    content_dict = json.loads(q.content) if q.content else {}

    if not can_view_answers and "explanation" in content_dict:
        content_dict.pop("explanation", None)

    choices_out = [{
        "id": c.id,
        "text": c.text,
        "is_correct": c.is_correct if can_view_answers else None
    } for c in q.choices]

    return {
        "id": q.id,
        "question_type": q.question_type,
        "content": content_dict,
        "points": q.points,
        "correct_answer": q.correct_answer if can_view_answers else None,
        "submitted_answer": submitted_answer,
        "choices": choices_out
    }


def get_full_exercise(db: Session, exercise_id: int, user: User, is_professor: bool = False):
    user_id = user.id
    exercise = db.query(Exercise).options(
        joinedload(Exercise.questions).joinedload(Question.choices)
    ).filter(Exercise.id == exercise_id).first()

    if not exercise or not can_access_exercise(db, exercise, user):
        return None

    # Έλεγχος για το αν ο φοιτητής έχει λύσει την άσκηση
    attempt = db.query(ExerciseAttempt).filter(
        ExerciseAttempt.exercise_id == exercise_id,
        ExerciseAttempt.user_id == user_id
    ).first()

    has_solved = attempt is not None

    can_view_answers = has_solved or is_professor

    submitted_answers = {}
    if attempt:
        submitted_answers = {a.question_id: a.provided_answer for a in attempt.student_answers}

    questions_out = [
        _serialize_question(q, can_view_answers, submitted_answers.get(q.id))
        for q in exercise.questions
    ]

    return {
        "id": exercise.id,
        "title": exercise.title,
        "keywords": exercise.keywords,
        "has_solved": has_solved,
        "total_score": attempt.total_score if attempt else None,
        "is_official": bool(exercise.is_official),
        "shared_with_professors": bool(exercise.shared_with_professors),
        "is_owner": exercise.creator_id == user_id,
        "in_my_class": _is_in_class(db, exercise.id, user.assigned_class_id),
        "questions": questions_out
    }


def get_exercise_results(db: Session, professor: User, exercise_id: int) -> dict:
    classroom = professor.taught_class
    exercise = db.query(Exercise).options(joinedload(Exercise.questions)).filter(
        Exercise.id == exercise_id
    ).first()

    if not exercise or not _is_in_class(db, exercise_id, classroom.id):
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Το τεστ δεν βρέθηκε στην τάξη σας.")

    max_score = float(sum(q.points or 0 for q in exercise.questions))

    class_size = db.query(User.id).filter(
        User.role == "student",
        User.class_id == classroom.id
    ).count()

    rows = db.query(ExerciseAttempt, User).join(User, ExerciseAttempt.user_id == User.id).filter(
        ExerciseAttempt.exercise_id == exercise_id,
        User.role == "student",
        User.class_id == classroom.id
    ).order_by(User.last_name.asc(), User.first_name.asc()).all()

    results = [{
        "student_id": student.id,
        "first_name": student.first_name,
        "last_name": student.last_name,
        "email": student.email,
        "total_score": float(attempt.total_score or 0.0),
        "completed_at": attempt.completed_at,
    } for attempt, student in rows]

    scores = [r["total_score"] for r in results]

    return {
        "exercise_id": exercise.id,
        "max_score": max_score,
        "class_size": class_size,
        "submitted_count": len(results),
        "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        "highest_score": max(scores) if scores else None,
        "lowest_score": min(scores) if scores else None,
        "results": results,
    }


def get_student_attempt_details(db: Session, professor: User, exercise_id: int, student_id: int) -> dict:
    classroom = professor.taught_class
    exercise = db.query(Exercise).options(
        joinedload(Exercise.questions).joinedload(Question.choices)
    ).filter(Exercise.id == exercise_id).first()

    if not exercise or not _is_in_class(db, exercise_id, classroom.id):
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Το τεστ δεν βρέθηκε στην τάξη σας.")

    student = db.query(User).filter(
        User.id == student_id,
        User.role == "student",
        User.class_id == classroom.id
    ).first()
    if not student:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Ο φοιτητής δεν βρέθηκε στην τάξη σας.")

    attempt = db.query(ExerciseAttempt).options(joinedload(ExerciseAttempt.student_answers)).filter(
        ExerciseAttempt.exercise_id == exercise_id,
        ExerciseAttempt.user_id == student_id
    ).first()
    if not attempt:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Ο φοιτητής δεν έχει υποβάλει αυτό το τεστ.")

    answers_by_question = {a.question_id: a for a in attempt.student_answers}

    questions_out = []
    for q in exercise.questions:
        answer = answers_by_question.get(q.id)
        question_dict = _serialize_question(q, True, answer.provided_answer if answer else None)
        question_dict.update({
            "is_correct": answer.is_correct if answer else None,
            "score_awarded": answer.score_awarded if answer else None,
            "llm_feedback": answer.llm_feedback if answer else None,
        })
        questions_out.append(question_dict)

    return {
        "exercise_id": exercise.id,
        "student_id": student.id,
        "first_name": student.first_name,
        "last_name": student.last_name,
        "email": student.email,
        "total_score": float(attempt.total_score or 0.0),
        "max_score": float(sum(q.points or 0 for q in exercise.questions)),
        "completed_at": attempt.completed_at,
        "questions": questions_out,
    }


def submit_exercise(db: Session, exercise_id: int, user: User, submission: ExerciseSubmission):
    user_id = user.id
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise or not can_access_exercise(db, exercise, user):
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Η άσκηση δεν βρέθηκε.")

    existing_attempt = db.query(ExerciseAttempt).filter(
        ExerciseAttempt.exercise_id == exercise_id,
        ExerciseAttempt.user_id == user_id
    ).first()

    if existing_attempt:
        return False

    new_attempt = ExerciseAttempt(
        user_id=user_id,
        exercise_id=exercise_id,
        status="completed",
        completed_at=datetime.now(),
        total_score=0.0
    )
    db.add(new_attempt)
    db.flush()  # Απαραίτητο για να πάρουμε το νέο new_attempt.id

    total_earned_score = 0.0

    for ans in submission.answers:
        question = db.query(Question).filter(
            Question.id == ans.question_id,
            Question.exercise_id == exercise_id
        ).first()

        if not question:
            continue

        is_correct = False
        score_awarded = 0.0
        llm_feedback = None

        if question.question_type == "mcq":
            selected_choice = db.query(Choice).filter(Choice.id == int(ans.provided_answer)).first()

            if selected_choice and selected_choice.is_correct:
                is_correct = True
                score_awarded = float(question.points)
                llm_feedback = "Σωστή απάντηση!"
            else:
                llm_feedback = "Λάθος επιλογή."

        elif question.question_type == "code":
            code_grading = llm_service.grade_code_exercise(question.content, ans.provided_answer, question.points)
            is_correct = code_grading.is_correct
            score_awarded = code_grading.score_awarded
            llm_feedback = code_grading.llm_feedback

        student_answer = StudentAnswer(
            attempt_id=new_attempt.id,
            question_id=question.id,
            provided_answer=ans.provided_answer,
            is_correct=is_correct,
            llm_feedback=llm_feedback,
            score_awarded=score_awarded
        )
        db.add(student_answer)
        total_earned_score += score_awarded

    new_attempt.total_score = total_earned_score
    db.commit()
    db.refresh(new_attempt)

    return new_attempt


def _create_class_test(db: Session, professor: User, title: str, keywords: str) -> Exercise:
    classroom = professor.taught_class
    new_exercise = Exercise(
        title=title,
        keywords=keywords,
        creator_id=professor.id,
        class_id=classroom.id,
        created_at=datetime.now(),
        is_official=True
    )
    db.add(new_exercise)
    db.flush()
    db.add(ClassExercise(class_id=classroom.id, exercise_id=new_exercise.id))
    return new_exercise


def generate_official_mcq_test(db: Session, professor: User, keywords: str, num_questions: int = 5):
    class_topics = topic_service.get_class_topics(db, professor.taught_class.id)
    if not class_topics:
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Η τάξη σας δεν έχει κεφάλαια ύλης.")
    allowed_topic_ids = {t["id"] for t in class_topics}

    llm_test_data = llm_service.create_professor_mcq_test(
        keywords=keywords,
        dynamic_topics=topic_service.topics_to_prompt(class_topics),
        num_questions=num_questions
    )

    new_exercise = _create_class_test(db, professor, llm_test_data.title, keywords)

    for q_data in llm_test_data.questions:
        question_content_dict = {
            "text": q_data.question_text,
            "explanation": q_data.explanation
        }

        new_question = Question(
            exercise_id=new_exercise.id,
            topic_id=q_data.topic_id if q_data.topic_id in allowed_topic_ids else None,
            question_type="mcq",
            content=json.dumps(question_content_dict, ensure_ascii=False),
            points=5
        )
        db.add(new_question)
        db.flush()

        options_mapping = {
            "A": q_data.option_a,
            "B": q_data.option_b,
            "C": q_data.option_c,
            "D": q_data.option_d
        }

        for letter, text in options_mapping.items():
            safe_correct_option = str(q_data.correct_option).strip().upper()
            is_this_choice_correct = (letter == safe_correct_option)
            new_choice = Choice(
                question_id=new_question.id,
                text=text,
                is_correct=is_this_choice_correct
            )
            db.add(new_choice)

    db.commit()
    db.refresh(new_exercise)

    return new_exercise


def generate_official_code_test(db: Session, professor: User, keywords: str, num_questions: int = 3):
    class_topics = topic_service.get_class_topics(db, professor.taught_class.id)
    if not class_topics:
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Η τάξη σας δεν έχει κεφάλαια ύλης.")
    allowed_topic_ids = {t["id"] for t in class_topics}

    llm_test_data = llm_service.create_professor_code_test(
        keywords=keywords,
        dynamic_topics=topic_service.topics_to_prompt(class_topics),
        num_questions=num_questions
    )

    new_exercise = _create_class_test(db, professor, llm_test_data.title, keywords)

    for q_data in llm_test_data.questions:
        question_content_dict = {
            "description": q_data.description,
            "starting_code": q_data.starting_code,
            "difficulty": q_data.difficulty
        }

        new_question = Question(
            exercise_id=new_exercise.id,
            topic_id=q_data.topic_id if q_data.topic_id in allowed_topic_ids else None,
            question_type="code",
            content=json.dumps(question_content_dict, ensure_ascii=False),
            correct_answer=q_data.reference_solution,
            points=q_data.points
        )
        db.add(new_question)

    db.commit()
    db.refresh(new_exercise)
    return new_exercise


def set_exercise_shared(db: Session, professor: User, exercise_id: int, shared: bool) -> Exercise:
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise or exercise.creator_id != professor.id:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Το τεστ δεν βρέθηκε ή δεν είστε ο δημιουργός του.")
    if not exercise.is_official:
        raise ServiceError(status.HTTP_400_BAD_REQUEST, "Μόνο τα επίσημα τεστ μπορούν να κοινοποιηθούν.")

    # Η απενεργοποίηση δεν αφαιρεί το τεστ από τάξεις που το έχουν ήδη προσθέσει
    exercise.shared_with_professors = shared
    db.commit()
    db.refresh(exercise)
    return exercise


def get_shared_exercises(db: Session, professor: User) -> list[dict]:
    classroom = professor.taught_class
    class_topic_ids = topic_service.get_class_topic_ids(db, classroom.id)
    in_class_ids = {r[0] for r in _class_exercise_ids(db, classroom.id).all()}

    candidates = db.query(Exercise).options(
        joinedload(Exercise.questions).joinedload(Question.topic),
        joinedload(Exercise.creator)
    ).filter(
        Exercise.is_official == True,
        Exercise.shared_with_professors == True,
        (Exercise.creator_id != professor.id) | (Exercise.creator_id.is_(None))
    ).order_by(Exercise.created_at.desc()).all()

    results = []
    for exercise in candidates:
        if not _is_shared_eligible(exercise, class_topic_ids):
            continue
        topic_names = sorted({q.topic.name for q in exercise.questions if q.topic})
        creator = exercise.creator
        results.append({
            "id": exercise.id,
            "title": exercise.title,
            "keywords": exercise.keywords,
            "created_at": exercise.created_at,
            "creator_name": f"{creator.first_name} {creator.last_name}".strip() if creator else "—",
            "topic_names": topic_names,
            "question_count": len(exercise.questions),
            "in_my_class": exercise.id in in_class_ids,
        })
    return results


def add_shared_exercise_to_class(db: Session, professor: User, exercise_id: int):
    classroom = professor.taught_class
    exercise = db.query(Exercise).options(joinedload(Exercise.questions)).filter(Exercise.id == exercise_id).first()
    if not exercise:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Το τεστ δεν βρέθηκε.")

    if _is_in_class(db, exercise_id, classroom.id):
        return

    is_own = exercise.creator_id == professor.id and exercise.is_official
    if not is_own and not _is_shared_eligible(exercise, topic_service.get_class_topic_ids(db, classroom.id)):
        raise ServiceError(
            status.HTTP_400_BAD_REQUEST,
            "Το τεστ δεν είναι κοινόχρηστο ή περιέχει κεφάλαια που δεν ανήκουν στην ύλη της τάξης σας."
        )

    db.add(ClassExercise(class_id=classroom.id, exercise_id=exercise_id))
    db.commit()


def remove_exercise_from_class(db: Session, professor: User, exercise_id: int):
    link = db.query(ClassExercise).filter(
        ClassExercise.class_id == professor.taught_class.id,
        ClassExercise.exercise_id == exercise_id
    ).first()
    if not link:
        raise ServiceError(status.HTTP_404_NOT_FOUND, "Το τεστ δεν υπάρχει στην τάξη σας.")
    db.delete(link)
    db.flush()

    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise and exercise.creator_id is None:
        still_linked = db.query(ClassExercise.id).filter(ClassExercise.exercise_id == exercise_id).first()
        if still_linked is None:
            db.delete(exercise)

    db.commit()
