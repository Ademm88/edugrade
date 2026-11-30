"""Exporte la présentation (docs/presentation/source) en PDF et PowerPoint (une image par diapositive + notes).

Usage : python scripts/export_slides.py   (nécessite playwright, python-pptx, pillow ; Edge installé)
Sorties : docs/presentation/SOUTENANCE_EduGrade_Adem_Abouab.{pdf,pptx}
"""
import html
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "docs" / "presentation" / "source"
OUT = ROOT / "docs" / "presentation"
IMG = ROOT / "docs" / "rapport" / "img"
NAME = "SOUTENANCE_EduGrade_Adem_Abouab"
# Images téléversées dans la présentation en ligne -> captures locales équivalentes
BLOBS = {
    "a9ed3299a31403d818eb5a92a57c1e82": "03-etudiant.png",
    "ae60b43092b50f3a930cabb932a65f8f": "20-grafana-dashboard-crop.png",
    "c39791b7ee0ae3f7a23eede4c25b3400": "31-github-run-3-crop.png",
    "dd163dc2980ef8a960c549232b35803a": "31-github-run-2-crop.png",
    "5ceaa096bf72e11036c7b81190e1306e": "01-login.png",
}
RESET = """html,body{margin:0;padding:0} h1,h2,h3,p,ul,ol{margin:0}
th,td{text-align:left;vertical-align:top;padding:.35em .6em} table{border-collapse:collapse}
tr{border-bottom:1px solid rgba(128,128,128,.25)}"""
EXTRA = """section{width:1920px;height:1080px;box-sizing:border-box;position:relative;overflow:hidden;page-break-after:always}
aside{display:none} *{animation:none!important;transition:none!important} @page{size:1920px 1080px;margin:0}
x-icon{display:inline-block;border-radius:50%;background:currentColor;opacity:.25}"""


def main():
    deck = json.loads((D / "deck.json").read_text(encoding="utf-8"))
    css = (D / "deck.css").read_text(encoding="utf-8")
    fonts = '<link rel="stylesheet" href="' + deck["faces"]["ibm-plex-sans"]["href"] + '">'
    slides, notes = [], []
    for sid in deck["order"]:
        h = (D / "slides" / f"{sid}.html").read_text(encoding="utf-8")
        for blob, f in BLOBS.items():
            h = h.replace(f"/_blob/{blob}", (IMG / f).as_uri())
        m = re.search(r"<aside>(.*?)</aside>", h, re.S)
        notes.append(html.unescape(m.group(1)).strip() if m else "")
        slides.append(h)
    tmp = OUT / "_deck.html"
    tmp.write_text(f"<!doctype html><html><head><meta charset='utf-8'>{fonts}<style>{RESET}\n{css}\n{EXTRA}</style>"
                   f"</head><body>{''.join(slides)}</body></html>", encoding="utf-8")
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(tmp.as_uri(), wait_until="load", timeout=90000)
        try:
            pg.evaluate("document.fonts.ready.then(() => true)")
        except Exception:
            pass
        pg.wait_for_timeout(2500)
        pg.pdf(path=str(OUT / f"{NAME}.pdf"), width="1920px", height="1080px", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        for i, sec in enumerate(pg.query_selector_all("section")):
            f = OUT / f"_s{i + 1:02d}.png"
            sec.screenshot(path=str(f))
            shots.append(f)
        b.close()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    for f, n in zip(shots, notes):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        s.shapes.add_picture(str(f), 0, 0, width=prs.slide_width, height=prs.slide_height)
        if n:
            s.notes_slide.notes_text_frame.text = n
    prs.save(OUT / f"{NAME}.pptx")
    for f in shots:
        f.unlink()
    tmp.unlink()
    print(f"{len(slides)} diapositives -> {OUT / NAME}.pdf / .pptx")


if __name__ == "__main__":
    main()
