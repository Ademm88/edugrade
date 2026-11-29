#!/usr/bin/env bash
# Exécuté DANS le conteneur ghcr.io/zaproxy/zaproxy:stable (en local via scripts/run_zap.sh, en CI via le job dast).
# 1) se connecte comme l'étudiant fictif alice pour obtenir un cookie de session,
# 2) injecte ce cookie dans toutes les requêtes ZAP (replacer),
# 3) lance un scan API actif à partir de la description OpenAPI.
# Code retour : 1 si une règle FAIL de dast/rules.tsv est déclenchée (injection SQL, erreur divulguée).
set -euo pipefail
TARGET="${1:?URL cible}"
PHASE="${2:-scan}"
SRC="$(cd "$(dirname "$0")" && pwd)"
WRK=/zap/wrk
mkdir -p "$WRK"

sed "s#__TARGET__#${TARGET}#" "$SRC/openapi.template.yaml" > "$WRK/openapi.yaml"
cp "$SRC/rules.tsv" "$WRK/rules.tsv"

COOKIE="$(TARGET="$TARGET" PW="${SEED_PASSWORD:-Passw0rd!demo}" python3 - <<'PY'
import json, os, urllib.request
req = urllib.request.Request(os.environ["TARGET"] + "/login",
    data=json.dumps({"username": "alice", "password": os.environ["PW"]}).encode(),
    headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req, timeout=10)
cookie = resp.headers.get("Set-Cookie", "").split(";")[0]
if not cookie.startswith("session="):
    raise SystemExit("connexion impossible : pas de cookie de session")
print(cookie)
PY
)"
echo "Session obtenue pour alice (valeur non affichée)."

R="replacer.full_list(0)"
set +e
zap-api-scan.py -t "$WRK/openapi.yaml" -f openapi -c rules.tsv -I \
  -r "zap-$PHASE.html" -J "zap-$PHASE.json" \
  -z "-config scanner.maxScanDurationInMins=10 -config scanner.maxRuleDurationInMins=2 \
      -config $R.description=auth -config $R.enabled=true -config $R.matchtype=REQ_HEADER \
      -config $R.matchstr=Cookie -config $R.regex=false -config $R.replacement=$COOKIE"
RC=$?
set -e
echo "ZAP terminé (code $RC). Rapports : zap-$PHASE.html / zap-$PHASE.json"
exit $RC
