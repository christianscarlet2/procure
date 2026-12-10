# syntax=docker/dockerfile:1

FROM python:3.12-slim AS build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /src
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
COPY pyproject.toml ./
COPY procure ./procure
COPY org ./org
COPY vendors ./vendors
COPY purchasing ./purchasing
COPY inventory ./inventory
COPY integrations ./integrations
COPY audit ./audit
COPY api_tokens ./api_tokens
COPY reporting ./reporting
COPY demo ./demo
RUN pip install .

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH=/opt/venv/bin:$PATH \
    DJANGO_SETTINGS_MODULE=procure.settings.prod
RUN groupadd --system app && useradd --system --gid app --home /app --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY --chown=app:app manage.py ./
USER app
EXPOSE 8000
# One image, three roles (web, worker, beat), chosen by the command. Migrations are NOT run here:
# they run as a one-off task before a deploy (D13).
CMD ["gunicorn", "procure.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
