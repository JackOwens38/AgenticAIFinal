FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Regenerate the demo/enrichment JSON in case the dataset changed at build time.
RUN python build_demo_data.py

EXPOSE 8000
# OPENAI_API_KEY is provided at runtime (docker run -e OPENAI_API_KEY=...).
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
