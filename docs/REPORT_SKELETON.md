# Rapport de sécurité — EduGrade (6 à 10 pages, export PDF)

**Auteur :** … · **Module :** DevSecOps ING-5-SSIR · **Date :** …
**Déclaration d'usage de l'IA :** outil utilisé, parties concernées, vérifications effectuées.

## 1. Présentation (½ page)
Application, rôles, données fictives, périmètre (tests uniquement sur l'environnement du projet).

## 2. Architecture (1 page)
Schéma final lisible et commenté : dépôt, CI/CD, contrôles, registre, Kubernetes, application, base, observabilité (voir README).

## 3. Modèle de menace (1 page)
Tableau STRIDE ↔ OWASP (`docs/THREAT_MODEL.md`).

## 4. Failles initiales et corrections (2 à 3 pages)
Pour chaque V1…V5 : emplacement, cause, impact, preuve avant, correctif, preuve après.

## 5. Pipeline et politique de blocage (1 page)
Étapes, outils, politique justifiée, preuve d'un échec puis d'un succès.

## 6. Secrets (½ page)
Injection, rotation (révoquer d'abord, nettoyer ensuite), scan propre.

## 7. Kubernetes et durcissement (1 page)
securityContext, NetworkPolicy deny-all + règles, application fonctionnelle après segmentation.

## 8. DAST (1 page)
Deux failles confirmées avant, plus confirmées après.

## 9. Observabilité et réponse à incident (1 page)
Événement `sqli_suspected`, plan détecter → contenir → éradiquer → rétablir → enseignements.

## 10. Limites et améliorations
Pipeline vert ≠ sécurité totale ; limites des scores d'outils ; TLS, rate limiting, Kyverno (bonus), SIEM.

## 11. Références
OWASP Top 10, STRIDE, documentation Trivy/Semgrep/Gitleaks/ZAP/Kubernetes, etc.

---
## Annexe A — Réservation de thème
Équipe : (étudiant seul — à faire valider par l'enseignant) · Thème : EduGrade · Second choix : HelpDesk
Application : portail de notes avec rôles étudiant/enseignant · Backend, base, rôles, données fictives : **Oui**

## Annexe B — Fiche de contribution individuelle
Nom : … · Rôles : tous · Travail réalisé : … · Commits et preuves : … · Difficulté résolue : … · Autoévaluation : …/20
