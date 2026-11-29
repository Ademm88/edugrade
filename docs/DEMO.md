# Script de la démonstration finale (8 à 10 min)

1. **Application fonctionnelle** — `kubectl -n edugrade get pods` puis http://localhost:8080 : connexion, « Mes notes ».
2. **Conteneurs et Kubernetes** — `docker ps`, `kubectl get all -n edugrade`, `kubectl get networkpolicy -n edugrade`, montrer `securityContext` (`kubectl -n edugrade get deploy backend -o yaml | grep -A8 securityContext`) et `kubectl exec deploy/backend -- id` (uid 10001).
3. **Introduire un secret fictif** — ajouter dans un fichier : `API_TOKEN = "eg_live_DEMO0123456789abcdefgh"` (valeur fictive), commit, push sur une branche.
4. **Échec du pipeline** — montrer le job `gitleaks` rouge (valeur masquée), expliquer la politique.
5. **Corriger** — supprimer la valeur, appliquer la rotation (`docs/SECRET_ROTATION.md`), push : pipeline vert.
6. **Contrôles principaux** — Semgrep, Gitleaks, Trivy deps/image, image non-root, secrets K8s, NetworkPolicy.
7. **Test de sécurité rejoué** — `./scripts/attack_demo.sh` (ou ZAP) sur l'instance locale uniquement ; montrer le comportement avant/après correction.
8. **Journaux** — `kubectl -n edugrade logs deploy/backend | grep sqli_suspected` ou requête Loki dans Grafana.

Prévoir : un cluster déjà démarré, images chargées, un plan B (captures) en cas d'échec réseau — sans s'y limiter.
