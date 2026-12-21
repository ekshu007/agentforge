FROM python:3.12-slim

RUN pip install --no-cache-dir fastapi pytest httpx httpx2

ENV PYTHONDONTWRITEBYTECODE=1
RUN useradd -m runner
USER runner
WORKDIR /app

CMD ["python", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"]