#!/usr/bin/env bash
# Publie le tableau de bord dans Grafana (sidecar : ConfigMap avec le label grafana_dashboard=1).
set -euo pipefail
cd "$(dirname "$0")"
kubectl -n monitoring create configmap edugrade-dashboard --from-file=edugrade-dashboard.json \
  --dry-run=client -o yaml | kubectl label --local -f - grafana_dashboard=1 -o yaml | kubectl apply -f -
