# Script de la démonstration finale (8 à 10 min)

**Avant la soutenance (à faire la veille, puis vérifier 15 min avant)**
```bash
docker start edugrade-control-plane          # le cluster kind (s'il a été arrêté)
kubectl -n edugrade get pods                 # backend et db en Running/Ready
kubectl -n monitoring get pods               # loki, promtail, grafana
curl http://localhost:8080/health            # {"status":"ok"}
kubectl -n monitoring get secret loki-grafana -o jsonpath='{.data.admin-password}' | base64 -d   # ne PAS afficher à l'écran
```
Onglets ouverts : http://localhost:8080 (application), http://localhost:3000 (Grafana > Dashboards > « EduGrade — Sécurité applicative »), le projet GitLab > CI/CD > Pipelines.
Plan B : `docs/evidence/` (preuves réelles) et `reports/zap-*.html`, sans s'y limiter.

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
kubectl -n edugrade run np-test --rm -it --image=busybox:1.36 --restart=Never -- nc -zv -w 3 db 5432   # doit ÉCHOUER (timeout)
kubectl get clusterpolicy                                             # Kyverno (bonus)
```

## 3. Introduire un secret fictif (1 min)
```bash
git checkout -b demo/secret
echo 'DEMO_API_TOKEN = "eg_live_DEMOx7Qk2Lp9Zr4Tv8Wn"   # valeur FICTIVE' > app/demo_config.py
git add app/demo_config.py && git commit -m "demo: ajout d'une configuration (secret fictif)"
git push -u origin demo/secret
```

## 4. Échec du pipeline (1 min)
- GitLab > Pipelines : le job **gitleaks** est rouge, `leaks found: 1`, valeur affichée `REDACTED`. Les jobs suivants (build, push, déploiement) ne s'exécutent pas.
- Expliquer la politique (`policy/SECURITY_POLICY.md`) : tolérance zéro sur les secrets.

## 5. Corriger et relancer (1 min 30)
Ordre imposé : **remplacer d'abord, nettoyer ensuite.**
```bash
./scripts/create-secrets.sh --rotate          # (si la valeur avait été utilisée : nouvelle valeur déployée)
git rm app/demo_config.py && git commit -m "demo: retrait du secret fictif"
# Le secret reste dans l'historique de la branche → on réécrit la branche (jamais poussée sur main)
git reset --hard origin/main && git push --force-with-lease origin demo/secret
```
- Pipeline vert sur la branche. Expliquer que sur `main`, il faudrait `git filter-repo` (fait pour V3, voir `docs/SECRET_ROTATION.md`).

## 6. Contrôles de sécurité principaux (1 min)
Montrer les jobs du pipeline vert : tests → Semgrep → Gitleaks → Trivy deps → build (non-root, pas de .git) → Trivy image → push → deploy-test → ZAP. Montrer le tableau avant/après dans le rapport (§6).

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
