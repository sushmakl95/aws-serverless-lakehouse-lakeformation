#!/usr/bin/env bash
set -euo pipefail
cd infra/terraform
tflocal destroy -auto-approve
