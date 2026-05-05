# Phase 2: Dockerize FastAPI app
FROM python:3.13-slim

WORKDIR /app

# Install dependencies first for better caching
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app ./app

# Expose the app port
EXPOSE 8000

# Run the app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
