from __future__ import annotations

from textwrap import dedent

from openai import OpenAI

from app.database import MemoryStore
from app.services.rag import MedicalRAGService, RetrievedChunk


DISCLAIMER = (
    "MedBRAIN AI is for medical education and information only. It does not replace "
    "a licensed doctor, diagnosis, or emergency care."
)


class ChatService:
    def __init__(
        self,
        *,
        memory_store: MemoryStore,
        rag_service: MedicalRAGService,
        api_key: str,
        chat_model: str,
    ) -> None:
        self.memory_store = memory_store
        self.rag_service = rag_service
        self.chat_model = chat_model
        self.client = OpenAI(api_key=api_key)

    def answer(self, user_id: str, user_message: str) -> dict:
        user = self.memory_store.ensure_user(user_id)
        if user is None:
            raise ValueError("Unknown user_id")

        self.memory_store.add_message(user_id, "user", user_message)
        memory_notes = self.memory_store.get_memory_notes(user_id)
        recent_history = self.memory_store.get_history(user_id, limit=8)
        retrieved = self.rag_service.retrieve(user_message)

        answer = self._generate_answer(
            question=user_message,
            history=recent_history,
            memory_notes=memory_notes,
            sources=retrieved,
        )

        self.memory_store.add_message(user_id, "assistant", answer)
        return {
            "user_id": user_id,
            "answer": answer,
            "disclaimer": DISCLAIMER,
            "sources": [
                {
                    "title": item.title,
                    "page": item.page,
                    "snippet": item.snippet,
                    "score": round(item.score, 4),
                }
                for item in retrieved
            ],
            "memory_notes": memory_notes,
        }

    def _generate_answer(
        self,
        *,
        question: str,
        history: list[dict[str, str]],
        memory_notes: list[str],
        sources: list[RetrievedChunk],
    ) -> str:
        history_lines = [
            f"{message['role'].upper()}: {message['content']}" for message in history[-6:]
        ]
        source_lines = [
            f"[Source {index + 1} | Page {item.page or 'N/A'} | score={item.score:.3f}] {item.snippet}"
            for index, item in enumerate(sources)
        ]
        memory_block = "\n".join(f"- {note}" for note in memory_notes) or "- No saved notes yet."
        history_block = "\n".join(history_lines) or "No earlier conversation."
        source_block = "\n\n".join(source_lines)

        system_prompt = dedent(
            f"""
            You are MedBRAIN AI, a specialized medical RAG assistant.
            Use the retrieved encyclopedia passages as your main factual grounding.
            Be careful, medically responsible, and transparent about uncertainty.

            Non-negotiable rules:
            - Do not claim to be a doctor.
            - Do not provide a final diagnosis.
            - For emergency or severe symptoms, advise urgent in-person medical care.
            - Separate evidence-backed information from general guidance.
            - Use the user's saved memory only to personalize context, never to invent facts.
            - End with a short safety note when symptoms sound serious.

            Saved user memory:
            {memory_block}

            Recent conversation:
            {history_block}

            Retrieved medical context:
            {source_block}

            Answer structure:
            1. A direct answer in plain English.
            2. A short "What the encyclopedia says" section.
            3. A short "What to do next" section.
            4. A final one-line caution if needed.
            """
        ).strip()

        response = self.client.chat.completions.create(
            model=self.chat_model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
        )
        return response.choices[0].message.content.strip()

