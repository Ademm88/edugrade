# Modèle de menace STRIDE — EduGrade

## Actifs
Notes des étudiants (confidentialité, intégrité), comptes et hachages de mots de passe, clé de session, accès à la base.

## Frontières de confiance
1. Internet/utilisateur → backend Flask
2. Backend → PostgreSQL
3. Pipeline CI → registre → cluster
4. Cluster → collecte de journaux

## Analyse STRIDE

| Catégorie | Menace | Composant | Lien faille | OWASP Top 10 (2021) | Mesure |
|---|---|---|---|---|---|
| **S**poofing | Forger une session grâce à la clé de session connue | Flask | V3 | A02 / A05 | Clé injectée par Secret K8s, rotation |
| **T**ampering | Modifier/lire la base via injection SQL | /api/search | V1 | A03 Injection | Requêtes paramétrées |
| **R**epudiation | Attaque sans trace | Backend | — | A09 Logging failures | Journaux JSON structurés, événement `sqli_suspected` |
| **I**nformation disclosure | Lire les notes d'autrui (IDOR) ; erreurs SQL affichées | /api/grades, /api/search | V2, V5 | A01, A05 | Contrôle de propriété, erreurs génériques |
| **D**enial of service | Brute force sans limitation, requêtes lourdes | /login | (limite) | A04 / A07 | Limites de ressources K8s ; rate limiting (amélioration) |
| **E**levation of privilege | Étudiant accédant aux données d'enseignant ; conteneur root | API, pod | V1, V2 | A01 | Contrôle des rôles, securityContext, drop ALL |

Chaîne de livraison : composants vulnérables (V4, A06), image avec secret (A08) → Trivy, Gitleaks, image minimale non-root.

## Risques résiduels
Absence de TLS en local, pas de rate limiting, pas d'authentification forte, pas de contrôle d'admission (bonus Kyverno possible).
