# Fiche de contribution individuelle (Annexe B)

| Champ | À compléter |
|---|---|
| **Nom** | … |
| **Rôle(s) principal(aux)** | Projet réalisé seul : développement, DevSecOps (pipeline, politique), conteneurs et Kubernetes, tests offensifs (DAST), observabilité, rédaction du rapport. |
| **Travail réalisé** | Application Flask/PostgreSQL à deux rôles avec 5 failles volontaires (V1–V5) ; modèle de menace STRIDE ↔ OWASP ; Dockerfile multi-étapes non root, Compose durci ; pipeline GitLab CI bloquant (tests, Semgrep, Gitleaks, Trivy deps/image/secrets, déploiement de test, ZAP) et politique écrite ; rotation du secret exposé puis nettoyage de l'historique ; cluster kind + Calico, securityContext, NetworkPolicy deny-all, Secrets hors dépôt ; Kyverno (bonus) ; DAST ZAP authentifié avant/après ; Loki/Promtail/Grafana avec tableau de bord sécurité ; plan de réponse à incident ; rapport et soutenance. |
| **Commits et preuves** | `git log --oneline` : état initial vulnérable (tag `v0-vulnerable`), un commit par correction (V1/V5, V2, V3, V4), tests, en-têtes, pipeline, Kubernetes, observabilité, documentation. Preuves : `docs/evidence/avant/` et `docs/evidence/apres/` (Semgrep, Gitleaks, Trivy, ZAP, attaques, journaux), pipelines GitLab (échec puis succès). |
| **Difficulté rencontrée et résolue** | (1) Le CNI par défaut de kind n'applique pas les NetworkPolicy : création du cluster sans CNI puis installation de Calico, vérification avec un pod non autorisé. (2) ZAP doit être authentifié pour atteindre `/api/search` : connexion scriptée et injection du cookie de session via le *replacer* ZAP. (3) Le secret fictif reste dans l'historique après correction : rotation d'abord, puis réécriture avec `git filter-repo` et nouveau scan Gitleaks sur tout l'historique. (4) Les anciennes versions de gunicorn/Flask cassaient l'image durcie (pkg_resources, Decimal) : choix de versions vulnérables mais fonctionnelles pour l'état initial. |
| **Autoévaluation (/20)** | …/20 |

**Usage de l'IA :** un assistant IA (Claude, Anthropic) a été utilisé pour accélérer l'écriture de scripts, de manifestes et de documentation. Chaque élément a été relu, exécuté et vérifié sur l'environnement local du projet (tests, scans, cluster). Les résultats présentés proviennent d'exécutions réelles.
