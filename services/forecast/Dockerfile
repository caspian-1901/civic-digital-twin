FROM python:3.11-slim

WORKDIR /app

COPY services/forecast/requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY services/forecast/main.py /app/services/forecast/main.py
COPY services/forecast/aqi.py /app/services/forecast/aqi.py
COPY services/forecast/final_lstm_model.keras /app/services/forecast/
COPY services/forecast/final_pm25_scaler.pkl /app/services/forecast/
COPY services/forecast/ward_hourly_observed.csv /app/services/forecast/
COPY services/forecast/ward_fallbacks.csv /app/services/forecast/
COPY services/forecast/recent_ward_hourly.csv /app/services/forecast/
COPY services/forecast/recent_ward_fallbacks.csv /app/services/forecast/

COPY services/shared /app/services/shared

EXPOSE 8002

CMD ["python", "-m", "uvicorn", "services.forecast.main:app", "--host", "0.0.0.0", "--port", "8002"]
