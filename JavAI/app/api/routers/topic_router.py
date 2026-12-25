from fastapi import APIRouter, HTTPException
from starlette import status

from app.api.dependencies import db_dependency, user_dependency, assigned_professor_dependency
from app.schemas.topic_schemas import TopicResponse, CreateTopic, UpdateTopic
from app.services import topic_service

router = APIRouter(
    prefix="/topics",
    tags=["topic"]
)


@router.get("/", status_code=status.HTTP_200_OK, response_model=list[TopicResponse])
async def get_topics(db: db_dependency, user: user_dependency):
    return topic_service.get_topics_for_user(db, user)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TopicResponse)
async def create_new_topic(db: db_dependency, professor: assigned_professor_dependency, new_topic: CreateTopic):
    return topic_service.create_topic(db, professor.taught_class, professor, new_topic)


@router.patch("/{topic_id}", status_code=status.HTTP_200_OK, response_model=TopicResponse)
async def update_topic(db: db_dependency, professor: assigned_professor_dependency, topic_id: int,
                       updated_data: UpdateTopic):
    updated_topic = topic_service.update_topic(db, professor.taught_class, topic_id, updated_data)
    if not updated_topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Δεν βρέθηκε το συγκεκριμένο topic στην τάξη σας."
        )
    return updated_topic


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_topic(db: db_dependency, professor: assigned_professor_dependency, topic_id: int):
    deleted_topic = topic_service.delete_topic(db, professor.taught_class, topic_id)
    if not deleted_topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Δεν βρέθηκε το συγκεκριμένο topic στην τάξη σας."
        )
