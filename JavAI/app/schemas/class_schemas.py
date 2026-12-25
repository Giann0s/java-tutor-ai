from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field


class ClassUser(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class ClassResponse(BaseModel):
    id: int
    name: str
    max_students: int
    student_count: int
    professor: Optional[ClassUser] = None
    created_at: Optional[datetime] = None


class ClassDetailResponse(ClassResponse):
    students: List[ClassUser] = []


class CreateClass(BaseModel):
    name: str = Field(min_length=2)
    max_students: Optional[int] = Field(default=None, ge=1, le=100)
    professor_id: Optional[int] = None


class UpdateClass(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2)
    max_students: Optional[int] = Field(default=None, ge=1, le=100)


class AssignProfessor(BaseModel):
    professor_id: Optional[int] = None


class AssignStudents(BaseModel):
    student_ids: List[int] = Field(min_length=1)
