# Image de base figee par son empreinte : toujours exactement la meme
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
# Utilisateur sans privileges (l'application ne tournera jamais en root)
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
# Dependances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt
# Le code en dernier
COPY app.py .

# Image de test : outils de qualite et tests (lancee par Jenkins)
FROM base AS test
COPY requirements-dev.txt pyproject.toml test_app.py ./
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements-dev.txt

# Image de production
FROM base AS prod
USER 10001
ARG APP_VERSION=dev
ARG GIT_COMMIT=dev
ENV APP_VERSION=$APP_VERSION \
    GIT_COMMIT=$GIT_COMMIT
EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "-w", "1", "--threads", "4", "app:app"]
