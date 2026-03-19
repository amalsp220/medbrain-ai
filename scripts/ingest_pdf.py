from __future__ import annotations

from app.config import settings
from app.services.rag import MedicalRAGService


def main() -> None:
    if not settings.openai_api_key:
        raise SystemExit("OPENAI_API_KEY is missing. Add it to .env or your environment.")

    service = MedicalRAGService(
        pdf_path=settings.pdf_source_path,
        index_path=settings.vector_index_path,
        metadata_path=settings.vector_metadata_path,
        embedding_model=settings.openai_embedding_model,
        top_k=settings.top_k_results,
        api_key=settings.openai_api_key,
    )
    result = service.build_index()
    print(f"Indexed {result['pages']} pages into {result['chunks']} chunks.")


if __name__ == "__main__":
    main()
