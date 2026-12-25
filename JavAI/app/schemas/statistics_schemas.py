from typing import Optional

from pydantic import BaseModel


class TopicAverage(BaseModel):
    topic_id: int
    topic_name: str
    average_mastery: float


class ClassOverviewResponse(BaseModel):
    class_id: Optional[int] = None
    class_name: Optional[str] = None
    student_count: int = 0
    topics: list[TopicAverage]
