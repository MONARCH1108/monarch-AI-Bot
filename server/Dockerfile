
# Python base image
FROM python:3.14-slim

# Application working directory
WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Environment configuration
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PYTHONDONTWRITEBYTECODE=1

# MemPalace configuration
ENV MEMPALACE_BACKEND=pgvector
ENV MEMPALACE_EMBEDDING_MODEL=openai-compat

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-install-project

# Copy application source code
COPY . .

# Activate virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Create runtime directory for MemPalace configuration
RUN mkdir -p /app/mempalace_data

# Expose FastAPI port
EXPOSE 8000

# Start FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
