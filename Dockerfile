FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WOG_HOST=0.0.0.0 \
    WOG_PORT=5000 \
    WOG_SCORES_FILE=/Scores.txt

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./
COPY templates/ ./templates/
COPY Scores.txt /Scores.txt

EXPOSE 5000

CMD ["python", "MainScores.py"]
