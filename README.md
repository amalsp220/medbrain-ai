---
title: MedBRAIN AI
sdk: docker
app_port: 7860
fullWidth: true
header: default
colorFrom: green
colorTo: gray
short_description: Medical RAG chatbot with per-user memory and a green ChatGPT-style UI.
startup_duration_timeout: 1h
---

# MedBRAIN AI

MedBRAIN AI is a medical chatbot with:

- OpenAI-powered answers
- RAG grounded on The Gale Encyclopedia of Medicine PDF
- persistent per-user memory using unique `MB-...` IDs
- a green, ChatGPT-style interface
- Docker-ready deployment for Hugging Face Spaces

## Stack

- FastAPI backend
- OpenAI Python SDK
- LangChain text splitters
- NumPy vector search
- SQLite for demo memory and chat history
- Pure HTML, CSS, and JavaScript frontend

## Local Setup

1. Create a virtual environment if you want one:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Create `.env` from the example and add your OpenAI key:

```powershell
Copy-Item .env.example .env
notepad .env
```

4. Start the app:

```powershell
python -m scripts.start_server
```

5. Open the local URL shown by Uvicorn in your browser.

## One-command local start

You can also use:

```powershell
.\start_medbrain.ps1
```

## Environment Variables

- `OPENAI_API_KEY`: your OpenAI API key
- `OPENAI_CHAT_MODEL`: your chat model name
- `OPENAI_EMBEDDING_MODEL`: your embedding model name
- `PDF_SOURCE_PATH`: path to the medical PDF
- `DATABASE_PATH`: SQLite database file
- `VECTOR_INDEX_PATH`: `.npy` embedding matrix
- `VECTOR_METADATA_PATH`: JSON chunk metadata
- `TOP_K_RESULTS`: number of source chunks retrieved per question

## Hugging Face Spaces Deployment

This repo is ready for a Docker-based Hugging Face Space.

1. Push this repository to GitHub.
2. Create a new Space on Hugging Face.
3. Choose `Docker` as the Space SDK.
4. Import this repo from GitHub, or push the same files to a Hugging Face Space repo.
5. In the Space settings, add `OPENAI_API_KEY` as a secret.
6. Start the Space.

### Notes

- The app listens on port `7860`, which matches Hugging Face Spaces.
- On first startup, the Space auto-builds the PDF vector index if it does not exist yet.
- The bundled PDF lives in `knowledge/gale-encyclopedia-of-medicine-3rd-edition.pdf`.
- Free Spaces use ephemeral storage, so local SQLite memory and vector files are suitable for demo use but may reset on restart.

## Important Note

This app is for medical information and education only. It should not be used as a replacement for a licensed clinician or for emergency care.
