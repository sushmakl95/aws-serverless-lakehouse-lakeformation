# Architecture — End-to-End Sequence Flows

This document captures every runtime flow in the platform as a **mermaid sequence diagram** renderable natively on GitHub. For the component-level overview see the top-of-repo [README](../README.md).

---

## 1. End-to-end ingest → transform → serve (happy path)

```mermaid
sequenceDiagram
    autonumber
    actor Client as External Client
    participant APIGW as API Gateway
    participant L1 as Lambda<br/>api_gateway_ingest
    participant SM as Secrets Manager
    participant S3B as S3 Bronze
    participant EB as EventBridge Bus
    participant L5 as Lambda<br/>s3_event_validator
    participant SQS as SQS Validation Queue
    participant L6 as Lambda<br/>sqs_batch_processor
    participant SFN as Step Functions
    participant G1 as Glue: bronze→silver
    participant G2 as Glue: silver→gold
    participant ICE as Iceberg Tables
    participant ATH as Athena
    participant RS as Redshift-compat PG
    participant SNS as SNS Topic
    participant SUP as Superset

    Client->>+APIGW: POST /orders (JSON)
    APIGW->>+L1: invoke
    L1->>SM: GetSecretValue(api_hmac_key)
    SM-->>L1: secret
    L1->>L1: validate HMAC signature
    L1->>S3B: PutObject(bronze/orders/YYYY/MM/DD/uuid.json)
    S3B-->>L1: ETag
    L1-->>-APIGW: 202 Accepted
    APIGW-->>-Client: 202 Accepted {job_id}

    S3B->>EB: S3:ObjectCreated event
    EB->>+L5: invoke (detail filter)
    L5->>S3B: GetObject + schema validate
    alt valid
        L5->>SQS: SendMessage(batch_ref)
    else invalid
        L5->>SQS: SendMessage(DLQ, reason)
    end
    L5-->>-EB: ok

    SQS->>+L6: poll batch
    L6->>SFN: StartExecution(ingestion_pipeline)
    L6-->>-SQS: delete batch

    SFN->>SFN: Choice: record_count > threshold?
    par parallel branch A
        SFN->>+G1: glue:StartJobRun(bronze_to_silver)
        G1->>S3B: read bronze JSON
        G1->>ICE: write Iceberg silver (partitioned by ds)
        G1-->>-SFN: SUCCEEDED
    and parallel branch B
        SFN->>SFN: Wait 30s (Lake Formation permission warmup)
    end
    SFN->>+G2: glue:StartJobRun(silver_to_gold)
    G2->>ICE: read silver + dimension joins
    G2->>ICE: MERGE INTO gold_orders_daily
    G2-->>-SFN: SUCCEEDED
    SFN->>ATH: StartQueryExecution(refresh mv_sales_360)
    ATH->>ICE: query result → S3 results
    SFN->>RS: COPY gold_orders_daily FROM s3
    SFN->>SNS: Publish(pipeline_complete)
    SNS-->>SUP: webhook refresh dataset
    SUP->>RS: SELECT * FROM gold_orders_daily
    SUP-->>-Client: dashboard refreshed
```

---

## 2. Streaming ingest via Kinesis + Firehose

```mermaid
sequenceDiagram
    autonumber
    participant Producer as Upstream Producer
    participant KDS as Kinesis Data Stream
    participant L4 as Lambda<br/>kinesis_consumer
    participant DDB as DynamoDB<br/>(dedup table)
    participant FH as Kinesis Firehose
    participant S3B as S3 Bronze
    participant EB as EventBridge

    loop per record (shard iterator)
        Producer->>KDS: PutRecord(partition_key, payload)
        KDS->>+L4: invoke with batch of records
        L4->>DDB: ConditionalPut(record_hash) [idempotency]
        alt duplicate
            L4->>L4: skip
        else new
            L4->>FH: PutRecordBatch(enriched)
        end
        L4-->>-KDS: checkpoint
    end
    FH->>S3B: flush (buffer 60s / 5MB) as parquet
    S3B->>EB: ObjectCreated event
```

---

## 3. DynamoDB CDC fan-out via Streams

```mermaid
sequenceDiagram
    autonumber
    participant App as OLTP App
    participant DDB as DynamoDB Table
    participant STR as DDB Stream
    participant L3 as Lambda<br/>ddb_stream_router
    participant S3B as S3 Bronze
    participant SNS as SNS Topic
    participant DLQ as SQS DLQ

    App->>DDB: PutItem / UpdateItem / DeleteItem
    DDB->>STR: new image + old image
    STR->>+L3: invoke (batch, MaximumRecordAgeInSeconds=3600)
    loop per record
        L3->>L3: classify op (INSERT/MODIFY/REMOVE)
        L3->>S3B: PutObject(bronze/cdc/table=orders/ds=.../op.jsonl)
        L3->>SNS: Publish(cdc_event) for downstream subscribers
    end
    alt unrecoverable
        L3->>DLQ: send failed records (bisect on retry)
    end
    L3-->>-STR: checkpoint
```

---

## 4. Step Functions state diagram (ingestion_pipeline.asl.json)

```mermaid
stateDiagram-v2
    [*] --> ValidateInput
    ValidateInput --> PartitionByVolume: ok
    ValidateInput --> NotifyBadRequest: fail
    PartitionByVolume --> SmallBatchPath: records < 10k
    PartitionByVolume --> LargeBatchPath: records >= 10k
    state SmallBatchPath {
        [*] --> BronzeToSilverSmall
        BronzeToSilverSmall --> [*]
    }
    state LargeBatchPath {
        [*] --> MapOverPartitions
        MapOverPartitions --> [*]
        state MapOverPartitions {
            [*] --> BronzeToSilverChunk
            BronzeToSilverChunk --> [*]
        }
    }
    SmallBatchPath --> SilverToGold
    LargeBatchPath --> SilverToGold
    SilverToGold --> RefreshAthenaMV
    RefreshAthenaMV --> CopyToRedshift
    CopyToRedshift --> PublishSuccess
    NotifyBadRequest --> [*]
    PublishSuccess --> [*]

    SilverToGold --> CatchAndAlert: error
    BronzeToSilverChunk --> CatchAndAlert: error
    CatchAndAlert --> [*]
```

---

## 5. Lake Formation governance flow

```mermaid
sequenceDiagram
    autonumber
    participant Analyst as Data Analyst (IAM role)
    participant LF as Lake Formation
    participant IAM as IAM
    participant ATH as Athena
    participant GLUE as Glue Catalog
    participant ICE as Iceberg/S3

    Analyst->>ATH: StartQueryExecution<br/>SELECT * FROM gold.orders
    ATH->>LF: GetDataAccess(principal=Analyst, resource=gold.orders)
    LF->>IAM: evaluate IAM + LF-tags
    LF->>LF: apply data-cell filter<br/>(country IN ('IN','US'))
    LF->>LF: apply column mask (ssn → NULL)
    LF-->>ATH: temp credentials + filtered view
    ATH->>GLUE: GetTable(gold.orders)
    ATH->>ICE: read parquet with LF creds
    ICE-->>ATH: filtered rows
    ATH-->>Analyst: masked, filtered result set
    ATH->>LF: audit log (CloudTrail + LF event)
```

---

## 6. Backfill orchestration (nested state machine)

```mermaid
sequenceDiagram
    autonumber
    actor Ops as Platform Ops
    participant EBR as EventBridge Rule (scheduled)
    participant BF as SFN: backfill_pipeline
    participant ING as SFN: ingestion_pipeline (child)
    participant G3 as Glue: compaction
    participant ICE as Iceberg

    Ops->>EBR: cron(0 3 * * ? *)
    EBR->>+BF: StartExecution({date_from, date_to})
    BF->>BF: generate date array via Map state
    par per date (concurrency=5)
        BF->>+ING: StartExecution.sync2(date=D)
        ING-->>-BF: OUTPUT
    end
    BF->>+G3: StartJobRun(compaction)
    G3->>ICE: rewrite data files<br/>expire snapshots
    G3-->>-BF: SUCCEEDED
    BF-->>-EBR: complete
```

---

## 7. Secrets and config flow

```mermaid
flowchart LR
    DEV[developer/CI] -->|terraform apply| SM[Secrets Manager]
    SM -->|layer env| L1[Lambda api_gateway_ingest]
    SM -->|glue connection| G1[Glue Job]
    LF[Lake Formation LF-tags] -->|grant| IAMR[Role: glue_exec]
    LF -->|grant| IAMA[Role: analyst_ro]
    IAMR --> G1
    IAMA --> ATH[Athena]
    SSM[SSM Parameter Store] -->|non-secret config| L1
    SSM --> G1
```
