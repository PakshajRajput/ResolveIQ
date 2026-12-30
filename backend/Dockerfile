FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ensure trained model artifacts exist (regenerate only if absent)
RUN if [ ! -f app/ml/artifacts/category_model.joblib ]; then \
      python -m app.ml.training.generate_dataset && \
      python -m app.ml.training.train_models; \
    fi

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
