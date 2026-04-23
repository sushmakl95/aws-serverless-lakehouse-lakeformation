# aws-serverless-lakehouse-lakeformation

Production-grade, **event-driven serverless lakehouse** built on AWS with Terraform IaC, six distinct Lambda trigger patterns, multi-branch Step Functions orchestration, Glue PySpark transforms, Apache Iceberg tables, Lake Formation governance, and an Apache Superset BI layer.

Runs **end-to-end on LocalStack** at **zero dollar cost**, with every production service (Redshift, Lake Formation, Glue, Athena) represented with real Terraform + JSON/YAML configs. CI uses `moto` for hermetic unit tests — green on first push.

![CI](https://github.com/sushmakl95/aws-serverless-lakehouse-lakeformation/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-informational)

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources["🌐 Sources"]
        API[REST API Gateway]
        SCHED[EventBridge Scheduler]
        EXT[External SaaS Webhook]
        OLTP[(DynamoDB OLTP)]
        STREAM[Kinesis Data Stream]
    end

    subgraph Ingest["🟫 Bronze / Landing"]
        L1[Lambda: api_gateway_ingest]
        L2[Lambda: eventbridge_scheduler]
        L3[Lambda: ddb_stream_router]
        L4[Lambda: kinesis_consumer]
        FIREHOSE[Kinesis Firehose]
        S3B[(S3 Bronze Bucket)]
    end

    subgraph Validate["✅ Validation"]
        EV[EventBridge Bus]
        L5[Lambda: s3_event_validator]
        SQS[SQS Validation Queue]
        DLQ[SQS DLQ]
        L6[Lambda: sqs_batch_processor]
    end

    subgraph Orchestrate["🎯 Orchestration"]
        SFN[Step Functions State Machine<br/>Map + Parallel + Choice + Catch/Retry]
    end

    subgraph Transform["🟪 Silver + Gold"]
        G1[Glue PySpark<br/>bronze → silver]
        G2[Glue PySpark<br/>silver → gold]
        G3[Glue PySpark<br/>compaction + Z-order]
        ICE[(Apache Iceberg Tables<br/>S3 + Nessie REST catalog)]
    end

    subgraph Serve["📊 Serve + Govern"]
        ATH[Athena Workgroup]
        RS[(Redshift-compatible<br/>Postgres warehouse)]
        LF[Lake Formation<br/>Permissions + Tag-based AC]
        SM[Secrets Manager]
        SNS[SNS Topic]
        SUP[Apache Superset]
    end

    API --> L1 --> S3B
    SCHED --> L2 --> S3B
    EXT --> L1
    OLTP -. stream .-> L3 --> S3B
    STREAM --> L4 --> FIREHOSE --> S3B
    S3B -. event .-> EV --> L5
    L5 -->|valid| SQS --> L6 --> SFN
    L5 -->|invalid| DLQ
    SFN --> G1 --> ICE
    SFN --> G2 --> ICE
    SFN -. schedule .-> G3
    ICE --> ATH --> RS --> SUP
    LF -. governs .-> ICE
    LF -. governs .-> ATH
    SM -. creds .-> L1
    SM -. creds .-> G1
    SFN -. notify .-> SNS
```

See [`docs/architecture.md`](docs/architecture.md) for full **sequence diagrams** covering each ingest path, the Step Functions state diagram, and governance flow.

---

## Tech highlights

| Layer | Technologies |
|---|---|
| **Compute** | AWS Lambda (6 trigger patterns), AWS Glue 4.0 PySpark jobs, Apache Iceberg (PyIceberg) |
| **Orchestration** | Step Functions (Map, Parallel, Choice, Wait, nested SM), EventBridge (bus + scheduler) |
| **Storage** | S3 (bronze/silver/gold), DynamoDB, Iceberg on S3, Redshift-compatible Postgres |
| **Streaming** | Kinesis Data Streams + Firehose, DynamoDB Streams, SQS + DLQ |
| **Query** | Athena workgroup + result config, Redshift SQL scripts, Trino-ready Iceberg REST |
| **Governance** | Lake Formation (tag-based AC, LF-tags, data-cell filters), Secrets Manager, IAM least-privilege |
| **IaC** | Terraform (HCL) + **Terraform CDK (Python)** parallel implementations, `terraform-local` provider shim |
| **CI/CD** | GitHub Actions (required: lint + moto unit tests), Jenkinsfile, `.gitlab-ci.yml` mirror |
| **BI / Semantic** | Apache Superset dashboards + YAML datasets, Tableau/PowerBI export spec |
| **Observability** | CloudWatch Logs, X-Ray config, Structured JSON logs, OpenLineage emitter hooks |

---

## Quickstart

```bash
make install          # install Python + dev deps
make lint             # ruff + black --check
make test             # pytest with moto (no docker needed)
make compose-up       # start LocalStack + Postgres + Superset
make tf-apply         # terraform apply against LocalStack
make seed             # load sample orders data
make invoke-pipeline  # kick Step Functions execution
make superset         # open http://localhost:8088
make ci               # full CI pipeline locally (must match GH Actions)
```

---

## Project layout

```
aws-serverless-lakehouse-lakeformation/
├── .github/workflows/ci.yml          # required CI: lint + moto unit tests
├── .gitlab-ci.yml                    # mirror for GitLab users
├── Jenkinsfile                       # Jenkins pipeline parity
├── Makefile                          # canonical commands
├── docker-compose.yml                # LocalStack + Postgres + Superset + Nessie
├── docs/
│   ├── architecture.md               # mermaid sequence + state diagrams
│   ├── design-decisions.md           # ADRs
│   ├── runbook.md                    # on-call procedures
│   └── services.md                   # service-by-service deep dive
├── infra/
│   ├── terraform/                    # HCL: S3, Lambda, SFN, Glue, Kinesis, LF, SM, IAM
│   ├── terraform-cdk/                # Python CDK parity
│   └── localstack/init-hooks/        # bootstrap script for LocalStack services
├── src/
│   ├── lambdas/                      # 6 handlers + shared commons
│   ├── glue_jobs/                    # 3 PySpark jobs (bronze→silver→gold + compaction)
│   ├── stepfunctions/                # 3 ASL state machines
│   ├── iceberg/                      # PyIceberg catalog helpers
│   └── superset/                     # dashboards + datasets
├── tests/
│   ├── unit/                         # moto-based, hermetic
│   └── integration/                  # LocalStack-based, optional workflow
├── scripts/                          # bootstrap / seed / deploy / destroy
├── configs/                          # LF permissions, Iceberg schemas, Athena queries
└── data/samples/                     # seed data
```

---

## Zero-cost posture

| Production service | Local substitute | Prod config kept in repo? |
|---|---|---|
| AWS (all) | LocalStack Community + moto | ✅ `infra/terraform/` is production-ready |
| Redshift | Postgres 15 (SQL-compatible) | ✅ `configs/redshift/` with `DISTSTYLE/SORTKEY` scripts |
| Lake Formation | IAM + bucket policies on LocalStack | ✅ `configs/lake_formation_permissions.yaml` |
| Tableau / Power BI | Apache Superset | ✅ `src/superset/dashboards/*.json` as portable spec |

See [`docs/design-decisions.md`](docs/design-decisions.md) for the full justification matrix.

---

## License

MIT. See [LICENSE](LICENSE).
