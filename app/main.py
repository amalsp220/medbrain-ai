from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, settings
from app.database import MemoryStore
from app.models import ChatRequest, ChatResponse, HistoryResponse, SessionResponse, StatusResponse
from app.services.chat_service import ChatService
from app.services.rag import MedicalRAGService


app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

memory_store = MemoryStore(settings.database_path)
rag_service = MedicalRAGService(
    pdf_path=settings.pdf_source_path,
    index_path=settings.vector_index_path,
    metadata_path=settings.vector_metadata_path,
    embedding_model=settings.openai_embedding_model,
    top_k=settings.top_k_results,
    api_key=settings.openai_api_key,
)
chat_service = ChatService(
    memory_store=memory_store,
    rag_service=rag_service,
    api_key=settings.openai_api_key,
    chat_model=settings.openai_chat_model,
)

static_dir = BASE_DIR / "app" / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.get("/api/status", response_model=StatusResponse)
def status() -> StatusResponse:
    ready = bool(settings.openai_api_key) and settings.pdf_source_path.exists()
    return StatusResponse(
        ready=ready,
        indexed=rag_service.indexed,
        pdf_path=str(settings.pdf_source_path),
        app_name=settings.app_name,
    )


@app.post("/api/session", response_model=SessionResponse)
def create_session() -> SessionResponse:
    created = memory_store.create_user()
    return SessionResponse(
        user_id=created["user_id"],
        created_at=datetime.fromisoformat(created["created_at"]),
    )


@app.get("/api/history/{user_id}", response_model=HistoryResponse)
def get_history(user_id: str) -> HistoryResponse:
    user = memory_store.ensure_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User session not found.")

    messages = memory_store.get_history(user_id)
    return HistoryResponse(
        user_id=user_id,
        created_at=datetime.fromisoformat(user["created_at"]),
        messages=[
            {
                "role": item["role"],
                "content": item["content"],
                "created_at": datetime.fromisoformat(item["created_at"]),
            }
            for item in messages
        ],
        memory_notes=memory_store.get_memory_notes(user_id),
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY is missing. Add it to your environment or .env file.",
        )

    try:
        payload = chat_service.answer(request.user_id, request.message)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}") from exc

    return ChatResponse(**payload)

