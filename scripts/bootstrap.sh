#!/usr/bin/env bash
set -euo pipefail

if ! command -v tflocal >/dev/null; then
  echo "Installing terraform-local..."
  pip install terraform-local
fi
if ! command -v awslocal >/dev/null; then
  echo "Installing awscli-local..."
  pip install awscli-local
fi

echo "Waiting for LocalStack..."
for _ in {1..60}; do
  if curl -sf http://localhost:4566/_localstack/health >/dev/null; then
    echo "LocalStack is up."
    break
  fi
  sleep 2
done

cd infra/terraform
tflocal init -upgrade
tflocal apply -auto-approve
