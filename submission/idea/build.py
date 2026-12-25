"""Print idea.html, with the drawings from figures.py, to submission/PathChinh-idea-document.pdf.

Needs Chrome and: pip install playwright pymupdf. Prints twice: the first pass finds the page of each heading
for the contents list. The background of each page is printed on its own and laid under the text. Stops if text in a drawing leaves its box or covers other text."""
import re
from pathlib import Path
import pymupdf
from playwright.sync_api import sync_playwright
from figures import ALL, ground

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "PathChinh-idea-document.pdf"
CHECK = """() => {
  const bad = [];
  document.querySelectorAll('svg').forEach(s => {
    const name = s.getAttribute('aria-label').slice(0, 40), frame = s.getBoundingClientRect();
    const texts = [...s.querySelectorAll('text')].map(e => [e.textContent, e.getBoundingClientRect()]);
    s.querySelectorAll('[data-box]').forEach(g => {
      const r = g.querySelector('rect').getBoundingClientRect();
      g.querySelectorAll('text').forEach(e => { const b = e.getBoundingClientRect();
        if (b.left < r.left + 3 || b.right > r.right - 3 || b.top < r.top - 1 || b.bottom > r.bottom + 1) bad.push(`"${e.textContent}" leaves its box (${name})`) });
    });
    texts.forEach(([a, x], i) => {
      if (x.left < frame.left - 1 || x.right > frame.right + 1 || x.top < frame.top - 2 || x.bottom > frame.bottom + 2) bad.push(`"${a}" leaves the drawing (${name})`);
      texts.slice(i + 1).forEach(([b, y]) => {
        const w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top);
        if (w > 1 && h > 4) bad.push(`"${a}" covers "${b}" (${name})`);
      });
    });
  });
  return bad;
}"""


def source():
    text = (HERE / "idea.html").read_text(encoding="utf-8")
    used = re.findall(r"<fig-(\w+)>", text)
    assert sorted(used) == sorted(ALL), set(used) ^ set(ALL)
    text = re.sub(r"<fig-(\w+)>", lambda m: ALL[m[1]](), text)
    n = iter(range(1, 99))
    return re.sub(r"<figcaption>Figure \d+\.", lambda m: f"<figcaption>Figure {next(n)}.", text)


def main():
    made, text = HERE / ".built.html", source()
    heads = re.findall(r"<h2[^>]*>(.*?)</h2>", text)[1:]
    pages = {h: 0 for h in heads}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 640, "height": 1000})
            for _ in range(2):
                rows = "".join(f"<tr><td>{h}</td><td>{n}</td></tr>" for h, n in pages.items())
                made.write_text(text.replace("<!--toc-->", rows), encoding="utf-8")
                page.goto(made.as_uri(), wait_until="networkidle")
                bad = page.evaluate(CHECK)
                page.pdf(path=OUT, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
                with pymupdf.open(OUT) as doc:
                    pages = {title: n for _, title, n in doc.get_toc() if title in pages}
                    total = len(doc)
            made.write_text("<style>@page{size:A4;margin:0}body{margin:0}svg{display:block;width:210mm;height:297mm;break-after:page}svg:last-child{break-after:auto}</style>"
                            + "".join(ground(None if i == 0 else (i - 1) / (total - 2)) for i in range(total)), encoding="utf-8")
            page.goto(made.as_uri())
            under = page.pdf(prefer_css_page_size=True, print_background=True)
            browser.close()
        with pymupdf.open(OUT) as doc, pymupdf.open("pdf", under) as back:
            assert len(back) == total, len(back)
            for i, sheet in enumerate(doc):
                sheet.show_pdf_page(sheet.rect, back, i, overlay=False)
            done = doc.tobytes(garbage=3, deflate=True)
        OUT.write_bytes(done)
    finally:
        made.unlink()
    assert list(pages) == heads, pages
    print(OUT, total, "pages")
    if bad:
        raise SystemExit("Fix these:\n  " + "\n  ".join(bad))


main()
