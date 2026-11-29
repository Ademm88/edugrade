"""Vidéo de démonstration (plan B de la soutenance) : Edge piloté par Playwright, enregistrement .webm.

Usage : python scripts/demo_video.py
Sortie : docs/demo/demo-edugrade.webm (lisible dans Edge, Chrome ou VLC)
Cible : uniquement l'instance locale (localhost) et les pages publiques du dépôt GitHub du projet.
"""
import html
import os
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "demo"
OUT_DIR.mkdir(parents=True, exist_ok=True)
APP = os.environ.get("APP_URL", "http://localhost:8080")
GRAFANA = os.environ.get("GRAFANA_URL", "http://localhost:3000")
GRAFANA_PW = os.environ.get("GRAFANA_PASSWORD", "")
SEED = os.environ.get("SEED_PASSWORD", "Passw0rd!demo")
REPO = os.environ.get("GITHUB_REPO", "Ademm88/edugrade")
RED_RUN = os.environ.get("RED_RUN", "")
GREEN_RUN = os.environ.get("GREEN_RUN", "")
SECRET_RUN = os.environ.get("SECRET_RUN", "")
W, H = 1600, 900

CARD = """<html><body style="margin:0;background:#0F1B2D;color:#F4F6F3;font-family:'Segoe UI',Arial;
display:flex;flex-direction:column;justify-content:center;height:100vh;padding:0 120px;box-sizing:border-box">
<div style="font:600 22px Consolas,monospace;color:#E0663C;letter-spacing:2px">{eyebrow}</div>
<div style="font-size:60px;font-weight:700;line-height:1.1;margin:18px 0 26px">{title}</div>
<div style="font-size:26px;color:#B9C6D6;line-height:1.5;max-width:1250px">{body}</div></body></html>"""

TERM = """<html><body style="margin:0;background:#0F1B2D;font-family:Consolas,monospace;padding:30px;box-sizing:border-box">
<div style="color:#E0663C;font:600 20px 'Segoe UI',Arial;margin-bottom:12px">{title}</div>
<pre style="background:#101826;color:#DCE3EE;padding:22px;border-radius:10px;font-size:19px;line-height:1.45;
white-space:pre-wrap;margin:0">{text}</pre></body></html>"""

CAPTION_JS = """(t) => { let c = document.getElementById('__cap'); if (!c) { c = document.createElement('div'); c.id='__cap';
c.style.cssText='position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;background:rgba(15,27,45,.92);'+
'color:#fff;font:600 22px Segoe UI,Arial;padding:12px 22px;border-radius:10px;max-width:80%;text-align:center;box-shadow:0 6px 20px rgba(0,0,0,.35)';
document.body.appendChild(c);} c.textContent = t; }"""


def card(page, eyebrow, title, body, secs=4.5):
    page.set_content(CARD.format(eyebrow=html.escape(eyebrow), title=html.escape(title), body=body))
    time.sleep(secs)


def caption(page, text, secs=3.0):
    try:
        page.evaluate(CAPTION_JS, text)
    except Exception:
        pass
    time.sleep(secs)


def term(page, title, rel, secs=6.0, max_lines=26):
    src = ROOT / rel
    if not src.exists():
        return
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()[:max_lines]
    page.set_content(TERM.format(title=html.escape(title), text=html.escape("\n".join(lines))))
    time.sleep(secs)


def slow_type(page, sel, text):
    page.fill(sel, "")
    page.click(sel)
    page.type(sel, text, delay=55)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT_DIR / "raw"),
                                  record_video_size={"width": W, "height": H})
        page = ctx.new_page()

        card(page, "DEVSECOPS · ING-5-SSIR · TEK-UP", "EduGrade — démonstration",
             "Adem Abouab · SSIRF-B<br>Portail de notes sécurisé du code à la production. Données et secrets fictifs ; "
             "tests uniquement sur l'instance locale du projet.", 5)

        # 1. Application fonctionnelle
        card(page, "ÉTAPE 1", "L'application fonctionne", "Déployée sur Kubernetes (kind), exposée sur localhost:8080.", 3)
        page.goto(APP)
        caption(page, "Page de connexion servie par le backend Flask (pod Kubernetes)", 3)
        slow_type(page, "#u", "alice")
        slow_type(page, "#p", SEED)
        page.click("button[type=submit]")
        page.wait_for_selector("#app:not(.hidden)", timeout=60000)
        caption(page, "Espace étudiant : alice ne voit que ses propres notes", 4)
        page.click("#logoutBtn")
        page.wait_for_selector("#auth:not(.hidden)")
        slow_type(page, "#u", "prof.martin")
        slow_type(page, "#p", SEED)
        page.click("button[type=submit]")
        page.wait_for_selector("#teacherPanel:not(.hidden)", timeout=60000)
        caption(page, "Espace enseignant : toutes les notes et saisie (rôle vérifié côté serveur)", 4)

        # 2. Conteneurs et Kubernetes
        card(page, "ÉTAPE 2", "Conteneurs et déploiement Kubernetes",
             "Pods non root (uid 10001), securityContext restrictif, NetworkPolicy deny-all, Kyverno.", 3)
        term(page, "kubectl : pods, uid, NetworkPolicy, segmentation", "docs/evidence/apres/k8s.txt", 9, 34)
        term(page, "Kyverno : admission refusée pour des pods non conformes", "docs/evidence/apres/kyverno.txt", 7, 30)

        # 3-5. Secret fictif -> pipeline rouge -> correction -> vert
        card(page, "ÉTAPES 3 À 5", "Le pipeline bloque, on corrige, il repasse au vert",
             "Un secret fictif poussé fait échouer Gitleaks. Le premier pipeline a aussi été bloqué par Trivy "
             "(CVE HIGH dans l'image de base).", 4)
        for run, text in ((SECRET_RUN, "Secret fictif eg_live_… poussé sur une branche : job Gitleaks rouge, rien n'est publié"),
                          (RED_RUN, "Trivy bloque l'image (libzstd1, CVE HIGH) : publication et DAST sautés"),
                          (GREEN_RUN, "Après correction : toutes les étapes sont vertes, jusqu'au DAST ZAP")):
            if run:
                page.goto(f"https://github.com/{REPO}/actions/runs/{run}")
                page.wait_for_timeout(3500)
                caption(page, text, 6)

        # 6. Contrôles
        card(page, "ÉTAPE 6", "Contrôles de sécurité principaux",
             "Tests · Semgrep · Gitleaks (historique complet) · Trivy dépendances, image et secrets · "
             "image non root sans .git · GHCR · instance de test · OWASP ZAP authentifié.", 5)
        term(page, "Gitleaks après rotation et nettoyage de l'historique", "docs/evidence/apres/gitleaks.txt", 4, 10)

        # 7. Test de sécurité rejoué
        card(page, "ÉTAPE 7", "Test de sécurité rejoué sur notre instance",
             "Injection SQL, IDOR et divulgation d'erreur : avant / après correction.", 3)
        term(page, "AVANT — image vulnérable v0-vulnerable", "docs/evidence/avant/attack_demo.txt", 7)
        term(page, "APRÈS — application corrigée sur Kubernetes", "docs/evidence/apres/attack_demo.txt", 6)
        page.request.post(APP + "/logout")  # la session enseignant est encore ouverte
        page.goto(APP)
        page.wait_for_selector("#auth:not(.hidden)", timeout=30000)
        slow_type(page, "#u", "alice")
        slow_type(page, "#p", SEED)
        page.click("button[type=submit]")
        page.wait_for_selector("#app:not(.hidden)", timeout=60000)
        slow_type(page, "#q", "zzz' UNION SELECT username, password_hash FROM users --")
        page.click("#searchForm button")
        caption(page, "Injection SQL dans la recherche : 0 résultat, requête paramétrée", 4)
        page.goto(APP + "/api/grades/4")
        caption(page, "IDOR : alice demande la note de bob → 404 « introuvable »", 4)
        term(page, "OWASP ZAP — avant (1 FAIL : SQL Injection)", "docs/evidence/avant/zap-summary.txt", 5)
        term(page, "OWASP ZAP — après (0 FAIL)", "docs/evidence/apres/zap-summary.txt", 5)

        # 8. Journaux et supervision
        card(page, "ÉTAPE 8", "L'attaque est visible dans la télémétrie",
             "Journaux JSON sans secret → Promtail → Loki → Grafana.", 3)
        term(page, "kubectl logs : sqli_suspected et access_denied", "docs/evidence/apres/logs.txt", 7)
        if GRAFANA_PW:
            page.goto(GRAFANA + "/login")
            page.fill("input[name=user]", "admin")
            page.fill("input[name=password]", GRAFANA_PW)
            page.click("button[type=submit]")
            page.wait_for_timeout(2500)
            url = GRAFANA + "/d/edugrade-sec/edugrade?orgId=1&from=now-1h&to=now&kiosk"
            page.goto(url)
            page.wait_for_timeout(15000)
            page.goto(url)  # 2e chargement : requêtes Loki en cache
            page.wait_for_timeout(12000)
            caption(page, "Tableau de bord Grafana : injections, accès refusés, échecs de connexion", 6)

        card(page, "RÉPONSE À INCIDENT", "Détecter → contenir → éradiquer → rétablir → enseigner",
             "Alerte > 3 sqli_suspected en 5 min · compte désactivé et sessions invalidées (rotation SECRET_KEY) · "
             "requête paramétrée + test + pipeline · image analysée redéployée · revue post-incident.", 6)
        card(page, "LIMITES", "Un pipeline vert n'est pas une garantie",
             "Le SAST n'a pas vu l'IDOR ; scores Trivy hors contexte ; pas de TLS ni de rate limiting en local.", 5)
        card(page, "MERCI", "Questions ?", "Dépôt : github.com/Ademm88/edugrade", 4)

        video = page.video
        ctx.close()
        browser.close()
        final = OUT_DIR / "demo-edugrade.webm"
        shutil.move(video.path(), final)
        shutil.rmtree(OUT_DIR / "raw", ignore_errors=True)
        print("vidéo :", final)


if __name__ == "__main__":
    main()
