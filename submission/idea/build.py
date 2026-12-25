"""Print idea.html, with the drawings from figures.py, to submission/PathChinh-idea-document.pdf.

Needs Chrome and: pip install playwright. Stops if a page is too full, a figure number is out of order,
or text in a drawing leaves its box or covers other text."""
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
from figures import ALL

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "PathChinh-idea-document.pdf"
CHECK = """() => {
  const bad = [];
  document.querySelectorAll('.page').forEach((p, i) => {
    const foot = p.querySelector(':scope>footer');
    const limit = foot ? foot.getBoundingClientRect().top : p.getBoundingClientRect().bottom - 20;
    const end = Math.max(...[...p.children].filter(c => c.tagName != 'FOOTER' && c.tagName != 'HEADER').map(c => c.getBoundingClientRect().bottom));
    if (end > limit + 1) bad.push(`page ${i + 1} is too long by ${Math.round((end - limit) / 3.78)} mm`);
    else console.log(`page ${i + 1}: ${Math.round((limit - end) / 3.78)} mm free`);
    p.querySelectorAll('svg').forEach(s => {
      const name = s.getAttribute('aria-label').slice(0, 40), frame = s.getBoundingClientRect();
      const texts = [...s.querySelectorAll('text')].map(e => [e.textContent, e.getBoundingClientRect()]);
      s.querySelectorAll('[data-box]').forEach(g => {
        const r = g.querySelector('rect').getBoundingClientRect();
        g.querySelectorAll('text').forEach(e => { const b = e.getBoundingClientRect();
          if (b.left < r.left + 2 || b.right > r.right - 2 || b.top < r.top - 1 || b.bottom > r.bottom + 1) bad.push(`"${e.textContent}" leaves its box (${name})`) });
      });
      texts.forEach(([a, x], i) => {
        if (x.left < frame.left - 1 || x.right > frame.right + 1 || x.top < frame.top - 2 || x.bottom > frame.bottom + 2) bad.push(`"${a}" leaves the drawing (${name})`);
        texts.slice(i + 1).forEach(([b, y]) => {
          const w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top);
          if (w > 1 && h > 4.5) bad.push(`"${a}" covers "${b}" (${name})`);
        });
      });
    });
  });
  return bad;
}"""


def pages():
    text = (HERE / "idea.html").read_text(encoding="utf-8")
    used = re.findall(r"<fig-(\w+)>", text)
    assert sorted(used) == sorted(ALL), set(used) ^ set(ALL)
    text = re.sub(r"<fig-(\w+)>", lambda m: ALL[m[1]](), text)
    numbers = [int(n) for n in re.findall(r"<b>Figure (\d+)\.", text)]
    assert numbers == list(range(1, len(numbers) + 1)), numbers
    parts = re.split(r'(?=<section class="page)', text)
    total = len(parts) - 1
    where = {m[1]: i for i, p in enumerate(parts) for m in [re.match(r'<section class="page[^"]*" id="(\w+)"', p)] if m}
    for i in range(2, total + 1):
        head = "<header><span><b>PathChinh</b> · Road hazards found from how riders swerve</span><span>Road Safety Innovation Challenge and Hackathon 2027</span></header>"
        foot = f"<footer><span>Shambhavi Patil and Sanskar Tiwari, PICT Pune</span><span>Page {i} of {total}</span></footer>"
        parts[i] = re.sub(r"(<section[^>]*>)", lambda m: m[1] + head, parts[i], count=1).replace("</section>", foot + "</section>")
    return re.sub(r"@(\w+)</td>", lambda m: f'<a href="#{m[1]}">{where[m[1]]}</a></td>', "".join(parts))


def main():
    made = HERE / ".built.html"
    made.write_text(pages(), encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 900, "height": 1200})
            page.on("console", lambda m: print(m.text))
            page.goto(made.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            bad = page.evaluate(CHECK)
            page.pdf(path=OUT, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            browser.close()
    finally:
        made.unlink()
    print(OUT)
    if bad:
        raise SystemExit("Fix these:\n  " + "\n  ".join(bad))


main()
