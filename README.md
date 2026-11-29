# EduGrade — Projet DevSecOps (ING-5-SSIR)

Portail de notes **volontairement vulnérable** (données et secrets fictifs) pour démontrer une chaîne DevSecOps complète : écrire → construire → tester → livrer → déployer → observer.

## Architecture

```
Développeur ──push──> GitLab ──> Pipeline CI (tests, Semgrep, Gitleaks, Trivy deps, build, Trivy image)
                                        │ (si tout est vert)
                                        ▼
                                Registre d'images GitLab
                                        │
                                        ▼
                    Kubernetes (kind + Calico) — namespace edugrade
                    ┌──────────────┐   ┌───────────────┐
        Utilisateur─►  backend+UI   ├──►  PostgreSQL    │   NetworkPolicy : deny-all + autorisations ciblées
                    │ Flask :8000  │   │  (StatefulSet)│
                    └──────┬───────┘   └───────────────┘
                           │ logs JSON (stdout)
                           ▼
                 Promtail → Loki → Grafana (observabilité)
```

L'interface web est servie par le backend Flask (`app/static/index.html`).

## Structure du dépôt

| Chemin | Contenu |
|---|---|
| `app/` | Application Flask, `requirements.txt` (volontairement ancien) |
| `Dockerfile`, `docker-compose.yml` | Image multi-étapes non-root, exécution locale |
| `.gitlab-ci.yml`, `.gitleaks.toml`, `policy/` | Pipeline et politique de blocage |
| `k8s/` | Cluster kind, manifestes, securityContext, NetworkPolicy |
| `scripts/` | Secrets K8s, attaque de démo, DAST ZAP |
| `docs/` | STRIDE, registre des failles, rotation, incident, DAST, rapport |

## Démarrage rapide (Docker Compose — jalons 2 et 3)

```bash
cp .env.example .env            # valeurs fictives, fichier non versionné
docker compose up --build
curl http://localhost:8000/health
```

Comptes fictifs : `prof.martin` (teacher), `alice`, `bob`, `chloe` (student). Mot de passe : valeur de `SEED_PASSWORD`.

## Tests locaux

```bash
pip install pytest && pytest -q tests/
```

## Kubernetes (jalon 6)

```bash
kind create cluster --name edugrade --config k8s/kind-config.yaml
# Le CNI par défaut n'applique pas les NetworkPolicy : installer Calico
kubectl apply -f https://raw.githubusercontent.com/projectcalico/calico/v3.28.0/manifests/calico.yaml
kubectl -n kube-system rollout status ds/calico-node

docker build -t edugrade-backend:local .
kind load docker-image edugrade-backend:local --name edugrade

./scripts/create-secrets.sh                 # secrets aléatoires, jamais versionnés
kubectl apply -f k8s/00-namespace.yaml -f k8s/10-postgres.yaml -f k8s/20-backend.yaml
kubectl -n edugrade rollout status deploy/backend
kubectl apply -f k8s/30-networkpolicy.yaml  # appliquer APRÈS avoir vérifié que tout fonctionne
curl http://localhost:8080/health
```

Vérifier la segmentation : `kubectl -n edugrade run t --rm -it --image=busybox --restart=Never -- wget -T3 -qO- db:5432` doit échouer (pod sans label autorisé).

## Observabilité (jalon 7)

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm install loki grafana/loki-stack -n monitoring --create-namespace \
  --set grafana.enabled=true,promtail.enabled=true
```

Si les NetworkPolicy bloquent Promtail/Grafana, elles ne s'appliquent qu'au namespace `edugrade` : ils restent fonctionnels. Requête Grafana (Explore → Loki) :
`{namespace="edugrade"} |= "sqli_suspected"`

## Déroulé de la démonstration finale

Voir `docs/DEMO.md`.

## Limites
Un pipeline réussi ne garantit pas une sécurité totale. Les scores des outils sont donnés avec leur contexte (`policy/SECURITY_POLICY.md`).

## Déclaration d'usage de l'IA
Ce dépôt a été généré avec l'assistance de Claude (Anthropic) puis doit être relu, testé et compris par l'auteur. À déclarer dans le rapport conformément au cahier des charges.
