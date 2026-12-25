"""Drives the built page in Chrome with the network blocked. Run: python tests/browser.py
Needs: pip install playwright, and Chrome installed. Set SHOTS=folder to keep screenshots."""
import json, os, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / 'demo/PathChinh.html').as_uri()
SHOTS = os.environ.get('SHOTS')
passed = 0


def check(ok, what):
    global passed
    if not ok:
        sys.exit('FAIL: ' + what)
    passed += 1
    print('ok   ' + what)


def main():
    with sync_playwright() as p:
        # Playwright hides scrollbars by default, which would make our own scrollbar check meaningless.
        browser = p.chromium.launch(channel='chrome', ignore_default_args=['--hide-scrollbars'])
        context = browser.new_context(viewport={'width': 1366, 'height': 768}, accept_downloads=True)
        page = context.new_page()
        requests, errors = [], []
        page.on('request', lambda r: requests.append(r.url))
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)

        def until(script, arg=None):
            # The page forbids eval, which Playwright's own polling needs.
            for _ in range(100):
                if page.evaluate(script, arg):
                    return
                page.wait_for_timeout(50)
            sys.exit('FAIL: timed out waiting for ' + script)

        heading = lambda: page.locator('h1').inner_text()

        def go(route, name=None):
            page.goto(PAGE + '#' + route)
            until('r => location.hash === "#" + r', route)
            if name and SHOTS:
                page.screenshot(path=f'{SHOTS}/{name}.png', full_page=True)

        # Every road and zone opens, and the drawing agrees with the table.
        go('home', 'home')
        data = json.loads(page.locator('#data').text_content())
        check(page.locator('.roadrow a.btn').count() == len(data['order']) == 6, 'home lists six roads')
        for key in data['order']:
            go(key, 'overview-' + key if key in ('del4', 'quiet') else None)
            for z in data['runs'][key]['zones']:
                strip = page.locator(f'.zones button[data-zone="{z["zone"]}"]')
                strip.focus()
                cells = page.locator(f'tr[data-key="{z["zone"]}"] td').all_inner_texts()
                riders = f'{z["eligible_tracks"]:,}'
                assert cells[1:3] == [riders, str(z['all_shifts'])], (key, z)
                said = page.locator('#readout').inner_text()
                want = f'{z["all_shifts"]} of {riders} matched' if z['eligible_tracks'] else 'no matched riders'
                assert want in said, said
                strip.press('Enter')
                until('h => location.hash === h', f'#{key}/{z["zone"]}')
                page.go_back()
        check(True, 'PC-02: 30 strips open by keyboard and agree with the table')

        # PC-01: come back to the same place.
        go('quiet/3', 'zone')
        check('send someone to look' in heading(), 'quiet road flags zone 3')
        page.select_option('#filter', 'matched')
        row = page.locator('#events tbody tr').nth(12)
        key = row.get_attribute('data-key')
        row.locator('a').scroll_into_view_if_needed()
        before = page.evaluate('scrollY')
        row.locator('a').click()
        page.locator('#scene').wait_for()
        page.go_back()
        page.locator('#events').wait_for()
        now = page.evaluate('[document.activeElement.closest("tr")?.dataset.key, document.querySelector("#filter").value, scrollY]')
        check(now[0] == key and now[1] == 'matched' and abs(now[2] - before) < 3, 'PC-01: Back restores rider, filter and scroll')
        row.locator('a').click()
        page.locator('#scene').wait_for()
        page.locator('.crumb > a').first.click()
        page.locator('#events').wait_for()
        check(page.evaluate('document.activeElement.closest("tr")?.dataset.key') == key, 'PC-01: the zone link restores it too')
        go('busy/3')
        check(page.input_value('#filter') == 'shift', 'PC-01: another road starts fresh')

        # Replay.
        go('noida/1/97/423', 'replay')
        check(page.locator('#clock').inner_text() == '41.95 s', 'rider 97 opens at 41.951 s')
        page.click('#next'); page.click('#prev')
        check(page.locator('#clock').inner_text() == '41.95 s', 'step forward and back returns to the shift')
        page.click('#play'); page.wait_for_timeout(500); page.click('#play')
        check(page.locator('#clock').inner_text() != '41.95 s', 'play moves through recorded samples')
        go('quiet/3/0/68')
        check('Rider 0' in heading(), 'rider zero is a valid link')
        for bad in ('noida/1/97/424', 'nowhere', 'quiet/9', 'quiet/3/x/y', 'constructor'):
            go(bad)
            assert 'does not exist' in heading(), bad
        page.click('main a.btn')
        check(page.url.endswith('#home'), 'bad links explain themselves and lead home')

        # PC-03: notes survive a round trip and bad files never wipe a draft.
        go('quiet/3/note')
        page.click('#save')
        check('Write a reason' in page.locator('#msg').inner_text(), 'an empty note says what is missing')
        nasty = '<img src=x onerror=alert(1)> </script> पथ'
        page.fill('#reason', nasty)
        page.fill('#follow', 'Visit on foot')
        page.locator('.choices input').first.check()
        check(page.locator('#preview').inner_text().count(nasty) == 1 and page.locator('#preview img').count() == 0, 'script-like text stays text')
        with page.expect_download() as got:
            page.click('#save')
        tmp = Path(tempfile.mkdtemp())
        saved = tmp / got.value.suggested_filename
        got.value.save_as(saved)
        note = json.loads(saved.read_text(encoding='utf8'))
        page.reload()
        page.set_input_files('#load', saved)
        until('document.querySelector("#msg").textContent === "Note opened."')
        check([page.input_value('#reason'), page.input_value('#follow'), page.input_value('#action')] == [nasty, 'Visit on foot', note['action']], 'PC-03: a saved note reopens unchanged')
        page.set_input_files('#load', ROOT / 'demo/quiet-note.json')
        until('document.querySelector("#reason").value.startsWith("Training")')
        check(True, 'the shipped example note opens')
        page.fill('#reason', 'My draft')
        wrong = {**note, 'run': 'busy'}; stale = {**note, 'fingerprint': '0' * 64}
        changed = {**note, 'snapshot': {**note['snapshot'], 'all_shifts': 1}}
        for name, body in [('wrong', json.dumps(wrong)), ('stale', json.dumps(stale)), ('counts', json.dumps(changed)), ('broken', '{'), ('big', ' ' * 263168)]:
            f = tmp / (name + '.json'); f.write_text(body, encoding='utf8')
            page.set_input_files('#load', f)
            until('document.querySelector("#msg").textContent.includes("Your draft is unchanged.")')
            assert page.input_value('#reason') == 'My draft', name
            page.fill('#follow', name)
        check(True, 'PC-03: five bad files rejected, draft kept')
        page.once('dialog', lambda d: d.dismiss())
        page.click('nav a[data-nav=method]')
        check(page.input_value('#reason') == 'My draft', 'leaving an unsaved note asks first')
        if SHOTS:
            page.screenshot(path=f'{SHOTS}/note.png', full_page=True)
            page.pdf(path=f'{SHOTS}/note.pdf')
        page.once('dialog', lambda d: d.accept())
        page.click('nav a[data-nav=method]')
        until('location.hash === "#method"')
        go('method', 'method')
        go('evidence', 'evidence')
        check(page.locator('.chart circle').count() == 10, 'evidence chart has every point')
        for route, photos in (('home', 3), ('evidence', 1), ('method', 0), ('device', 3)):
            go(route, 'device' if route == 'device' else None)
            until('[...document.images].every(i => i.complete)')
            loaded = page.evaluate('[...document.images].filter(i => i.naturalWidth > 0 && i.alt).length')
            assert loaded == photos == page.locator('main img').count(), (route, loaded)
        check(True, 'every photo loads and is described')
        page.mouse.wheel(0, 600)
        until('scrollY > 0')
        check(page.evaluate('innerWidth === document.documentElement.clientWidth'), 'the page scrolls without showing a scrollbar')

        # Narrow screens never scroll sideways.
        page.set_viewport_size({'width': 390, 'height': 844})
        for route in ('home', 'evidence', 'method', 'device', 'del4', 'quiet/3', 'quiet/3/0/68', 'quiet/3/note'):
            go(route, 'phone-' + route.replace('/', '-') if route in ('home', 'del4', 'quiet/3') else None)
            wide = page.evaluate('document.documentElement.scrollWidth')
            assert wide <= 390, (route, wide)
        check(True, 'no sideways scrolling at 390 px')
        outside = [u for u in requests if not u.startswith(('file:', 'data:', 'blob:'))]
        check(not outside, 'PC-04: zero network requests')
        check(not errors, 'no page errors ' + '; '.join(errors[:3]))
        browser.close()
    print(f'PASS: {passed} browser checks')


if __name__ == '__main__':
    main()
