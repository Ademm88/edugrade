# EduGrade — Projet DevSecOps (ING-5-SSIR)

Portail de notes **volontairement vulnérable au départ** (tag `v0-vulnerable`), puis corrigé et sécurisé sur tout son cycle de vie : écrire → construire → tester → livrer → déployer → observer. Données, comptes et secrets **fictifs**. Tests offensifs **uniquement** sur l'instance locale du projet.

## Architecture

```
Développeur ──push──> GitHub ──> GitHub Actions (pipeline bloquant ; variante GitLab CI fournie)
   tests → Semgrep → Gitleaks → Trivy deps → build (non-root, sans .git) → Trivy image (vulns + secrets)
   → push registre → déploiement de test (services) → DAST OWASP ZAP authentifié
                                        │ (seulement si tout est vert)
                                        ▼
                              Registre d'images GHCR
                                        ▼
        Kubernetes kind + Calico — namespace edugrade (Pod Security baseline, Kyverno)
        Utilisateur ─:8080─► backend + UI Flask (uid 10001, rootfs RO) ──5432──► PostgreSQL (uid 70)
                             NetworkPolicy : deny-all + autorisations ciblées
                                        │ journaux JSON (stdout, sans secret)
                                        ▼
                      Promtail → Loki → Grafana :3000 (tableau de bord sécurité)
```

## Structure du dépôt

| Chemin | Contenu |
|---|---|
| `app/` | Application Flask, détection `sqli_suspected`, dépendances |
| `tests/` | 11 tests (non-régression V1, V2, V5, en-têtes, détection) |
| `Dockerfile`, `docker-compose.yml`, `.dockerignore` | Image 3 étapes non-root, exécution locale durcie |
| `.gitlab-ci.yml`, `.gitleaks.toml`, `policy/SECURITY_POLICY.md` | Pipeline et politique de blocage justifiée |
| `k8s/` | Cluster kind, base, backend, NetworkPolicy, Kyverno (bonus) |
| `observability/` | Loki/Promtail/Grafana (helm) et tableau de bord |
| `dast/`, `scripts/run_zap.sh` | DAST ZAP authentifié (OpenAPI + règles FAIL/WARN) |
| `scripts/` | Secrets K8s (création/rotation), attaques de démonstration |
| `docs/` | STRIDE, registre des failles, rotation, incident, DAST, démo, contribution, **rapport** (`docs/rapport/`) |
| `docs/evidence/` | Preuves réelles avant/après (scans, attaques, cluster, ZAP) |

## Historique Git = preuve avant/après

```bash
git log --oneline              # état initial vulnérable puis un commit par correction
git diff v0-vulnerable HEAD -- app/app.py
```

## 1. Docker Compose (jalons 2-3)

```bash
cp .env.example .env            # valeurs fictives, fichier non versionné
docker compose up --build -d
curl http://localhost:8000/health
docker compose --profile test run --rm tests     # tests dans l'étape « test » de l'image
```
Comptes fictifs : `prof.martin` (enseignant), `alice`, `bob`, `chloe` (étudiants). Mot de passe : `SEED_PASSWORD`.

## 2. Pipeline CI/CD (jalons 4-5)

**GitHub Actions** : `.github/workflows/devsecops.yml` (onglet *Actions* du dépôt). Secrets optionnels (Settings > Secrets and variables > Actions) : `DB_PASSWORD`, `SECRET_KEY`, `SEED_PASSWORD` ; à défaut, l'instance de test reçoit des valeurs aléatoires masquées (`::add-mask::`). L'image n'est publiée sur GHCR que depuis `main`, après tous les contrôles.

**Variante GitLab CI** : `.gitlab-ci.yml` (variables CI/CD *Masked + Protected*, mêmes noms).

Échec démontrable : un secret fictif `eg_live_…` poussé fait échouer `gitleaks` (voir `docs/DEMO.md`).

## 3. Kubernetes (jalon 6)

```bash
kind create cluster --name edugrade --config k8s/kind-config.yaml
kubectl apply -f https://raw.githubusercontent.com/projectcalico/calico/v3.28.0/manifests/calico.yaml
kubectl -n kube-system rollout status ds/calico-node

docker build --target runtime -t edugrade-backend:1.0.1 .
kind load docker-image edugrade-backend:1.0.1 --name edugrade

./scripts/create-secrets.sh                      # Secret aléatoire, jamais versionné ni affiché
kubectl apply -f k8s/00-namespace.yaml -f k8s/10-postgres.yaml -f k8s/20-backend.yaml
kubectl -n edugrade rollout status deploy/backend
curl http://localhost:8080/health
kubectl apply -f k8s/30-networkpolicy.yaml       # puis vérifier que l'application fonctionne toujours

# Segmentation : un pod non autorisé ne joint pas la base (timeout attendu)
kubectl -n edugrade run np-test --rm -it --image=busybox:1.36 --restart=Never -- nc -zv -w 3 db 5432

# Bonus Kyverno
helm repo add kyverno https://kyverno.github.io/kyverno/
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --wait
kubectl apply -f k8s/40-kyverno-policies.yaml
```

Rotation de la clé de session : `./scripts/create-secrets.sh --rotate`.

## 4. Observabilité (jalon 7)

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm install loki grafana/loki-stack -n monitoring --create-namespace -f observability/loki-stack-values.yaml --wait
./observability/make-dashboard-configmap.sh
# Grafana : http://localhost:3000 (admin ; mot de passe dans le secret loki-grafana, ne pas l'afficher en public)
./scripts/attack_demo.sh http://localhost:8080   # attaque fictive → événements sqli_suspected / access_denied
```
Requête Loki : `{namespace="edugrade"} | json | event="sqli_suspected"`.

## 5. DAST (jalon 7)

```bash
./scripts/run_zap.sh avant http://localhost:8000   # image vulnérable (v0-vulnerable)
./scripts/run_zap.sh apres http://localhost:8080   # application corrigée déployée sur kind
```
Résultats : `docs/DAST.md`, rapports dans `reports/`.

## Démonstration finale
`docs/DEMO.md` (8 étapes du cahier des charges, commandes exactes).

## Limites
Un pipeline vert ne garantit pas une sécurité totale (l'IDOR n'est vu par aucun scanner) ; les scores sont présentés avec leur contexte (`policy/SECURITY_POLICY.md`, rapport §11).

## Déclaration d'usage de l'IA
Développé avec l'assistance de Claude (Anthropic). Chaque élément a été relu, exécuté et vérifié par l'auteur ; les résultats présentés proviennent d'exécutions réelles.
