# Registre des failles (avant / après correction)

Toutes les failles sont démontrées **uniquement** sur l'instance de test du groupe.

| ID | Catégorie OWASP | Emplacement | Cause | Impact | Preuve avant | Détection |
|---|---|---|---|---|---|---|
| V1 | A03 Injection SQL | `app/app.py` `/api/search` | Concaténation du paramètre `q` dans la requête | Lecture de `users` (noms, hachages) | `scripts/attack_demo.sh` étape 2 ; ZAP | Semgrep, ZAP |
| V2 | A01 Contrôle d'accès | `/api/grades/<id>` | Aucune vérification de propriété | Lecture des notes de tout étudiant | étape 3 du script | ZAP (partiel), revue/test manuel |
| V3 | A02/A05 Secret exposé | `app/app.py` `SECRET_KEY` de repli | Valeur fictive codée en dur `eg_live_…` | Forge de session si réutilisée | Échec Gitleaks | Gitleaks |
| V4 | A06 Composants vulnérables | `app/requirements.txt` | Versions anciennes (Flask/Werkzeug/urllib3) | CVE connues | Rapport Trivy `fs` | Trivy |
| V5 | A05 Mauvaise configuration | `/api/search` | `str(exc)` et requête renvoyés au client | Aide à l'injection, fuite de structure | étape 4 du script | ZAP, Semgrep |

À compléter pour chaque faille : capture/extrait de preuve, commit de correction, résultat après correction.

## Corrections

**V1 — requête paramétrée**
```python
cur.execute(
    "SELECT course, grade FROM grades WHERE student_id=%s AND course ILIKE %s",
    (uid, f"%{q}%"),
)
```

**V2 — contrôle de propriété**
```python
cur.execute("SELECT id, student_id, course, grade, comment FROM grades WHERE id=%s", (grade_id,))
row = cur.fetchone()
if row and current_user()["role"] != "teacher" and row["student_id"] != current_user()["id"]:
    audit("access_denied", logging.WARNING, user=current_user()["username"], grade_id=grade_id)
    return jsonify(error="introuvable"), 404
```

**V3 — pas de valeur de repli**
```python
app.secret_key = os.environ["SECRET_KEY"]  # échoue au démarrage si absente
```
Puis procédure de rotation : `docs/SECRET_ROTATION.md`.

**V4 — mise à jour** : Flask 3.1.3, Werkzeug 3.1.9, psycopg2-binary 2.9.13, gunicorn 27.0.1 (versions vérifiées avec `pip index versions`). `requests` et `urllib3` sont retirés car l'application ne les importe pas.

**V5 — erreur générique + journal JSON**
```python
except Exception as exc:
    audit("search_error", logging.ERROR, user=current_user()["username"],
          path=request.path, error_type=type(exc).__name__)  # ni message ni SQL
    return jsonify(error="Une erreur interne est survenue"), 500
```

## Résultats après correction
| ID | Preuve après | Statut |
|---|---|---|
| V1 | `tests/test_app_security.py::test_v1_search_payload_is_bound_parameter` ; `semgrep-report-after.json` : 0 résultat ; `attack_demo.sh` étape 2 → `[]` | Corrigé |
| V2 | `test_v2_student_cannot_read_other_student_grade` (404), `test_v2_student_can_read_own_grade`, `test_v2_teacher_can_read_any_grade` ; `attack_demo.sh` étape 3 → 404 + événement `access_denied` | Corrigé |
| V3 | `gitleaks-report-after.json` : `[]` ; démarrage impossible sans `SECRET_KEY` | Corrigé (rotation : `docs/SECRET_ROTATION.md`) |
| V4 | `pip-audit -r app/requirements.txt` : « No known vulnerabilities found » ; à confirmer par le job `trivy-deps` du pipeline | Corrigé |
| V5 | `test_v5_search_error_is_generic` ; `attack_demo.sh` étape 4 → message générique, événement `search_error` dans les journaux | Corrigé |
