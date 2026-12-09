FROM python:3.12-slim

WORKDIR /app

# Pillow wheels are prebuilt; no system build deps needed for the pinned version.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATA_DIR=/tmp/nawstore-generated
EXPOSE 8787

# Render/containers provide $PORT; default to 8787 locally.
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8787}"]
