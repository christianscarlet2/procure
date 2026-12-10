VENV ?= .venv
PY := $(VENV)/bin/python
export DJANGO_SETTINGS_MODULE ?= procure.settings.base

.PHONY: venv up down migrate run test lint check

venv:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -q --upgrade pip
	$(VENV)/bin/pip install -q -e ".[dev]"

up:  ## postgres:16 on :55432 and redis on :56379
	docker compose up -d --wait postgres redis

down:
	docker compose down

migrate:
	$(PY) manage.py migrate

run: migrate
	$(PY) manage.py runserver

test:
	DJANGO_SETTINGS_MODULE=procure.settings.test $(PY) -m pytest

lint:
	$(VENV)/bin/ruff check .
	$(VENV)/bin/lint-imports

check: lint
	$(PY) manage.py check
	$(PY) manage.py makemigrations --check --dry-run
	DJANGO_SETTINGS_MODULE=procure.settings.test $(PY) -m pytest
