from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

TOPIC_NAME_MIN_LENGTH = 3
TOPIC_DESCRIPTION_MIN_LENGTH = 10

TopicName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=TOPIC_NAME_MIN_LENGTH)]
TopicDescription = Annotated[str, StringConstraints(strip_whitespace=True, min_length=TOPIC_DESCRIPTION_MIN_LENGTH)]


class CreateTopic(BaseModel):
    name: TopicName
    description: TopicDescription


# Μερική ενημέρωση: στέλνεται ό,τι αλλάζει. Το name επιτρέπεται μόνο σε custom topics
class UpdateTopic(BaseModel):
    name: Optional[TopicName] = None
    description: Optional[TopicDescription] = None

    @model_validator(mode="after")
    def at_least_one_field(self):
        if self.name is None and self.description is None:
            raise ValueError("Πρέπει να δοθεί τουλάχιστον όνομα ή περιγραφή.")
        return self


class TopicResponse(BaseModel):
    id: int
    name: str
    description: str
    is_default: bool = False

    model_config = ConfigDict(from_attributes=True)
