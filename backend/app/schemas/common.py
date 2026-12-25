from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

RequiredStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


def text_up_to(limit: int):
    """Trimmed, non-blank text no longer than its database column."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)]


# IDs appear in URL paths, so "/" is not allowed.
Identifier = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50, pattern=r"^[^/\\?#]+$"),
]
Password = Annotated[str, StringConstraints(min_length=6, max_length=128)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    message: str
