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
