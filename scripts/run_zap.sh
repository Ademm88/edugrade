#!/usr/bin/env bash
# DAST OWASP ZAP authentifié — UNIQUEMENT sur l'instance de test locale du groupe.
# Usage : ./scripts/run_zap.sh avant|apres [URL]
#   URL par défaut : http://localhost:8080 (kind) ; http://localhost:8000 sous Docker Compose.
set -euo pipefail
PHASE="${1:?préciser avant ou apres}"
TARGET="${2:-${TARGET:-http://localhost:8080}}"
case "$TARGET" in
  http://localhost*|http://127.0.0.1*) ;;
  *) echo "Refusé : cible hors périmètre ($TARGET). Seule l'instance locale est autorisée."; exit 1 ;;
esac
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/reports"
# Depuis le conteneur ZAP, « localhost » est le conteneur lui-même : on vise l'hôte Docker.
INNER="${TARGET/localhost/host.docker.internal}"
INNER="${INNER/127.0.0.1/host.docker.internal}"

MSYS_NO_PATHCONV=1 docker run --rm --add-host=host.docker.internal:host-gateway \
  -e SEED_PASSWORD="${SEED_PASSWORD:-Passw0rd!demo}" \
  -v "$ROOT/dast:/dast:ro" -v "$ROOT/reports:/zap/wrk:rw" \
  ghcr.io/zaproxy/zaproxy:stable bash /dast/zap_scan.sh "$INNER" "$PHASE" || RC=$?
echo "Rapports : reports/zap-$PHASE.html et reports/zap-$PHASE.json (code ${RC:-0} : 1 = faille FAIL confirmée)"
exit "${RC:-0}"
