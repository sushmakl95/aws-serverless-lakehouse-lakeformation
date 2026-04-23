# Service Deep-Dive

## Lambda handlers

| Handler | Trigger | Responsibility | Concurrency model |
|---|---|---|---|
| `api_gateway_ingest` | API Gateway REST | HMAC validation, schema check, write bronze | Reserved concurrency 50 |
| `s3_event_validator` | EventBridge (S3:ObjectCreated) | JSON Schema validation, route to SQS or DLQ | Unreserved |
| `sqs_batch_processor` | SQS | Batch size 10, start SFN per batch, partial batch response | Scaling controlled by SQS |
| `ddb_stream_router` | DynamoDB Streams | CDC fan-out to S3 + SNS, bisect on retry | 1 per shard |
| `kinesis_consumer` | Kinesis Data Stream | Dedup via DDB conditional put, forward to Firehose | Parallelization factor 2 |
| `eventbridge_scheduler` | EventBridge (scheduled) | Cron-style orchestrator heartbeat | 1 at a time |

## Glue jobs

- **bronze_to_silver** — JSON → Parquet, schema evolution via Iceberg, PII masking via UDF
- **silver_to_gold** — MERGE INTO with dimension conformance, SCD2 on customer dimension
- **compaction** — `rewrite_data_files` + `expire_snapshots` + `remove_orphan_files` (weekly)

## Step Functions state machines

- **ingestion_pipeline** — validate → partition-by-volume → parallel branches → silver→gold → refresh MV → COPY → notify
- **backfill_pipeline** — Map over date range → nested ingestion_pipeline.sync2 → compaction
- **compaction_pipeline** — standalone weekly maintenance

## Lake Formation taxonomy

- LF-Tag `Classification`: `Public`, `Internal`, `Confidential`, `PII`
- LF-Tag `Domain`: `sales`, `finance`, `ops`
- LF-Tag `Env`: `dev`, `staging`, `prod`
- Grants: `analyst_ro` gets `Classification IN (Public, Internal)` AND `Domain = sales`
- Data-cell filter on `gold.customers`: mask `ssn`, `dob`; row-filter `country IN ('IN','US')` for `analyst_in_us`
