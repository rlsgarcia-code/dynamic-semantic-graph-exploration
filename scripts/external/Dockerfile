FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    antiword \
    catdoc \
    file \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY scripts/external/requirements_normalization.txt /tmp/requirements_normalization.txt
RUN pip install --no-cache-dir -r /tmp/requirements_normalization.txt

WORKDIR /app
COPY scripts/external /app/scripts/external

ENTRYPOINT ["/bin/sh", "/app/scripts/external/entrypoint_normalize.sh"]
