FROM python:3.11-slim AS build

WORKDIR /build

COPY requirements-runtime.txt .
RUN pip install --retries 10 --timeout 120 --no-cache-dir --target=/install -r requirements-runtime.txt

FROM gcr.io/distroless/python3-debian12:nonroot

WORKDIR /app

COPY --from=build --chown=65532:65532 /install /app/site-packages
COPY --chown=65532:65532 app ./app
COPY --chown=65532:65532 alembic.ini ./alembic.ini
COPY --chown=65532:65532 migrations ./migrations
COPY --chown=65532:65532 seed.py ./seed.py
COPY --chown=65532:65532 start.py ./start.py

ENV PYTHONPATH=/app/site-packages:/app

EXPOSE 8000

CMD ["start.py"]
