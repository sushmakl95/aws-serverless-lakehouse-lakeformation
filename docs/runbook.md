# Runbook

## Pipeline stuck in `RUNNING` for > 30 min

1. `aws --endpoint-url=http://localhost:4566 stepfunctions list-executions --state-machine-arn <arn>`
2. Find the `RUNNING` execution, call `describe-execution` and look at `stateEnteredEventDetails`.
3. If the stuck state is `BronzeToSilverChunk`, inspect Glue run: `aws --endpoint-url=http://localhost:4566 glue get-job-run --job-name bronze_to_silver --run-id <id>`.
4. If the Glue job is `FAILED`, pull logs from CloudWatch Logs group `/aws-glue/jobs/output`.

## DLQ is filling up

1. Receive one message: `aws --endpoint-url=http://localhost:4566 sqs receive-message --queue-url <dlq>`.
2. Inspect the `reason` attribute. Common: `schema_validation_failed`, `unparseable_json`.
3. Redrive after fix: `aws sqs start-message-move-task --source-arn <dlq-arn> --destination-arn <main-queue-arn>`.

## Iceberg table metadata corruption

1. `SELECT * FROM "gold"."orders"` returns `TableNotFoundError`.
2. `aws glue get-table --database-name gold --name orders` — check the `Parameters.metadata_location`.
3. Restore previous snapshot: `ALTER TABLE gold.orders ROLLBACK TO SNAPSHOT <snapshot-id>`.

## Lake Formation permission denied for analyst

1. `aws lakeformation list-permissions --principal <role-arn>`.
2. Check LF-tag expression on target resource matches principal's LF-tag grants.
3. Re-apply manifest: `make apply-lf-permissions`.
