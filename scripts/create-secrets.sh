#!/usr/bin/env bash
# Crée / fait tourner le Secret Kubernetes edugrade-secrets. Aucune valeur n'est écrite dans le dépôt
# ni affichée.
#   ./scripts/create-secrets.sh               première création (valeurs aléatoires de TEST)
#   ./scripts/create-secrets.sh --rotate      rotation de SECRET_KEY (invalide toutes les sessions)
# DB_PASSWORD est conservé s'il existe déjà : PostgreSQL ne le lit qu'à l'initialisation du volume.
# SEED_PASSWORD (mot de passe des comptes fictifs) : variable d'environnement, sinon valeur de démo.
set -euo pipefail
NS=edugrade
kubectl get ns "$NS" >/dev/null 2>&1 || kubectl apply -f "$(dirname "$0")/../k8s/00-namespace.yaml"

existing() {
  kubectl -n "$NS" get secret edugrade-secrets -o "jsonpath={.data.$1}" 2>/dev/null | base64 -d 2>/dev/null || true
}

DB_PASSWORD="$(existing DB_PASSWORD)"
[ -n "$DB_PASSWORD" ] || DB_PASSWORD="$(openssl rand -hex 16)"
SECRET_KEY="$(openssl rand -hex 32)"   # toujours renouvelée : c'est la rotation
SEED_PASSWORD="${SEED_PASSWORD:-$(existing SEED_PASSWORD)}"
SEED_PASSWORD="${SEED_PASSWORD:-Passw0rd!demo}"

kubectl -n "$NS" create secret generic edugrade-secrets \
  --from-literal=DB_PASSWORD="$DB_PASSWORD" \
  --from-literal=SECRET_KEY="$SECRET_KEY" \
  --from-literal=SEED_PASSWORD="$SEED_PASSWORD" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null

if [ "${1:-}" = "--rotate" ]; then
  kubectl -n "$NS" rollout restart deploy/backend >/dev/null
  echo "SECRET_KEY renouvelée, backend redémarré : les anciennes sessions sont invalides."
else
  echo "Secret edugrade-secrets créé/mis à jour (valeurs non affichées)."
fi
