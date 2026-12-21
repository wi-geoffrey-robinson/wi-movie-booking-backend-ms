FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never

# psycopg2 is built from source, so it needs a compiler and libpq headers.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

WORKDIR /app

# Dependencies first, so code changes do not reinstall them. The private index
# (wikafkaadapter) and its --allow-insecure-host setting come from pyproject.toml.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY worker.py kafka_consumer.py ./

ENV PATH="/app/.venv/bin:$PATH"
CMD ["python", "worker.py"]
