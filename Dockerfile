FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --create-home --shell /bin/bash repopilot

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY core.py agents.py graph.py cli.py ./
COPY repopilot ./repopilot

RUN chown -R repopilot:repopilot /app
USER repopilot

EXPOSE 8000

CMD ["uvicorn", "repopilot.app:app", "--host", "0.0.0.0", "--port", "8000"]
