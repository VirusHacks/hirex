FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
COPY hirex ./hirex
COPY demo ./demo
COPY fairness ./fairness
COPY scripts ./scripts
# Pre-download the embedding model so the container starts offline.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
EXPOSE 8000
CMD ["uvicorn", "hirex.api:app", "--host", "0.0.0.0", "--port", "8000"]
