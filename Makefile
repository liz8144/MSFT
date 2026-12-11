.PHONY: setup dev-api dev-web test typecheck build seed extract extract-business

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r apps/api/requirements-dev.lock
	.venv/bin/python -m pip install --no-deps -e ./apps/api
	npm ci

dev-api:
	cd apps/api && ../../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

dev-web:
	npm run dev

test:
	cd apps/api && ../../.venv/bin/python -m pytest -q

typecheck:
	npm run typecheck

build:
	npm run build

seed:
	cd apps/api && ../../.venv/bin/python -m app.seed

extract:
	cd apps/api && ../../.venv/bin/python -m app.ingestion

extract-business:
	cd apps/api && ../../.venv/bin/python -m app.business_ingestion
