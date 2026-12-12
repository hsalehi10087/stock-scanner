"""کارت تصویری خلاصه برای گزارش‌هایی که قبلاً فقط متن می‌فرستادند.

هر گزارش متنی (HTML ساده‌ی تلگرام) به یک عکس تیره‌رنگ تبدیل و با sendPhoto فرستاده می‌شود؛ دیگر پیام متنی نمی‌رود.
فقط خلاصه (عنوان و حدود ۲۴ سطر اول) روی عکس می‌آید؛ متن کامل در لاگ اجرا و فایل‌های داده‌ی ریپو می‌ماند.
وابستگی‌ها: matplotlib، arabic-reshaper، python-bidi (اگر matplotlib با libraqm باشد، بدون آن‌ها هم کار می‌کند).
"""
import html
import os
import re
import sys
import tempfile
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

matplotlib.rcParams['font.family'] = 'DejaVu Sans'
try:
    from matplotlib import ft2font
    RAQM = hasattr(ft2font, '__libraqm_version__')
except Exception:
    RAQM = False
if not RAQM:
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except ImportError:       # بدون این دو کتابخانه فارسی جدا جدا دیده می‌شود ولی کارت ساخته می‌شود
        arabic_reshaper = get_display = None

BG, CARD, INK, MUTED, BLUE = '#0f172a', '#1e293b', '#f1f5f9', '#94a3b8', '#60a5fa'
W = 1000
MAX_LINES = 24
WRAP = 64
MARK = '‎‏'


def rtl(s):
    s = ''.join(ch for ch in str(s or '') if ch not in MARK)
    if RAQM:
        return s
    if get_display is None:
        return s
    return get_display(arabic_reshaper.reshape(s.replace('‌', '')))


def clean(text):
    """HTML/Markdown تلگرام → سطرهای ساده."""
    t = re.sub(r'<br\s*/?>', '\n', str(text or ''))
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t).replace('*', '').replace('`', '')
    t = re.sub('[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200d\u2B00-\u2BFF]', '', t)
    t = re.sub(r'[─━_]{4,}', '', t)
    out, blank = [], False
    for ln in t.split('\n'):
        ln = ln.strip()
        if not ln:
            if out and not blank:
                out.append('')
            blank = True
            continue
        blank = False
        out.append(ln)
    while out and not out[-1]:
        out.pop()
    return out


def build_lines(text, max_lines=MAX_LINES):
    lines, cut = [], False
    for ln in clean(text):
        parts = textwrap.wrap(ln, WRAP) or ['']
        for k, p in enumerate(parts[:2]):
            lines.append(p if k == 0 or len(parts) <= 2 else p)
        if len(parts) > 2:
            lines[-1] = lines[-1].rstrip('،. ') + '…'
    if len(lines) > max_lines:
        lines, cut = lines[:max_lines], True
    return lines, cut


def render(title, text, path, sub=None):
    lines, cut = build_lines(text)
    lh = 31
    H = 150 + len(lines) * lh + (60 if cut else 20) + 60
    fig = plt.figure(figsize=(W / 125, H / 125), dpi=125, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis('off')
    ax.add_patch(FancyBboxPatch((24, 24), W - 48, H - 48, boxstyle='round,pad=0,rounding_size=18', fc=CARD, ec='#334155'))
    ax.text(W - 50, 70, rtl(title), fontsize=19, color=INK, ha='right', va='center', fontweight='bold')
    if sub:
        ax.text(W - 50, 104, rtl(sub), fontsize=12, color=MUTED, ha='right', va='center')
    ax.plot([50, W - 50], [128, 128], color='#334155', lw=1)
    y = 158
    for ln in lines:
        if ln:
            ax.text(W - 50, y, rtl(ln), fontsize=12.5, color='#e2e8f0', ha='right', va='center')
        y += lh
    if cut:
        ax.text(W - 50, y + 8, rtl('… ادامه‌ی گزارش در لاگ اجرا و فایل‌های داده‌ی ریپو ثبت شده است.'), fontsize=11,
                color=BLUE, ha='right', va='center')
    ax.text(W / 2, H - 44, rtl('صرفاً اطلاع‌رسانی؛ توصیه‌ی مالی نیست.'), fontsize=10.5, color=MUTED, ha='center', va='center')
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import report_fonts
    report_fonts.apply(fig)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


def _raw_post(token):
    import requests

    def post(cid, method, **kw):
        r = requests.post(f'https://api.telegram.org/bot{token}/{method}', timeout=60, **kw)
        if r.status_code != 200 or '"ok":true' not in r.text:
            print(f'❌ {cid} {method}: {r.status_code} {r.text[:200]}', file=sys.stderr)
            return False
        return True
    return post


def send_card(token, cid, text, title, sub=None, post=None):
    """post: تابع tg_post ماژول summary (برای ادغام در گزارش میان‌صبح)؛ اگر نبود، مستقیم به تلگرام می‌فرستد.
    یک کارت تصویری می‌فرستد و هرگز پیام متنی نمی‌فرستد. True اگر موفق باشد."""
    png = os.path.join(tempfile.mkdtemp(), 'card.png')
    try:
        render(title, text, png, sub)
    except Exception as e:  # رندر خراب شد: خطا را در لاگ ببین؛ متن ارسال نمی‌شود
        print(f'❌ ساخت کارت تصویری ناموفق: {e}', file=sys.stderr)
        return False
    data = {'chat_id': cid, 'caption': f'<b>{html.escape(title)}</b>', 'parse_mode': 'HTML'}
    with open(png, 'rb') as f:
        if post is not None:
            return post(token, cid, 'sendPhoto', data=data, files={'photo': f})
        return _raw_post(token)(cid, 'sendPhoto', data=data, files={'photo': f})


def send_cards(token, chat_ids, text, title, sub=None, post=None):
    ok = True
    for cid in chat_ids:
        ok &= send_card(token, cid, text, title, sub, post)
    return ok
