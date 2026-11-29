# DAST — OWASP ZAP authentifié (résultats réels)

Périmètre : uniquement l'instance locale (`http://localhost:8000` Compose, `http://localhost:8080` kind) ou le service éphémère du job CI. `scripts/run_zap.sh` refuse toute autre cible.

## Méthode
- `zap-api-scan.py` piloté par `dast/zap_scan.sh` à partir de `dast/openapi.template.yaml` (7 URL importées).
- **Authentifié** : connexion scriptée avec le compte fictif `alice`, cookie de session injecté par le *replacer* ZAP (valeur jamais affichée).
- Règles (`dast/rules.tsv`) : **FAIL** = injection SQL (40018/40019/40022), divulgation d'erreur (90022) ; **WARN** = en-têtes manquants.
- Scan borné : 10 min au total, 2 min par règle (`scanner.maxScanDurationInMins`, `maxRuleDurationInMins`).

## Résultats

| Alerte | Faille | Avant (`v0-vulnerable`) | Après (1.0.1, kind) |
|---|---|---|---|
| SQL Injection (40018) | V1 | **FAIL** — `/api/search?q='` | PASS |
| Server Error 500 (100000) | V5 | erreur SQL + requête renvoyées | 1 cas (octet NUL) : message générique ; durci en 400 dans 1.0.2 |
| X-Content-Type-Options (10021) | config. | 4 URL | absente |
| Cross-Origin-Resource-Policy (90004) | config. | 4 URL | absente |
| **Bilan** | | **1 FAIL · 5 WARN · 115 PASS** | **0 FAIL · 3 WARN · 113 PASS** |

Rapports : `docs/evidence/avant/zap-avant.{html,json}`, `docs/evidence/apres/zap-apres.{html,json}`, résumés `zap-summary.txt`.
En CI : job « 8-9 · déploiement de test + DAST ZAP » vert sur la version corrigée (artefact `zap-report`).

## Limites
- ZAP ne voit pas l'IDOR (V2) : faille de logique, prouvée par `scripts/attack_demo.sh` et les tests.
- Le scan ne couvre que ce que décrit l'OpenAPI ; « HTTP Only Site » rappelle l'absence de TLS en local.
