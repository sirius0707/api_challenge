FROM python:3.11-slim

WORKDIR /app
RUN pip install --no-cache-dir --upgrade pip

# Minimal deps for Phase 7 runner
RUN pip install --no-cache-dir fastapi uvicorn httpx pydantic pandas anthropic

COPY runner.py /app/runner.py

ENV PYTHONUNBUFFERED=1
CMD ["python", "-u", "/app/runner.py"]