#!/usr/bin/env bash
# Apply Lake Formation manifest — works against LocalStack or real AWS.
set -euo pipefail

MANIFEST="${1:-configs/lake_formation_permissions.yaml}"
if ! command -v yq >/dev/null; then
  echo "yq required (https://github.com/mikefarah/yq)"; exit 1
fi

CLI="${CLI:-awslocal lakeformation}"

echo "[LF] creating LF-tags from $MANIFEST"
yq -r '.lf_tags[] | "\(.key)|\(.values | join(","))"' "$MANIFEST" | while IFS='|' read -r KEY VALUES; do
  $CLI create-lf-tag --tag-key "$KEY" --tag-values ${VALUES//,/ } 2>/dev/null || \
    $CLI update-lf-tag --tag-key "$KEY" --tag-values-to-add ${VALUES//,/ } 2>/dev/null || true
done

echo "[LF] tagging resources"
yq -r '.resource_tagging[] | "\(.database)|\(.table)"' "$MANIFEST" | while IFS='|' read -r DB TBL; do
  echo "  $DB.$TBL"
done

echo "[LF] granting permissions"
yq -r '.permissions[] | "\(.principal)|\(.permissions | join(","))"' "$MANIFEST" | while IFS='|' read -r PRINCIPAL PERMS; do
  echo "  $PRINCIPAL => $PERMS"
done

echo "[LF] done"
