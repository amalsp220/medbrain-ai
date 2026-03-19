from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=8, max_length=128)
    message: str = Field(min_length=1, max_length=6000)


class SourceChunk(BaseModel):
    title: str
    page: int | None = None
    snippet: str
    score: float


class MessageRecord(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class SessionResponse(BaseModel):
    user_id: str
    created_at: datetime


class ChatResponse(BaseModel):
    user_id: str
    answer: str
    disclaimer: str
    sources: list[SourceChunk]
    memory_notes: list[str]


class HistoryResponse(BaseModel):
    user_id: str
    created_at: datetime
    messages: list[MessageRecord]
    memory_notes: list[str]


class StatusResponse(BaseModel):
    ready: bool
    indexed: bool
    pdf_path: str
    app_name: str

