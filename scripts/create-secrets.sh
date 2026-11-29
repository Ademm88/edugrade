#!/usr/bin/env bash
# Crée le Secret Kubernetes avec des valeurs aléatoires de TEST. Rien n'est écrit dans le dépôt.
set -euo pipefail
NS=edugrade
kubectl get ns "$NS" >/dev/null 2>&1 || kubectl apply -f "$(dirname "$0")/../k8s/00-namespace.yaml"

DB_PASSWORD="$(openssl rand -hex 16)"
SECRET_KEY="$(openssl rand -hex 32)"

kubectl -n "$NS" create secret generic edugrade-secrets \
  --from-literal=DB_PASSWORD="$DB_PASSWORD" \
  --from-literal=SECRET_KEY="$SECRET_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -

echo "Secret edugrade-secrets créé/mis à jour (valeurs non affichées)."
