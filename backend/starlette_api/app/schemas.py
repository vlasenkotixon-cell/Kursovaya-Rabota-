from datetime import datetime
from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: int
    name: str
    slug: str


class ItemCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    slug: str = Field(min_length=3, max_length=280)
    content: str = Field(min_length=1)
    category_id: int
    status: str = Field(default='draft')


class ItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    slug: str | None = Field(default=None, min_length=3, max_length=280)
    content: str | None = None
    category_id: int | None = None
    status: str | None = None


class ItemOut(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    status: str
    category: CategoryOut
    author_id: int
    created_at: datetime
    updated_at: datetime


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
