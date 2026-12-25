# Devfolio API image. Build from the repository root:
#   docker build -f apps/api/Dockerfile -t devfolio-api .
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY apps/api/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY apps/api/ ./
# Official components and templates, loaded by the seed command.
COPY packages/ /packages/
ENV DEVFOLIO_PACKAGES=/packages

RUN useradd --create-home devfolio
USER devfolio

EXPOSE 8000
# Apply migrations and load official packages, then serve.
CMD ["sh", "-c", "alembic upgrade head && python -m devfolio_api.cli seed && uvicorn devfolio_api.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
