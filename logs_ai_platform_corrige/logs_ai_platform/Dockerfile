# ---------------------------------------------------------------------------
# Image "python" : application Flask (API + module IA)
# ---------------------------------------------------------------------------
FROM python:3.11-slim

# Bonnes pratiques Python en conteneur
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# NOTE : le projet utilise PyMySQL (driver 100% Python), pas mysqlclient.
# "build-essential" et "default-libmysqlclient-dev" sont donc superflus et ont
# été retirés (image plus légère, build plus rapide). "curl" est conservé
# uniquement pour le HEALTHCHECK ci-dessous.
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Installation des dépendances Python (couche mise en cache tant que
# requirements.txt ne change pas)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code de l'application (voir .dockerignore : venv/, .env, instance/, uploads/
# et l'exécutable Windows sont exclus du contexte de build)
COPY . .
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Utilisateur non-root (sécurité)
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/uploads /app/instance \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=5 \
    CMD curl -fs http://localhost:8000/ -o /dev/null || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:8000", "--access-logfile", "-", "run:app"]
