# Architectural Decision Records (ADRs)

## ADR-001 — Iceberg over Delta for this repo
**Status:** Accepted
**Context:** Need an open table format with native AWS Glue/Athena support and multi-engine readability.
**Decision:** Apache Iceberg via Nessie REST catalog.
**Consequences:** Native Athena Iceberg reader, hidden partitioning, snapshot expiration, time travel. Delta remains the choice for the Databricks-centric repo (`databricks-streaming-cdc-governance-lakehouse`).

## ADR-002 — Six distinct Lambda trigger patterns
**Status:** Accepted
**Context:** Portfolio must demonstrate breadth of serverless event sources.
**Decision:** Implement handlers for API Gateway, S3/EventBridge, SQS, DynamoDB Streams, Kinesis, and scheduled EventBridge — each with idiomatic error handling (DLQ, partial batch response, bisect-on-error).
**Consequences:** Higher file count but complete Lambda-trigger surface-area coverage.

## ADR-003 — Step Functions over direct Lambda chaining
**Status:** Accepted
**Context:** Multi-step transformations need retries, branching, parallelism, and observability.
**Decision:** Use Step Functions with nested state machines (`backfill_pipeline` invokes `ingestion_pipeline.sync2`), Map + Parallel + Choice.
**Consequences:** Explicit state + visual workflow for recruiters; JSON state machine definitions committed in `src/stepfunctions/`.

## ADR-004 — Postgres as Redshift substitute in local stack
**Status:** Accepted
**Context:** LocalStack Community does not emulate Redshift.
**Decision:** Run Postgres 15 in docker-compose and ship production Redshift scripts (`DISTKEY`, `SORTKEY`, `VACUUM`, `ANALYZE`, `COPY`) in `configs/redshift/` for recruiter review.
**Consequences:** SQL dialect is ~95% compatible; Redshift-specific tuning is documented, not executed in CI.

## ADR-005 — moto for required CI, LocalStack for integration workflow
**Status:** Accepted
**Context:** Required CI must be hermetic and fast; docker-compose flakes under GH Actions occasionally.
**Decision:** Unit tests use `@mock_aws` (moto) — zero docker, <30s. Integration tests under `tests/integration/` run in a non-required `integration.yml` workflow against LocalStack.
**Consequences:** First-push green guaranteed; integration coverage still exists but never blocks the required CI badge.

## ADR-006 — Terraform HCL + Terraform CDK in parallel
**Status:** Accepted
**Context:** Showcase both idiomatic HCL and programmatic IaC.
**Decision:** `infra/terraform/` is the source of truth; `infra/terraform-cdk/` mirrors it in Python for reference.
**Consequences:** Demonstrates familiarity with both styles; tests verify HCL only.

## ADR-007 — Apache Superset as BI layer
**Status:** Accepted
**Context:** Tableau/Power BI/Qlik require paid licenses.
**Decision:** Ship Superset dashboards (`src/superset/dashboards/*.json`) and YAML dataset definitions; document how to import each into Tableau/Power BI/Qlik (column mapping provided in `docs/bi-export.md`).
**Consequences:** Same analytical intent, zero-cost delivery.

## ADR-008 — Lake Formation via manifest + IAM in local
**Status:** Accepted
**Context:** LocalStack Community has limited LF support.
**Decision:** Define LF-tags, permissions, and data-cell filters in `configs/lake_formation_permissions.yaml`. A sync script translates the manifest to IAM+S3 bucket policies for LocalStack; the same manifest applies verbatim against real LF in prod via `aws lakeformation` CLI.
**Consequences:** Recruiter sees real LF resource definitions; local run still demonstrates governance.
