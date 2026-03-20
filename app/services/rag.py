from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI
from openai import RateLimitError
from pypdf import PdfReader


@dataclass
class RetrievedChunk:
    title: str
    page: int | None
    snippet: str
    score: float


class MedicalRAGService:
    def __init__(
        self,
        *,
        pdf_path: Path,
        index_path: Path,
        metadata_path: Path,
        embedding_model: str,
        top_k: int,
        api_key: str,
    ) -> None:
        self.pdf_path = Path(pdf_path)
        self.index_path = Path(index_path)
        self.metadata_path = Path(metadata_path)
        self.embedding_model = embedding_model
        self.top_k = top_k
        self.client = OpenAI(api_key=api_key)
        self._embeddings: np.ndarray | None = None
        self._metadata: list[dict] | None = None

    @property
    def indexed(self) -> bool:
        return self.index_path.exists() and self.metadata_path.exists()

    def ensure_index(self) -> None:
        if self.indexed:
            self._load_index()
            return

        self.build_index()

    def _load_index(self) -> None:
        if self._embeddings is None:
            self._embeddings = np.load(self.index_path)
        if self._metadata is None:
            self._metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def build_index(self) -> dict[str, int]:
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)

        pages = self._extract_pages()
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1200,
            chunk_overlap=220,
            separators=["\n\n", "\n", ". ", "; ", ", ", " "],
        )

        chunks: list[dict] = []
        for page in pages:
            text = page["text"]
            if not text:
                continue
            for chunk in splitter.split_text(text):
                cleaned = " ".join(chunk.split())
                if len(cleaned) < 120:
                    continue
                chunks.append(
                    {
                        "title": "The Gale Encyclopedia of Medicine (3rd Edition)",
                        "page": page["page"],
                        "content": cleaned,
                    }
                )

        if not chunks:
            raise RuntimeError("No text chunks were created from the PDF.")

        embeddings = self._embed_texts([chunk["content"] for chunk in chunks])
        np.save(self.index_path, embeddings)
        self.metadata_path.write_text(
            json.dumps(chunks, ensure_ascii=True, indent=2), encoding="utf-8"
        )

        self._embeddings = embeddings
        self._metadata = chunks
        return {"pages": len(pages), "chunks": len(chunks)}

    def _extract_pages(self) -> list[dict]:
        reader = PdfReader(str(self.pdf_path))
        extracted: list[dict] = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            extracted.append({"page": page_number, "text": text.strip()})
        return extracted

    def _embed_texts(self, texts: list[str], batch_size: int = 16) -> np.ndarray:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            response = None
            for attempt in range(8):
                try:
                    response = self.client.embeddings.create(
                        model=self.embedding_model,
                        input=batch,
                    )
                    break
                except RateLimitError:
                    wait_seconds = min(12, 1.5 * (attempt + 1))
                    time.sleep(wait_seconds)

            if response is None:
                raise RuntimeError(
                    "Failed to create embeddings after multiple retries due to rate limits."
                )

            vectors.extend(item.embedding for item in response.data)

        matrix = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return matrix / norms

    def retrieve(self, query: str) -> list[RetrievedChunk]:
        self.ensure_index()
        assert self._embeddings is not None
        assert self._metadata is not None

        query_vector = self._embed_texts([query])[0]
        scores = self._embeddings @ query_vector
        top_indices = np.argsort(scores)[::-1][: self.top_k]

        results: list[RetrievedChunk] = []
        for idx in top_indices:
            record = self._metadata[int(idx)]
            results.append(
                RetrievedChunk(
                    title=record["title"],
                    page=record.get("page"),
                    snippet=record["content"],
                    score=float(scores[int(idx)]),
                )
            )
        return results
