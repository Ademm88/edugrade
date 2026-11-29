# Politique de blocage du pipeline

Appliquée à l'identique par `.github/workflows/devsecops.yml` (GitHub Actions, pipeline utilisé) et `.gitlab-ci.yml` (variante GitLab CI). Chaque job dépend du précédent : un contrôle en échec arrête la chaîne.

| Contrôle | Outil | Le pipeline échoue si… | Justification |
|---|---|---|---|
| Secrets | Gitleaks (`--redact`) | au moins un secret détecté (règles par défaut + `eg_live_…`) | Un secret commité est compromis dès le push : tolérance zéro. |
| SAST | Semgrep (p/python, p/flask, p/owasp-top-ten) | au moins une découverte de sévérité **ERROR** | Les ERROR correspondent aux failles exploitables (injection, etc.). Les WARNING sont suivies sans bloquer, pour limiter les faux positifs. |
| Dépendances | Trivy `fs` | vulnérabilité **CRITICAL**, ou **HIGH** avec correctif disponible | Une dépendance corrigeable doit être mise à jour. `--ignore-unfixed` évite de bloquer sur ce qu'on ne peut pas corriger. |
| Image | Trivy `image` | **CRITICAL** ou **HIGH** corrigeable dans l'image finale | L'image embarque l'OS de base et les paquets : mêmes critères. |
| Image (secrets, root) | Trivy `--scanners secret` + contrôles `build-image` | secret embarqué dans une couche, utilisateur uid 0, présence de `.git`/`.env` | Exigence 4.1 : l'image est distribuée, tout ce qu'elle contient est public. |
| Publication | GitLab CI `needs` | tout job précédent en échec | Aucune image non contrôlée n'atteint le registre. |
| Déploiement de test | `deploy-test` | l'instance ne répond pas sur `/health` ou la connexion fictive échoue | On ne lance pas de DAST sur une application cassée. |
| DAST | OWASP ZAP (`dast/rules.tsv`) | alerte **FAIL** : injection SQL (40018/40019/40022), divulgation d'erreur (90022) | Failles confirmées dynamiquement = exploitables. Les en-têtes manquants sont **WARN** (durcissement, pas exploitation directe). |

## Limites assumées
- Un pipeline vert ne garantit pas l'absence de failles (logique métier, IDOR, configuration d'exécution non vus par le SAST).
- Les scores CVSS sont donnés hors contexte : une CVE « HIGH » dans une fonction non utilisée est moins urgente.
- Les faux positifs et faux négatifs existent pour chaque outil ; le DAST et la revue manuelle complètent.

## Exceptions
Toute exception (ex. `.trivyignore`) doit citer la CVE, la justification et une date de réexamen.
