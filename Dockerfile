FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=7860

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY knowledge ./knowledge
COPY README.md ./
COPY .env.example ./

RUN mkdir -p /app/data

EXPOSE 7860

CMD ["python", "-m", "scripts.start_server"]
