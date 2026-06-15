FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    POETRY_VERSION=1.8.3 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

# Устанавливаем Poetry
RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}"

# Сначала зависимости (для кэширования слоёв)
COPY pyproject.toml poetry.lock* ./
RUN poetry install --no-root --without dev

# Затем исходный код
COPY app ./app
COPY README.md ./

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
