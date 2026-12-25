"""Print idea.html to submission/PathChinh-idea-document.pdf. Needs Chrome and: pip install playwright"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "PathChinh-idea-document.pdf"
FOOT = """<div style="font:8px Arial;color:#5a655f;width:100%;padding:0 18mm;display:flex;justify-content:space-between">
<span>PathChinh · Idea submission</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>"""

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto((HERE / "idea.html").as_uri(), wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.pdf(path=OUT, prefer_css_page_size=True, print_background=True,
             display_header_footer=True, header_template="<span></span>", footer_template=FOOT)
    browser.close()
print(OUT)
