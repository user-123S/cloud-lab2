from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuthorIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    bio: str | None = Field(default=None, max_length=2000)


class AuthorOut(AuthorIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class PostIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)
    author_id: int


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, min_length=1)


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    body: str
    author_id: int
    created_at: datetime
