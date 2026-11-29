# DAST — OWASP ZAP sur l'instance de test

Périmètre : uniquement `http://localhost:8080` (kind) ou `http://localhost:8000` (Compose). Le script refuse toute autre cible.

## Failles à confirmer (au moins deux)
- **V1 injection SQL** : `/api/search?q=…` (nécessite une session authentifiée).
- **V5 divulgation d'erreur** ou en-têtes de sécurité manquants (alerte passive ZAP).
- Option bonus : V2 IDOR confirmé manuellement avec deux comptes.

## Accès authentifié
ZAP doit disposer d'une session. Options : (a) contexte authentifié JSON (`/login`) dans l'interface ZAP, (b) fournir un cookie de session via `-z "-config replacer..."`. Pour la preuve, une requête manuelle documentée (`attack_demo.sh`) complète le scan.

## Procédure
```bash
./scripts/run_zap.sh avant     # rapport reports/zap-avant.html
# appliquer les corrections V1 et V5, redéployer
./scripts/run_zap.sh apres     # rapport reports/zap-apres.html
```
Comparer : les alertes confirmées avant ne le sont plus après. Joindre extraits au rapport, avec les limites (le scan ne couvre pas la logique métier).
