from fastapi import APIRouter, Path
from starlette import status

from app.api.dependencies import db_dependency, admin_dependency
from app.schemas.class_schemas import ClassResponse, ClassDetailResponse, CreateClass, UpdateClass, \
    AssignProfessor, AssignStudents
from app.services import class_service

router = APIRouter(
    prefix="/classes",
    tags=["classes"]
)


@router.get("/", status_code=status.HTTP_200_OK, response_model=list[ClassResponse])
async def get_classes(db: db_dependency, admin: admin_dependency):
    return [class_service.class_to_dict(db, c) for c in class_service.get_all_classes(db)]


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=ClassDetailResponse)
async def create_class(db: db_dependency, admin: admin_dependency, data: CreateClass):
    classroom = class_service.create_class(db, data)
    return class_service.class_to_dict(db, classroom, include_students=True)


@router.get("/{class_id}", status_code=status.HTTP_200_OK, response_model=ClassDetailResponse)
async def get_class(db: db_dependency, admin: admin_dependency, class_id: int = Path(gt=0)):
    classroom = class_service.get_class_or_404(db, class_id)
    return class_service.class_to_dict(db, classroom, include_students=True)


@router.patch("/{class_id}", status_code=status.HTTP_200_OK, response_model=ClassDetailResponse)
async def update_class(db: db_dependency, admin: admin_dependency, data: UpdateClass, class_id: int = Path(gt=0)):
    classroom = class_service.update_class(db, class_id, data)
    return class_service.class_to_dict(db, classroom, include_students=True)


@router.delete("/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_class(db: db_dependency, admin: admin_dependency, class_id: int = Path(gt=0)):
    class_service.delete_class(db, class_id)


@router.put("/{class_id}/professor", status_code=status.HTTP_200_OK, response_model=ClassDetailResponse)
async def set_professor(db: db_dependency, admin: admin_dependency, data: AssignProfessor,
                        class_id: int = Path(gt=0)):
    classroom = class_service.set_professor(db, class_id, data.professor_id)
    return class_service.class_to_dict(db, classroom, include_students=True)


@router.post("/{class_id}/students", status_code=status.HTTP_200_OK, response_model=ClassDetailResponse)
async def add_students(db: db_dependency, admin: admin_dependency, data: AssignStudents,
                       class_id: int = Path(gt=0)):
    classroom = class_service.add_students(db, class_id, data.student_ids)
    return class_service.class_to_dict(db, classroom, include_students=True)


@router.delete("/{class_id}/students/{student_id}", status_code=status.HTTP_200_OK,
               response_model=ClassDetailResponse)
async def remove_student(db: db_dependency, admin: admin_dependency, class_id: int = Path(gt=0),
                         student_id: int = Path(gt=0)):
    classroom = class_service.remove_student(db, class_id, student_id)
    return class_service.class_to_dict(db, classroom, include_students=True)
