# Docker Setup

Minimal Dockerfile example:

```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN python -m pip install --upgrade pip && python -m pip install -e ".[pdf,image]"

CMD ["ocrkitx", "--help"]
```

Build and run:

```bash
docker build -t ocrkitx .
docker run --rm -v "$PWD:/data" ocrkitx ocrkitx extract /data/invoice.pdf --type invoice --format json
```
