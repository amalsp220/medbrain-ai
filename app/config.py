from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
BUNDLED_PDF = BASE_DIR / "knowledge" / "gale-encyclopedia-of-medicine-3rd-edition.pdf"
LOCAL_FALLBACK_PDF = Path(
    r"C:\Users\lenovo\OneDrive\Pictures\Documents\The-Gale-Encyclopedia-of-Medicine-3rd-Edition-staibabussalamsula.ac_.id_.pdf"
)


def _load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_env_file(BASE_DIR / ".env")


def _default_pdf_path() -> Path:
    configured = os.getenv("PDF_SOURCE_PATH")
    if configured:
        return Path(configured)
    if BUNDLED_PDF.exists():
        return BUNDLED_PDF
    return LOCAL_FALLBACK_PDF


@dataclass(frozen=True)
class Settings:
    app_name: str = "MedBRAIN AI"
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_chat_model: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini")
    openai_embedding_model: str = os.getenv(
        "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
    )
    pdf_source_path: Path = _default_pdf_path()
    database_path: Path = Path(
        os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "medbrain.db"))
    )
    vector_index_path: Path = Path(
        os.getenv("VECTOR_INDEX_PATH", str(BASE_DIR / "data" / "medbrain_index.npy"))
    )
    vector_metadata_path: Path = Path(
        os.getenv(
            "VECTOR_METADATA_PATH", str(BASE_DIR / "data" / "medbrain_metadata.json")
        )
    )
    top_k_results: int = int(os.getenv("TOP_K_RESULTS", "6"))


settings = Settings()
