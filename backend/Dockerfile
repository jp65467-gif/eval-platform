FROM python:3.12-slim

WORKDIR /app

# System deps for psycopg + pandas/parquet
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[prod]"

COPY . .

EXPOSE 8000

# Start command is overridden by railway.toml to run migrations first
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
