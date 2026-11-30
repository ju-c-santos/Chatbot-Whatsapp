FROM python:3.13-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 WEBHOOK_HOST=0.0.0.0 PORT=8080

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY manage.py .
COPY config/ config/
COPY atendimento/ atendimento/

USER 10001
EXPOSE 8080
CMD ["python", "-m", "config.webhook"]
