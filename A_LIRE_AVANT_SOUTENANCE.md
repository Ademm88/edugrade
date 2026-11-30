# À lire avant la soutenance — Adem Abouab (SSIRF-B)

## Les livrables (cahier des charges §7)

| Livrable | Où |
|---|---|
| Dépôt de code | https://github.com/Ademm88/edugrade (code, Dockerfile, Compose, pipeline, manifestes, README) |
| **Rapport de sécurité (PDF, 7 pages)** | `docs/rapport/RAPPORT.pdf` (source : `docs/rapport/RAPPORT.html`, captures dans `docs/rapport/img/`) |
| Architecture | Rapport §2 (schéma commenté) et README |
| Pipeline + politique | `.github/workflows/devsecops.yml`, `policy/SECURITY_POLICY.md` (variante `.gitlab-ci.yml`) |
| Déploiement | `k8s/` (namespace, Postgres, backend, NetworkPolicy, Kyverno), `scripts/create-secrets.sh` |
| **Présentation (slides)** | `docs/presentation/SOUTENANCE_EduGrade_Adem_Abouab.pptx` (PowerPoint, notes de l'orateur incluses) et `.pdf` · version en ligne : https://claude.ai/artifact/MAngbWEmjnRGzoNa3Nauvm |
| **Vidéo de démonstration (plan B)** | `docs/demo/demo-edugrade.webm` (3 min 24, ouvrir avec Edge, Chrome ou VLC). Dans la vidéo, les panneaux Grafana n'ont pas fini de charger : montrer plutôt la capture du rapport (Figure 10) ou Grafana en direct. Pour la réenregistrer : `python scripts/demo_video.py` (fermer les autres programmes avant, il faut de la RAM). |
| Script de la démo en direct | `docs/DEMO.md` (les 8 étapes imposées, commandes exactes) |
| Fiche de contribution | `docs/CONTRIBUTION.md` (compléter l'autoévaluation /20) |
| Preuves réelles avant/après | `docs/evidence/avant/` et `docs/evidence/apres/` |

## Le matin de la soutenance (15 minutes avant)

1. Ouvrir **Docker Desktop** et attendre qu'il soit prêt.
2. Dans un terminal (Git Bash) :
   ```bash
   cd ~/Desktop/edugrade
   docker start edugrade-control-plane      # le cluster Kubernetes kind
   kubectl -n edugrade get pods             # backend et db : Running
   curl http://localhost:8080/health        # {"status":"ok"}
   ```
3. Ouvrir les onglets : http://localhost:8080 (application) · http://localhost:3000 (Grafana) · https://github.com/Ademm88/edugrade/actions
4. Mot de passe Grafana (admin) — **ne pas l'afficher à l'écran pendant la soutenance** :
   `kubectl -n monitoring get secret loki-grafana -o jsonpath='{.data.admin-password}' | base64 -d`
5. Si quelque chose ne marche pas : passer la **vidéo** `docs/demo/demo-edugrade.webm`, puis montrer les preuves dans le rapport.

Comptes de démonstration (fictifs) : `alice`, `bob`, `chloe` (étudiants), `prof.martin` (enseignant) — mot de passe `Passw0rd!demo`.

## Ce qu'il faut savoir expliquer (questions probables)

- **Les 5 failles** (V1 injection SQL, V2 IDOR, V3 secret codé en dur, V4 dépendances, V5 divulgation d'erreur) : où, pourquoi, impact, preuve avant, correction, preuve après → rapport §4.
- **Pourquoi le pipeline bloque** : politique écrite (`policy/SECURITY_POLICY.md`). Deux blocages réels sur GitHub : Trivy (CVE HIGH dans l'image de base, corrigée) et Gitleaks (secret fictif poussé sur une branche).
- **Ordre pour un secret exposé** : remplacer/révoquer d'abord (rotation), nettoyer ensuite (`git filter-repo`), vérifier (Gitleaks = 0).
- **Pourquoi Calico** : le CNI par défaut de kind n'applique pas les NetworkPolicy.
- **DAST** : ZAP authentifié (cookie d'alice) ; avant = SQL Injection FAIL ; après = 0 FAIL. ZAP ne voit pas l'IDOR (faille de logique) → prouvée par l'attaque scriptée et les tests.
- **Limites** : pipeline vert ≠ sécurité totale ; scores hors contexte ; pas de TLS ni de rate limiting en local.
- **Usage de l'IA** : déclaré dans le rapport et la fiche de contribution. Relire le rapport pour pouvoir tout expliquer avec tes mots.

## À compléter toi-même
- `docs/CONTRIBUTION.md` : la ligne « Autoévaluation (/20) ».
- Relire le rapport et les slides une fois en entier.
