# Observabilité et plan de réponse à incident

## Journaux
L'application écrit des journaux JSON sur stdout, collectés par Promtail → Loki. Aucun mot de passe, jeton ni donnée sensible n'est journalisé.

Événements : `login_success`, `login_failed`, `auth_required`, `access_denied`, `sqli_suspected`, `grade_created`.

## Attaque fictive visible
1. Lancer `./scripts/attack_demo.sh` (instance locale uniquement).
2. Voir l'événement :
   ```bash
   kubectl -n edugrade logs deploy/backend | grep sqli_suspected
   ```
   ou dans Grafana → Explore → Loki : `{namespace="edugrade"} |= "sqli_suspected"`.

Exemple attendu (ligne JSON) : `{"ts": "…", "level": "WARNING", "event": "sqli_suspected", "ip": "…", "user": "alice", "path": "/api/search"}`

## Plan de réponse (fictif)
| Phase | Actions |
|---|---|
| **Détecter** | Alerte Grafana sur `sqli_suspected` (> 3 en 5 min) ; vérifier l'utilisateur et l'IP source. |
| **Contenir** | Désactiver le compte concerné, invalider les sessions (rotation `SECRET_KEY`), isoler le pod si besoin (NetworkPolicy deny-all). |
| **Éradiquer** | Identifier la faille (V1), corriger par requête paramétrée, passer le pipeline, redéployer. |
| **Rétablir** | Redéploiement de l'image corrigée, tests fonctionnels, surveillance renforcée. |
| **Enseignements** | Revue post-incident : cause racine, délai de détection, ajout de tests/règles SAST, mise à jour du modèle de menace. |
