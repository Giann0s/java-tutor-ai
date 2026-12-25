from typing import Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from starlette import status

from app.api.dependencies import db_dependency, student_dependency, professor_dependency, user_dependency, \
    assigned_professor_dependency
from app.schemas.exercise_schemas import ExerciseResponse, CreatedExercise, FullExerciseResponse, \
    ExerciseSubmission, GenerateProfessorTest, SharedExerciseResponse, ShareExercise, ExerciseResultsResponse, \
    StudentAttemptResponse
from app.services.exercise_service import generate_code_exercise, generate_mcq_exercise, get_exercises, \
    get_full_exercise, submit_exercise, generate_official_mcq_test, generate_official_code_test, \
    set_exercise_shared, get_shared_exercises, add_shared_exercise_to_class, remove_exercise_from_class, \
    get_exercise_results, get_student_attempt_details
from app.services.student_mastery_service import calculate_mastery_exercise

router = APIRouter(
    prefix="/exercise",
    tags=["exercise"]
)


@router.post("/code", status_code=status.HTTP_201_CREATED, response_model=CreatedExercise)
async def generate_exercise(db: db_dependency, student: student_dependency, topic_id: Optional[int] = None):
    try:
        generated_exercise = generate_code_exercise(db, student, topic_id)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )

    if generated_exercise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Δεν βρέθηκε topic για δημιουργία άσκησης."
        )
    return generated_exercise


@router.post("/mcq", status_code=status.HTTP_201_CREATED, response_model=CreatedExercise)
async def generate_exercise_mcq(db: db_dependency, student: student_dependency, topic_id: Optional[int] = None,
                                num_questions: int = Query(1, ge=1, le=10)):
    try:
        generated_exercise = generate_mcq_exercise(db, student, topic_id, num_questions)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    if generated_exercise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Δεν βρέθηκε topic για δημιουργία άσκησης."
        )
    return generated_exercise


@router.get("/", status_code=status.HTTP_200_OK, response_model=list[ExerciseResponse])
async def get_all_exercises(db: db_dependency, user: user_dependency):
    return get_exercises(db, user)


@router.get("/shared", status_code=status.HTTP_200_OK, response_model=list[SharedExerciseResponse])
async def get_shared_tests(db: db_dependency, professor: assigned_professor_dependency):
    return get_shared_exercises(db, professor)


@router.get("/{exercise_id}", status_code=status.HTTP_200_OK, response_model=FullExerciseResponse)
async def get_exercise_details(db: db_dependency, student: student_dependency, exercise_id: int):
    exercise_data = get_full_exercise(db, exercise_id, student)
    if not exercise_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Η άσκηση δεν βρέθηκε."
        )

    return exercise_data


@router.post("/{exercise_id}/submit", status_code=status.HTTP_200_OK)
async def submit_exercise_endpoint(
        exercise_id: int,
        submission: ExerciseSubmission,
        db: db_dependency,
        student: student_dependency,
        background_tasks: BackgroundTasks
):
    try:
        attempt = submit_exercise(db, exercise_id, student, submission)
    except RuntimeError as e:
        # Έλεγχος του σφάλματος αν το LLM δεν ανταποκρίνεται
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )

    if not attempt:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Έχετε ήδη υποβάλει αυτή την άσκηση. Δεν επιτρέπονται πολλαπλές υποβολές."
        )
    # Χρήση background tasks για να μην καθυστερεί η εμφάνιση του αποτελέσματος
    # λόγω του υπολογισμού του mastery
    background_tasks.add_task(calculate_mastery_exercise, db, attempt.id)

    results_out = []
    for answer in attempt.student_answers:
        results_out.append({
            "question_id": answer.question_id,
            "is_correct": answer.is_correct,
            "score_awarded": answer.score_awarded,
            "llm_feedback": answer.llm_feedback
        })

    return {
        "message": "Η άσκηση υποβλήθηκε επιτυχώς!",
        "total_score": attempt.total_score,
        "results": results_out
    }


@router.post("/test", status_code=status.HTTP_201_CREATED)
async def generate_official_mcq_exercise(db: db_dependency,
                                         professor: assigned_professor_dependency,
                                         exercise_request: GenerateProfessorTest):
    try:
        generated_exercise = generate_official_mcq_test(db, professor, exercise_request.keywords,
                                                        exercise_request.num_questions)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )

    if generated_exercise is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Αδυναμία δημιουργίας άσκησης."
        )

    return {
        "message": "Το επίσημο τεστ δημιουργήθηκε επιτυχώς και είναι πλέον ορατό στους φοιτητές της τάξης σας!",
        "exercise_id": generated_exercise.id
    }


@router.post("/code/test", status_code=status.HTTP_201_CREATED)
async def generate_official_code_exercise(db: db_dependency,
                                          professor: assigned_professor_dependency,
                                          exercise_request: GenerateProfessorTest):
    try:
        generated_exercise = generate_official_code_test(db, professor, exercise_request.keywords,
                                                         exercise_request.num_questions)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )

    if generated_exercise is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Αδυναμία δημιουργίας άσκησης."
        )

    return {
        "message": "Το επίσημο τεστ δημιουργήθηκε επιτυχώς και είναι πλέον ορατό στους φοιτητές της τάξης σας!",
        "exercise_id": generated_exercise.id
    }


@router.get("/professor/{exercise_id}", status_code=status.HTTP_200_OK, response_model=FullExerciseResponse)
async def get_professor_exercise_details(db: db_dependency, professor: professor_dependency, exercise_id: int):
    exercise_data = get_full_exercise(db, exercise_id, professor, is_professor=True)
    if not exercise_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Η άσκηση δεν βρέθηκε."
        )
    return exercise_data


@router.get("/professor/{exercise_id}/results", status_code=status.HTTP_200_OK,
            response_model=ExerciseResultsResponse)
async def get_exercise_results_endpoint(db: db_dependency, professor: assigned_professor_dependency,
                                        exercise_id: int):
    return get_exercise_results(db, professor, exercise_id)


@router.get("/professor/{exercise_id}/results/{student_id}", status_code=status.HTTP_200_OK,
            response_model=StudentAttemptResponse)
async def get_student_attempt_endpoint(db: db_dependency, professor: assigned_professor_dependency,
                                       exercise_id: int, student_id: int):
    return get_student_attempt_details(db, professor, exercise_id, student_id)


@router.patch("/{exercise_id}/share", status_code=status.HTTP_200_OK, response_model=ExerciseResponse)
async def share_exercise(db: db_dependency, professor: professor_dependency, exercise_id: int,
                         data: ShareExercise):
    return set_exercise_shared(db, professor, exercise_id, data.shared)


@router.post("/{exercise_id}/class", status_code=status.HTTP_204_NO_CONTENT)
async def add_exercise_to_class(db: db_dependency, professor: assigned_professor_dependency, exercise_id: int):
    add_shared_exercise_to_class(db, professor, exercise_id)


@router.delete("/{exercise_id}/class", status_code=status.HTTP_204_NO_CONTENT)
async def remove_exercise_from_my_class(db: db_dependency, professor: assigned_professor_dependency,
                                        exercise_id: int):
    remove_exercise_from_class(db, professor, exercise_id)
