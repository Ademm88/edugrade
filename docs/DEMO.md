# Script de la démonstration finale (8 à 10 min)

**Avant la soutenance (à faire la veille, puis vérifier 15 min avant)**
```bash
docker start edugrade-control-plane          # le cluster kind (s'il a été arrêté)
kubectl -n edugrade get pods                 # backend et db en Running/Ready
kubectl -n monitoring get pods               # loki, promtail, grafana
curl http://localhost:8080/health            # {"status":"ok"}
kubectl -n monitoring get secret loki-grafana -o jsonpath='{.data.admin-password}' | base64 -d   # ne PAS afficher à l'écran
```
Onglets ouverts : http://localhost:8080 (application), http://localhost:3000 (Grafana > Dashboards > « EduGrade — Sécurité applicative »), https://github.com/Ademm88/edugrade/actions (pipelines).
Plan B : la vidéo `docs/demo/demo-edugrade.webm` (démo complète enregistrée) et les preuves `docs/evidence/`.

---

## 1. Application fonctionnelle (1 min)
- http://localhost:8080 : connexion `alice` → « Mes notes » ; connexion `prof.martin` → lecture de toutes les notes.

## 2. Conteneurs et déploiement Kubernetes (1 min 30)
```bash
kubectl get nodes
kubectl -n edugrade get all
kubectl -n edugrade exec deploy/backend -- id                       # uid=10001(app) : pas root
kubectl -n edugrade get deploy backend -o jsonpath='{.spec.template.spec.containers[0].securityContext}'; echo
kubectl -n edugrade get networkpolicy
kubectl -n edugrade run intrus --rm -i --restart=Never --image=edugrade-backend:1.0.2 --labels=app=intrus -- python -c "import socket;socket.create_connection(('db',5432),3)"   # doit ÉCHOUER
kubectl get validatingpolicies                                        # Kyverno (bonus)
```

## 3. Introduire un secret fictif (1 min)
```bash
git checkout -b demo/secret2
echo 'DEMO_API_TOKEN = "eg_live_DEMOx7Qk2Lp9Zr4Tv8Wn"   # valeur FICTIVE' > app/demo_config.py
git add app/demo_config.py && git commit -m "demo: secret fictif"
git push -u origin demo/secret2
```

## 4. Échec du pipeline (1 min)
- https://github.com/Ademm88/edugrade/actions : le job **3 · secrets Gitleaks** est rouge (`leaks found: 1`, valeur `REDACTED`) ; build, analyse d'image, publication GHCR et DAST sont **skipped**.
- Déjà fait une fois pour preuve : exécution « demo: ajout d'une configuration contenant un secret fictif » (#5).
- Expliquer la politique (`policy/SECURITY_POLICY.md`) : tolérance zéro sur les secrets.

## 5. Corriger et relancer (1 min 30)
Ordre imposé : **remplacer d'abord, nettoyer ensuite.**
```bash
./scripts/create-secrets.sh --rotate          # si la valeur avait servi : nouvelle valeur déployée d'abord
git checkout main
git push origin --delete demo/secret2         # la branche (et le secret) disparaît du dépôt
git branch -D demo/secret2
```
- Montrer le dernier pipeline de `main` : **tout est vert** (8 jobs, jusqu'au DAST ZAP).
- Raconter aussi le blocage réel : le 1er pipeline a été arrêté par Trivy (CVE HIGH libzstd1), corrigé par les mises à jour Debian du Dockerfile.

## 6. Contrôles de sécurité principaux (1 min)
Montrer les jobs du pipeline vert : tests → Semgrep → Gitleaks → Trivy deps → build (non-root, pas de .git) → Trivy image → publication GHCR → déploiement de test + ZAP. Montrer le tableau avant/après dans le rapport (§6).

## 7. Rejouer un test de sécurité, uniquement sur notre instance (1 min)
```bash
./scripts/attack_demo.sh http://localhost:8080
```
Attendu : [2] injection → `[]` ; [3] IDOR → `{"error":"introuvable"}` ; [4] → message générique. Optionnel : `./scripts/run_zap.sh apres` (environ 5 min, à lancer avant la séance).

## 8. L'événement dans les journaux et la supervision (1 min)
```bash
kubectl -n edugrade logs deploy/backend --since=5m | grep -E "sqli_suspected|access_denied"
```
Grafana : les compteurs « Injections SQL suspectées » et « Accès refusés » passent au rouge ; le panneau journal affiche la ligne JSON (utilisateur, IP, chemin, sans secret).
Expliquer le plan : détecter → contenir → éradiquer → rétablir → enseignements (`docs/INCIDENT_RESPONSE.md`).
