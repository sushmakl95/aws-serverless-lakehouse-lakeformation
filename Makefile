SHELL := bash
PY := python
VENV := .venv

.PHONY: help install lint format test test-integration compose-up compose-down tf-init tf-apply tf-destroy seed invoke-pipeline superset ci clean

help:
	@echo "install          - install python deps"
	@echo "lint             - ruff + black --check"
	@echo "format           - ruff --fix + black"
	@echo "test             - unit tests (moto, no docker)"
	@echo "test-integration - integration tests (requires LocalStack)"
	@echo "compose-up       - start LocalStack + Postgres + Superset + Nessie"
	@echo "compose-down     - stop compose stack"
	@echo "tf-apply         - terraform apply to LocalStack"
	@echo "seed             - load sample data into S3/DynamoDB"
	@echo "invoke-pipeline  - start Step Functions execution"
	@echo "superset         - open http://localhost:8088"
	@echo "ci               - full CI pipeline (matches GH Actions)"
	@echo "clean            - remove build artifacts"

install:
	$(PY) -m pip install -U pip
	$(PY) -m pip install -r requirements-dev.txt

lint:
	ruff check .
	black --check .

format:
	ruff check --fix .
	black .

test:
	pytest tests/unit -v

test-integration:
	pytest tests/integration -v -m integration

compose-up:
	docker compose up -d

compose-down:
	docker compose down -v

tf-init:
	cd infra/terraform && tflocal init

tf-apply:
	cd infra/terraform && tflocal apply -auto-approve

tf-destroy:
	cd infra/terraform && tflocal destroy -auto-approve

seed:
	bash scripts/seed-data.sh

invoke-pipeline:
	bash scripts/invoke-pipeline.sh

superset:
	@echo "Superset: http://localhost:8088 (admin/admin)"

ci: lint test

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage build dist
	find . -type d -name __pycache__ -exec rm -rf {} +
