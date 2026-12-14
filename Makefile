.PHONY: lint format test check build web

lint:
	python -m ruff check .
	python -m ruff format --check .

format:
	python -m ruff check --fix .
	python -m ruff format .

test:
	QT_QPA_PLATFORM=offscreen OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest

check: lint test

build:
	python -m build

web:
	cd frontend && npm ci && npm test && npm run build
