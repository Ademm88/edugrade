# Procédure de rotation d'un secret exposé (exercice fictif)

Principe : **révoquer ou remplacer d'abord, nettoyer ensuite.** Un secret commité doit être considéré compromis, même si le commit est supprimé après.

1. **Détecter** — Gitleaks échoue dans le pipeline (valeur masquée par `--redact`).
2. **Remplacer / révoquer** — générer une nouvelle valeur et la déployer :
   ```bash
   ./scripts/create-secrets.sh
   kubectl -n edugrade rollout restart deploy/backend
   ```
   L'ancienne valeur ne doit plus être acceptée (les sessions signées avec l'ancienne clé deviennent invalides).
3. **Corriger le code** — supprimer la valeur codée en dur (voir V3 dans `VULN_REGISTER.md`), lire la valeur via l'environnement.
4. **Nettoyer l'historique** — après la rotation seulement :
   ```bash
   git filter-repo --replace-text <(echo 'VALEUR_A_REMPLACER==>REDACTED')
   git push --force-with-lease
   ```
   Informer les collaborateurs de re-cloner. Purger les caches/artefacts CI.
5. **Vérifier** — relancer `gitleaks detect --redact` sur tout l'historique : aucune détection.
6. **Documenter** — date, secret concerné (nom, pas la valeur), cause, délai de rotation, enseignements.

Preuves à joindre au rapport : échec du pipeline, pipeline vert après correction, scan Gitleaks propre.

---

## Exercice réalisé sur V3 (journal)

| Étape | Action effectuée | Preuve |
|---|---|---|
| 1. Détection | Gitleaks sur l'état initial (`v0-vulnerable`) : règle `edugrade-api-key`, `app/app.py`, valeur `REDACTED` | `docs/evidence/avant/gitleaks.json` |
| 2. Remplacement **d'abord** | Nouvelle `SECRET_KEY` aléatoire déployée : `./scripts/create-secrets.sh --rotate` (Secret K8s + redémarrage), `.env` local régénéré. L'ancienne clé ne signe plus aucune session valide. | sortie du script (valeurs jamais affichées) |
| 3. Correction du code | Commit « Correction V3 » : `app.secret_key = os.environ["SECRET_KEY"]`, plus de valeur de repli | `git log` |
| 4. Nettoyage **ensuite** | `git filter-repo --replace-text` : la valeur est remplacée par `REDACTED` dans **tout** l'historique, avant le premier push vers GitLab | `git log -p v0-vulnerable -- app/app.py` |
| 5. Vérification | `gitleaks detect` (tout l'historique, `--redact`) : `no leaks found` | `docs/evidence/apres/gitleaks.txt` |

Remarque : le tag `v0-vulnerable` conserve une valeur de repli codée en dur (la faille V3 reste visible), mais cette valeur vaut désormais `REDACTED` et n'a jamais été une vraie clé.
