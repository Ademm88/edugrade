"""Captures d'écran pour le rapport et la soutenance (Edge piloté par Playwright).

Usage : python scripts/screenshots.py [groupe ...]
  groupes : app, grafana, github, zap, terminal (défaut : tous)
Sorties : docs/rapport/img/*.png
Cible : uniquement l'instance locale du projet (localhost).
"""
import html
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "rapport" / "img"
OUT.mkdir(parents=True, exist_ok=True)
APP = os.environ.get("APP_URL", "http://localhost:8080")
GRAFANA = os.environ.get("GRAFANA_URL", "http://localhost:3000")
SEED = os.environ.get("SEED_PASSWORD", "Passw0rd!demo")
GRAFANA_PW = os.environ.get("GRAFANA_PASSWORD", "")
REPO = os.environ.get("GITHUB_REPO", "Ademm88/edugrade")
RUNS = [r for r in os.environ.get("GITHUB_RUNS", "").split(",") if r]

TERMINAL_CSS = """
body{margin:0;background:#0F1B2D;font-family:Consolas,'Courier New',monospace}
.win{margin:18px;border-radius:10px;overflow:hidden;box-shadow:0 8px 30px rgba(0,0,0,.4)}
.bar{background:#1C3157;color:#B9C6D6;font:13px 'Segoe UI',Arial;padding:9px 14px}
.bar b{color:#F4F6F3}
pre{margin:0;background:#101826;color:#DCE3EE;padding:16px 18px;font-size:13.5px;line-height:1.45;white-space:pre-wrap;word-break:break-word}
.cmd{color:#7FD1A8}.bad{color:#FF8A80}.ok{color:#9BE7B5}.warn{color:#FFD27F}
"""


def shot(page, name, full=False):
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=full)
    print("ok", path.name)


def login(page, user):
    page.goto(APP)
    page.fill("#u", user)
    page.fill("#p", SEED)
    page.click("button[type=submit]")
    page.wait_for_selector("#app:not(.hidden)", timeout=90000)
    page.wait_for_timeout(800)


def group_app(b):
    ctx = b.new_context(viewport={"width": 1366, "height": 800}, device_scale_factor=1.5)
    page = ctx.new_page()
    page.goto(APP)
    page.wait_for_timeout(600)
    shot(page, "01-login")
    page.fill("#u", "alice")
    page.fill("#p", "mauvais-mot-de-passe")
    page.click("button[type=submit]")
    page.wait_for_selector("#loginError:not(.hidden)", timeout=90000)
    shot(page, "02-login-echec")
    login(page, "alice")
    shot(page, "03-etudiant")
    page.fill("#q", "zzz' UNION SELECT username, password_hash FROM users --")
    page.click("#searchForm button")
    page.wait_for_timeout(800)
    shot(page, "04-injection-bloquee")
    # IDOR : alice demande la note n°4 (bob) -> 404
    page.goto(APP + "/api/grades/4")
    page.wait_for_timeout(400)
    shot(page, "05-idor-404")
    ctx.close()
    ctx = b.new_context(viewport={"width": 1366, "height": 900}, device_scale_factor=1.5)
    page = ctx.new_page()
    login(page, "prof.martin")
    shot(page, "06-enseignant", full=True)
    ctx.close()


def group_grafana(b):
    if not GRAFANA_PW:
        print("GRAFANA_PASSWORD absent : groupe grafana ignoré")
        return
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=1.25)
    page = ctx.new_page()
    page.goto(GRAFANA + "/login")
    page.fill("input[name=user]", "admin")
    page.fill("input[name=password]", GRAFANA_PW)
    page.click("button[type=submit]")
    page.wait_for_timeout(2500)
    url = GRAFANA + "/d/edugrade-sec/edugrade?orgId=1&from=now-1h&to=now&kiosk"
    page.goto(url)
    page.wait_for_timeout(15000)
    page.goto(url)  # 2e chargement : requêtes Loki en cache, moins de rejets
    page.wait_for_timeout(15000)
    shot(page, "20-grafana-dashboard")
    q = '{namespace="edugrade"} |= "sqli_suspected"'
    import urllib.parse
    left = urllib.parse.quote('{"datasource":"Loki","queries":[{"refId":"A","expr":%s}],"range":{"from":"now-1h","to":"now"}}' % __import__("json").dumps(q))
    page.goto(f"{GRAFANA}/explore?orgId=1&left={left}")
    page.wait_for_timeout(8000)
    shot(page, "21-grafana-explore-sqli")
    ctx.close()


def group_github(b):
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.25)
    page = ctx.new_page()
    page.goto(f"https://github.com/{REPO}/actions")
    page.wait_for_timeout(4000)
    shot(page, "30-github-actions-liste")
    for i, run in enumerate(RUNS):
        page.goto(f"https://github.com/{REPO}/actions/runs/{run}")
        page.wait_for_timeout(5000)
        shot(page, f"31-github-run-{i + 1}")
    ctx.close()


def group_zap(b):
    ctx = b.new_context(viewport={"width": 1366, "height": 900}, device_scale_factor=1.25)
    page = ctx.new_page()
    for phase, src in (("avant", ROOT / "docs/evidence/avant/zap-avant.html"),
                       ("apres", ROOT / "docs/evidence/apres/zap-apres.html")):
        if src.exists():
            page.goto(src.as_uri())
            page.wait_for_timeout(1200)
            shot(page, f"40-zap-{phase}")
    ctx.close()


def colorize(text):
    out = []
    for line in html.escape(text).splitlines():
        cls = ""
        if line.startswith("$"):
            cls = "cmd"
        elif any(k in line for k in ("FAIL", "leaks found: 1", "BLOQUE", "denied", "Refus", "refus", "exit 1", "code retour : 1")):
            cls = "bad" if "BLOQUE" not in line else "ok"
        elif any(k in line for k in ("no leaks found", "PASS", "OK", "ok\"", "successfully", "Running", "uid=10001")):
            cls = "ok"
        elif "WARN" in line:
            cls = "warn"
        out.append(f'<span class="{cls}">{line}</span>' if cls else line)
    return "\n".join(out)


TERMINALS = [
    ("10-attaques-avant", "Attaques de démonstration — image vulnérable (v0-vulnerable)", "docs/evidence/avant/attack_demo.txt"),
    ("11-attaques-apres", "Attaques de démonstration — application corrigée (Kubernetes)", "docs/evidence/apres/attack_demo.txt"),
    ("12-gitleaks-apres", "Gitleaks sur tout l'historique après rotation et nettoyage", "docs/evidence/apres/gitleaks.txt"),
    ("13-conteneur", "Contrôles du conteneur durci", "docs/evidence/apres/container-checks.txt"),
    ("14-k8s-segmentation", "Kubernetes : déploiement, NetworkPolicy et segmentation", "docs/evidence/apres/k8s.txt"),
    ("15-zap-avant-resume", "OWASP ZAP — résumé du scan AVANT correction", "docs/evidence/avant/zap-summary.txt"),
    ("16-zap-apres-resume", "OWASP ZAP — résumé du scan APRÈS correction", "docs/evidence/apres/zap-summary.txt"),
    ("17-kyverno", "Kyverno : admission refusée pour un pod root", "docs/evidence/apres/kyverno.txt"),
    ("18-journaux", "Journaux JSON du backend : événements de sécurité", "docs/evidence/apres/logs.txt"),
    ("19-trivy-image", "Trivy : analyse de l'image corrigée", "docs/evidence/apres/trivy-image.txt"),
    ("22-k8s-resume", "Kubernetes : NetworkPolicy et segmentation (extrait de k8s.txt)", "docs/evidence/apres/k8s-resume.txt"),
    ("23-kyverno-resume", "Kyverno : admission (extrait de kyverno.txt)", "docs/evidence/apres/kyverno-resume.txt"),
]


def group_terminal(b):
    ctx = b.new_context(viewport={"width": 1180, "height": 400}, device_scale_factor=1.5)
    page = ctx.new_page()
    for name, title, rel in TERMINALS:
        src = ROOT / rel
        if not src.exists():
            print("absent :", rel)
            continue
        text = src.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        if len(lines) > 60:
            text = "\n".join(lines[:60]) + "\n[…]"
        page.set_content(f"<style>{TERMINAL_CSS}</style><div class='win'><div class='bar'><b>{html.escape(title)}</b> · {html.escape(rel)}</div><pre>{colorize(text)}</pre></div>")
        shot(page, name, full=True)
    ctx.close()


GROUPS = {"app": group_app, "grafana": group_grafana, "github": group_github, "zap": group_zap, "terminal": group_terminal}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(GROUPS)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for g in wanted:
            try:
                GROUPS[g](browser)
            except Exception as exc:  # une capture ratée ne bloque pas les autres
                print(f"groupe {g} : échec ({type(exc).__name__}: {exc})")
        browser.close()
