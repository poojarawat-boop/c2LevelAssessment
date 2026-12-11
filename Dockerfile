# Phase 0 stub — full dependencies added in later phases.
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -e ".[dev]"

# Application entrypoint wired in phase 5
CMD ["python", "-c", "print('secure-knowledge-assistant image ready')"]