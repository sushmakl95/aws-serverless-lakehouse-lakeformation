# Contributing

## Dev setup

```bash
python -m venv .venv && source .venv/Scripts/activate  # Git Bash on Windows
pip install -r requirements.txt -r requirements-dev.txt
pre-commit install
```

## Before you push

```bash
make ci   # runs exactly what GitHub Actions runs
```

CI must be green. Do not push red.

## Commit style

Conventional commits: `feat(lambda): …`, `fix(sfn): …`, `docs: …`, `ci: …`, `refactor: …`, `test: …`, `chore: …`.

## Adding a new Lambda

1. Create `src/lambdas/<name>/handler.py` with a `handler(event, context)` entrypoint.
2. Add Terraform resource in `infra/terraform/lambda.tf`.
3. Add unit test in `tests/unit/test_<name>.py` using `@mock_aws` from `moto`.
4. Register in `src/stepfunctions/*.asl.json` if the Lambda is orchestrated.
