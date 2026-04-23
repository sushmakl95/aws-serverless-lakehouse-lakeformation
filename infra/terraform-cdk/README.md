# Terraform CDK (Python) — parity implementation

This directory mirrors `infra/terraform/` programmatically using [CDKTF](https://developer.hashicorp.com/terraform/cdktf) Python.

The HCL version in `infra/terraform/` is the **source of truth**; CI validates HCL only. CDKTF is provided for recruiters/reviewers to see both IaC styles.

## Quickstart

```bash
pip install cdktf cdktf-cli
cdktf init --template=python-local --local
cdktf get
cdktf deploy   # targets LocalStack when AWS_ENDPOINT_URL is set
```

## Structure

```
main.py             # CDKTF stack: instantiates the same resources
cdktf.json          # CDKTF config
requirements.txt    # Python deps
```

The stack intentionally composes the same resources (S3 buckets, IAM, Lambda, SFN, Glue, SQS, SNS, DynamoDB, Kinesis, EventBridge, Secrets Manager) as `infra/terraform/*.tf` — file names map 1:1.
