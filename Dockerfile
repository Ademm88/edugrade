
# Stage 1: Build dependencies
FROM python:3.11-slim AS builder

WORKDIR /build

COPY app/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# Stage 2: Production runtime
FROM python:3.11-slim AS runtime

# Lien image ↔ dépôt (autorise la publication GHCR par le GITHUB_TOKEN du workflow)
LABEL org.opencontainers.image.source="https://github.com/Ademm88/edugrade" \
      org.opencontainers.image.description="EduGrade backend (projet DevSecOps)"

# Correctifs de sécurité Debian de l'image de base (ex. libzstd1 CVE-2026-124851 signalée par Trivy)
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app \
       --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

COPY --from=builder /install /usr/local
# pip/setuptools inutiles à l'exécution : retirés pour réduire la surface (CVE signalées par Trivy)
RUN python -m pip uninstall -y pip setuptools wheel || true
# Code en lecture seule pour l'utilisateur applicatif (propriété root, lecture pour tous)
COPY app/app.py app/security_utils.py /app/
COPY app/static/ /app/static/

USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--worker-tmp-dir", "/dev/shm", "app:app"]


# Stage 3: Automated tests
FROM python:3.11-slim AS test

WORKDIR /project

COPY app/requirements-dev.txt /project/requirements-dev.txt
COPY app/requirements.txt /project/requirements.txt

RUN pip install --no-cache-dir -r requirements-dev.txt

COPY app/ /project/app/
COPY tests/ /project/tests/

CMD ["python", "-m", "pytest", "-v", "/project/tests"]
