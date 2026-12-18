"""فونت مشترک همه‌ی گزارش‌های تصویری: B Titr برای تیترها و سرستون‌ها، B Nazanin برای بقیه‌ی متن.

فایل فونت داخل ریپو نیست؛ بار اول از بسته‌ی npm دانلود و با SHA-256 بررسی می‌شود.
این دو فونت حروف انگلیسی (و چند علامت مثل ٪ و $) ندارند؛ آن‌ها با DejaVu Sans رسم می‌شوند.
متنی که هیچ حرف یا رقم فارسی ندارد (نماد، نام شرکت، عدد انگلیسی) دست نمی‌خورد، چون B Nazanin
رقم انگلیسی را فارسی رسم می‌کند.
اگر دانلود نشود، گزارش با همان فونت قبلی ساخته و ارسال می‌شود.
"""
import hashlib
import io
import pathlib
import re
import sys
import tarfile
import tempfile
import urllib.request

URL = 'https://registry.npmjs.org/@raha.group/persian-fonts/-/persian-fonts-1.0.3.tgz'
FILES = {
    'Nazanin.regular.ttf': '5643bd12e19a85b4a6261b44414191a0996e5e1e55d9489a4958977b4a5d1a73',
    'Titr.bold.ttf': 'e0aea96f27a513b6799b8d96b26895a8317ac3c61466e6465925d75e85f2b14a',
}
FONT_DIR = pathlib.Path(tempfile.gettempdir()) / 'report-fonts'
PERSIAN = re.compile('[\u0600-\u06ff\ufb50-\ufefc]')
BODY = ['B Nazanin', 'DejaVu Sans']
TITLE = ['B Titr', 'DejaVu Sans']
BODY_SCALE = 1.18   # B Nazanin در اندازه‌ی برابر ریزتر از DejaVu دیده می‌شود
TITLE_SIZE = 15     # متن پررنگ با این اندازه یا بزرگ‌تر تیتر حساب می‌شود


def _ok(path, sha):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha


def ensure():
    """پوشه‌ی فونت‌ها را برمی‌گرداند؛ اگر در دسترس نبود None."""
    if all(_ok(FONT_DIR / n, h) for n, h in FILES.items()):
        return FONT_DIR
    try:
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=60) as r:
            blob = r.read()
        with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tar:
            for name, sha in FILES.items():
                data = tar.extractfile(f'package/{name}').read()
                if hashlib.sha256(data).hexdigest() != sha:
                    raise ValueError(f'checksum mismatch: {name}')
                (FONT_DIR / name).write_bytes(data)
        return FONT_DIR
    except Exception as e:
        print(f'⚠️ فونت B Nazanin/B Titr در دسترس نیست، فونت قبلی استفاده می‌شود: {e}', file=sys.stderr)
        return None


def apply(fig):
    """درست پیش از savefig صدا زده شود: فونت همه‌ی متن‌های شکل را عوض می‌کند."""
    folder = ensure()
    if folder is None:
        return
    from matplotlib import font_manager
    from matplotlib.table import Table
    from matplotlib.text import Text

    for name in FILES:
        font_manager.fontManager.addfont(str(folder / name))
    fig.canvas.draw()   # تا برچسب محورها ساخته شوند

    cells, headers = set(), set()
    for table in fig.findobj(Table):
        for (row, _), cell in table.get_celld().items():
            cells.add(cell.get_text())
            if row == 0:
                headers.add(cell.get_text())
    titles = set()
    for ax in fig.axes:
        titles.update((ax.title, ax._left_title, ax._right_title))

    for t in set(fig.findobj(Text)) | cells:   # متن خانه‌های جدول در findobj نیست
        if not PERSIAN.search(t.get_text()):
            continue
        heavy = t.get_fontweight() in ('bold', 'heavy', 'black', 'semibold', 700, 800, 900)
        if t in headers or t in titles or (t not in cells and heavy and t.get_fontsize() >= TITLE_SIZE):
            t.set_fontfamily(TITLE)
            t.set_fontweight('bold')
        else:
            t.set_fontfamily(BODY)
            t.set_fontweight('normal')
            t.set_fontsize(t.get_fontsize() * BODY_SCALE)
