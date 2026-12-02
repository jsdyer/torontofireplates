"""Exercise the desk, archived routes, keyboard controls and phone layout."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    target = ROOT / 'browser-checks'
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(ROOT / 'dist', Path(temp) / 'torontofireplates')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=temp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}/torontofireplates/'
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'))
                page = browser.new_page(viewport={'width':1360,'height':930})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base)
                slider = page.get_by_role('slider')
                slider.focus()
                slider.press('ArrowRight')
                assert slider.input_value() == '51'
                page.get_by_role('button',name='1890 only').click()
                assert slider.input_value() == '0'
                page.get_by_role('button',name='Split').click()
                page.get_by_label('Zoom').select_option('2.5')
                page.get_by_label('Area',exact=True).select_option('100,100')
                assert page.locator('#map').evaluate('el=>el.style.getPropertyValue("--origin")') == '100% 100%'
                page.get_by_label('Zoom').select_option('1')
                assert not page.get_by_label('Area',exact=True).is_visible()
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=str(target / 'desktop.png'))
                page.get_by_role('link',name='Davisville',exact=True).click()
                assert page.locator('h1').inner_text().startswith('Davisville')
                assert page.get_by_role('link',name='Full 1890 plate 38').is_visible()
                for width in [390,320]:
                    page.set_viewport_size({'width':width,'height':844})
                    page.goto(base + 'results/king-and-church/')
                    assert page.locator('#map').bounding_box()['y'] < 720
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    assert page.locator('.layer img').evaluate_all('imgs=>imgs.every(i=>i.complete && i.naturalWidth>0)')
                    rect = slider.bounding_box()
                    page.mouse.click(rect['x']+rect['width']*.25,rect['y']+rect['height']*.5)
                    assert 22 <= int(slider.input_value()) <= 28
                    page.screenshot(path=str(target / f'mobile-{width}.png'))
                page.get_by_role('link',name='Plate index').click()
                assert page.locator('.record').count() >= 2
                nojs = browser.new_page(java_script_enabled=False)
                nojs.goto(base + 'results/st-james-square/')
                assert nojs.get_by_role('link',name='Open 1884 crop').is_visible()
                assert not nojs.get_by_role('slider').is_visible()
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()


if __name__ == '__main__':
    main()
