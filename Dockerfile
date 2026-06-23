FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN addgroup --system alphaforge && adduser --system --ingroup alphaforge alphaforge
COPY pyproject.toml README.md ./
COPY backend ./backend
RUN pip install --no-cache-dir .

USER alphaforge
EXPOSE 8000
CMD ["uvicorn", "app.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
