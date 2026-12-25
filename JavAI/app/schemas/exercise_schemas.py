from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field


class MCQGeneration(BaseModel):
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str
    explanation: str


class MCQSet(BaseModel):
    questions: List[MCQGeneration]


class CodeGeneration(BaseModel):
    title: str
    description: str
    starting_code: Optional[str]
    reference_solution: str
    difficulty: str


class CreatedExercise(BaseModel):
    exercise_id: int
    topic: str
    type: str
    data: dict


class ExerciseResponse(BaseModel):
    id: int
    title: str
    keywords: str
    created_at: datetime
    is_official: bool
    shared_with_professors: bool
    creator_id: Optional[int] = None
    class_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class SharedExerciseResponse(BaseModel):
    id: int
    title: str
    keywords: Optional[str] = None
    created_at: Optional[datetime] = None
    creator_name: str
    topic_names: List[str] = []
    question_count: int
    in_my_class: bool


class ShareExercise(BaseModel):
    shared: bool


class StudentTestResult(BaseModel):
    student_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    total_score: float
    completed_at: Optional[datetime] = None


class ExerciseResultsResponse(BaseModel):
    exercise_id: int
    max_score: float
    class_size: int
    submitted_count: int
    average_score: Optional[float] = None
    highest_score: Optional[float] = None
    lowest_score: Optional[float] = None
    results: List[StudentTestResult] = []


class ChoiceDetail(BaseModel):
    id: int
    text: str
    is_correct: Optional[bool] = None


class QuestionDetail(BaseModel):
    id: int
    question_type: str
    content: dict
    points: int
    correct_answer: Optional[str] = None
    submitted_answer: Optional[str] = None
    choices: List[ChoiceDetail] = []


class StudentAnswerDetail(QuestionDetail):
    is_correct: Optional[bool] = None
    score_awarded: Optional[float] = None
    llm_feedback: Optional[str] = None


class StudentAttemptResponse(BaseModel):
    exercise_id: int
    student_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    total_score: float
    max_score: float
    completed_at: Optional[datetime] = None
    questions: List[StudentAnswerDetail] = []


class FullExerciseResponse(BaseModel):
    id: int
    title: str
    keywords: Optional[str]
    has_solved: bool
    total_score: Optional[float] = None
    is_official: bool = False
    shared_with_professors: bool = False
    is_owner: bool = False
    in_my_class: bool = False
    questions: List[QuestionDetail]


class AnswerSubmission(BaseModel):
    question_id: int
    provided_answer: str


class ExerciseSubmission(BaseModel):
    answers: List[AnswerSubmission]


class LLMCodeGrading(BaseModel):
    is_correct: bool
    score_awarded: float
    llm_feedback: str


# Schemas για τα τεστ πολλαπλής που κάνει generate ο καθηγητής
class ProfessorMCQItem(BaseModel):
    topic_id: int = Field(description="Το ID του topic που ταιριάζει καλύτερα σε αυτή την ερώτηση")
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str
    explanation: str


class ProfessorMCQTest(BaseModel):
    title: str = Field(description="Ένας γενικός τίτλος για όλο το τεστ")
    questions: List[ProfessorMCQItem]


# Schemas για τα τεστ ανάπτυξης κώδικα που κάνει generate ο καθηγητής
class ProfessorCodeItem(BaseModel):
    topic_id: int = Field(description="Το ID του topic που ταιριάζει καλύτερα σε αυτό το ζητούμενο")
    description: str = Field(description="Η εκφώνηση - τι πρέπει να προγραμματίσει ο φοιτητής")
    starting_code: Optional[str] = Field(description="Βασικός σκελετός κώδικα (προαιρετικό)")
    reference_solution: str = Field(description="Η πρότυπη λύση σε Java")
    difficulty: str = Field(description="EASY, MEDIUM, ή HARD")
    points: int = Field(description="Οι πόντοι για αυτό το ερώτημα (π.χ. 10 ή 20)")


class ProfessorCodeTest(BaseModel):
    title: str = Field(description="Ο τίτλος του συνολικού διαγωνίσματος")
    questions: List[ProfessorCodeItem]


class GenerateProfessorTest(BaseModel):
    num_questions: int = Field(ge=1, le=10)
    keywords: str
