"""PDF گزارش سهام هوش مصنوعی: تیترها با B Titr و متن با B Nazanin (از همان خط‌های گزارش متنی ساخته می‌شود).

فونت‌ها در مخزن نیستند؛ هنگام اجرا از بسته‌ی npm با نسخه و checksum ثابت گرفته می‌شوند.
نیاز: playwright + chromium.
"""
import hashlib
import io
import os
import re
import tarfile
import tempfile

import requests

URL = 'https://registry.npmjs.org/micro-persian-fonts/-/micro-persian-fonts-0.6.0.tgz'
SHA256 = 'ccef4c09713a287e57405ae9cff4d3ca97e722f236abc3786aea9ab7b952b0d5'
FONTS = {'naz': 'BNazanin.ttf', 'titr': 'BTitrBold.ttf'}

CSS = """
@font-face{font-family:Lat;src:local('DejaVu Sans'),local('DejaVuSans');size-adjust:84%}
@font-face{font-family:Naz;src:url(BNazanin.ttf)}
@font-face{font-family:Titr;src:url(BTitrBold.ttf)}
body{font-family:Naz,Lat;font-size:16pt;line-height:1.7;color:#111;margin:0}
p{margin:2pt 0;orphans:2;widows:2}
.gap{height:11pt}
b{font-family:Titr,Lat;font-weight:normal;font-size:90%;color:#14365c}
i{font-style:normal;color:#555;font-size:90%}
p:first-child b{font-size:125%}
a{color:#14365c}
.lat{font-family:Lat}
b .lat{font-weight:bold}
"""


def fetch_fonts(folder):
    data = requests.get(URL, timeout=60).content
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise RuntimeError('font package checksum mismatch')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as t:
        for name in FONTS.values():
            with open(os.path.join(folder, name), 'wb') as f:
                f.write(t.extractfile('package/dist/fonts/BFonts/' + name).read())


def _latin(line):
    """تکه‌های انگلیسی (نه تگ‌ها و نه &amp;) را چپ‌به‌راست و با فونت لاتین می‌گذارد تا ترتیبشان به‌هم نریزد."""
    parts = re.split(r'(<[^>]+>|&#?\w+;)', line)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'[A-Za-z]+(?:[ .\-]+[A-Za-z0-9]+)*',
                          lambda m: f'<bdi dir="ltr" class="lat">{m.group(0)}</bdi>', parts[i])
    return ''.join(parts)


def to_html(lines):
    body = ''.join(f'<p>{_latin(x)}</p>' if x.strip() else '<div class="gap"></div>'
                   for x in '\n'.join(lines).split('\n'))
    return f'<!DOCTYPE html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>{CSS}</style><body>{body}</body></html>'


def render(lines, date):
    from playwright.sync_api import sync_playwright
    folder = tempfile.mkdtemp()
    fetch_fonts(folder)
    page_file = os.path.join(folder, 'report.html')
    with open(page_file, 'w', encoding='utf-8') as f:
        f.write(to_html(lines))
    out = os.path.join(folder, f'AI Stocks Report {date}.pdf')
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto('file://' + page_file)
        page.evaluate('() => document.fonts.ready.then(() => true)')
        page.pdf(path=out, format='A4', margin={'top': '16mm', 'bottom': '16mm', 'left': '15mm', 'right': '15mm'})
        browser.close()
    return out
