# Developer shortcuts. On Windows run these from Git Bash, or copy the commands.
PY := backend/.venv/Scripts/python
ifeq ($(wildcard backend/.venv/bin/python),backend/.venv/bin/python)
PY := backend/.venv/bin/python
endif

.PHONY: help install up down api worker beat web lint format test check

help:
	@echo "install  create the backend venv and install both apps"
	@echo "up       start Postgres, Redis and MailHog (docker compose)"
	@echo "down     stop them"
	@echo "api      run the API with reload on :8000"
	@echo "worker   run the Celery worker (solo pool, works on Windows)"
	@echo "beat     run Celery beat"
	@echo "web      run the Vite dev server on :5173"
	@echo "lint     ruff + black --check + frontend typecheck"
	@echo "format   black + ruff --fix"
	@echo "test     backend (with coverage) and frontend tests"
	@echo "check    lint + test, what CI runs"

install:
	python -m venv backend/.venv
	$(PY) -m pip install -e "backend[dev]"
	cd frontend && npm ci

up:
	docker compose up -d db redis mailhog

down:
	docker compose down

api:
	cd backend && ../$(PY) -m alembic upgrade head && ../$(PY) -m uvicorn app.main:app --reload --port 8000

worker:
	cd backend && ../$(PY) -m celery -A app.worker.celery_app worker --loglevel=info -P solo

beat:
	cd backend && ../$(PY) -m celery -A app.worker.celery_app beat --loglevel=info

web:
	cd frontend && npm run dev

lint:
	cd backend && ../$(PY) -m ruff check . && ../$(PY) -m black --check . --exclude "alembic/versions"
	cd frontend && npm run typecheck

format:
	cd backend && ../$(PY) -m black . --exclude "alembic/versions" && ../$(PY) -m ruff check . --fix

test:
	cd backend && ../$(PY) -m pytest --cov
	cd frontend && npm test

check: lint test
