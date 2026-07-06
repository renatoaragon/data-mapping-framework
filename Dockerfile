FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY data ./data

ENV PYTHONPATH=/app/src

# Runs the demo: ingest 4 sources, map to canonical, apply rules, print results.
ENTRYPOINT ["python", "-m", "mapper.app"]
