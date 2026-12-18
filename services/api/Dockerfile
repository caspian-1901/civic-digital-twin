FROM python:3.11-slim

WORKDIR /app

COPY services/api/requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY services/api /app/services/api

COPY services/shared /app/services/shared

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
