"""Génère docs/rapport/RAPPORT.pdf à partir de RAPPORT.html (Edge headless, format A4)."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "rapport" / "RAPPORT.html"
OUT = ROOT / "docs" / "rapport" / "RAPPORT.pdf"

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    page = b.new_page()
    page.goto(SRC.as_uri())
    page.wait_for_load_state("networkidle")
    page.pdf(path=str(OUT), format="A4", print_background=True, prefer_css_page_size=True,
             display_header_footer=True, header_template="<span></span>",
             footer_template='<div style="font-size:8px;color:#5b6675;width:100%;text-align:center">'
                             'EduGrade — Adem Abouab (SSIRF-B) — page <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
             margin={"top": "14mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
    b.close()
print("pdf :", OUT)
