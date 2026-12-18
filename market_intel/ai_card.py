"""کارت تصویری گزارش روزانه‌ی سهام هوش مصنوعی (از data/ai_stocks/latest.json).

عددها از همان رشته‌ی numbers_fa که Claude نوشته خوانده می‌شود تا با متن گزارش یکی باشد.
اگر matplotlib با libraqm باشد فارسی را خودش درست رسم می‌کند؛ وگرنه arabic_reshaper + python-bidi به کار می‌رود.
اگر چیزی خراب شد، render خطا می‌دهد و ai_report فقط متن را می‌فرستد.
"""
import sys
import os
import datetime as dt
import re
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
    import arabic_reshaper
    from bidi.algorithm import get_display

TR = str.maketrans('۰۱۲۳۴۵۶۷۸۹٫٬', '0123456789.,')
BG, CARD, INK, MUTED = '#0f172a', '#1e293b', '#f1f5f9', '#94a3b8'
GREEN, AMBER, RED, BLUE = '#4ade80', '#fbbf24', '#f87171', '#60a5fa'
W = 1000
LRM = '‎‏'
ZWNJ = '‌'


def rtl(s):
    s = ''.join(ch for ch in str(s or '') if ch not in LRM)
    if RAQM:
        return s
    return get_display(arabic_reshaper.reshape(s.replace(ZWNJ, '')))


def wrap(s, width, maxlines):
    s = ''.join(ch for ch in str(s or '') if ch not in LRM)
    lines = textwrap.wrap(s, width)
    if len(lines) > maxlines:
        lines = lines[:maxlines]
        lines[-1] = lines[-1].rstrip('،. ') + '…'
    return lines


def parse(numbers_fa):
    t = (numbers_fa or '').translate(TR)

    def g(p):
        m = re.search(p, t)
        return m.group(1) if m else None
    return {'cap': g(r'ارزش بازار ([\d.]+)'), 'growth': g(r'رشد فروش ([\d.]+)'),
            'ps': g(r'([\d.]+) برابر فروش'), 'below': g(r'([\d.]+)٪ زیر سقف')}


def render(v, ms, path):
    picks = v.get('picks', [])[:5]
    changes = (v.get('changes_fa') or [])[:4]
    wl = [x['ticker'] for x in (v.get('watchlist') or [])[:5]]
    pick_h = 240
    ch_lines = [wrap(c, 62, 3) for c in changes]
    ch_h = 70 + sum(len(x) * 30 + 14 for x in ch_lines) if changes else 0
    H = 190 + len(picks) * (pick_h + 18) + ch_h + (80 if wl else 0) + 90
    fig = plt.figure(figsize=(W / 125, H / 125), dpi=125, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis('off')

    def T(x, y, s, size=14, color=INK, ha='left', bold=False, fa=False):
        ax.text(x, y, rtl(s) if fa else s, fontsize=size, color=color, ha=ha, va='center',
                fontweight='bold' if bold else 'normal')

    y = 50
    T(W - 40, y, 'سهام هوش مصنوعی با پتانسیل رشد چندبرابری', 21, INK, 'right', True, True)
    y += 36
    T(W - 40, y, str(v.get('date', '')).replace('-', '/'), 13, MUTED, 'right')
    y += 32
    for ln in wrap(v.get('market_fa', ''), 78, 2):
        T(W - 40, y, ln, 12.5, MUTED, 'right', fa=True)
        y += 26
    y += 22
    for i, p in enumerate(picks, 1):
        ax.add_patch(FancyBboxPatch((30, y), W - 60, pick_h, boxstyle='round,pad=0,rounding_size=16',
                                    fc=CARD, ec='#334155'))
        n = parse(p.get('numbers_fa'))
        ax.add_patch(plt.Circle((54, y + 34), 16, color=BLUE))
        T(54, y + 34, str(i), 14, BG, 'center', True)
        T(82, y + 34, p['ticker'], 22, INK, 'left', True)
        T(82 + 30 * len(p['ticker']) + 20, y + 36, p.get('name', ''), 12.5, MUTED, 'left')
        T(W - 50, y + 34, p.get('segment_fa', ''), 13, BLUE, 'right', fa=True)
        chips = [('رشد فروش', f"{n['growth']}%" if n['growth'] else '-', GREEN),
                 ('ارزش بازار', f"${n['cap']}B" if n['cap'] else '-', INK),
                 ('زیر سقف ۱ ساله', f"{n['below']}%" if n['below'] else '-', AMBER),
                 ('قیمت / فروش', f"{n['ps']}x" if n['ps'] else '-', INK)]
        cw = (W - 100) / 4
        for k, (lab, val, col) in enumerate(chips):
            cx = W - 50 - cw * k - cw / 2 + 10
            T(cx, y + 90, val, 20, col, 'center', True)
            T(cx, y + 118, lab, 11, MUTED, 'center', fa=True)
        cash = ms.get(p['ticker'], {}).get('cash_covers_burn')
        ne = p.get('next_earnings') or ms.get(p['ticker'], {}).get('next_earnings')
        info = []
        if cash is not None:
            info.append('نقد کافی ✓' if cash else 'نیاز به پول تازه ✗')
        if ne:
            try:
                d = (dt.date.fromisoformat(ne) - dt.date.fromisoformat(v['date'])).days
                info.append(f'گزارش فصلی: {ne} ({d} روز دیگر)')
            except Exception:
                pass
        if info:
            T(W - 50, y + 146, '  |  '.join(info), 11, GREEN if cash else RED, 'right', fa=True)
        for j, ln in enumerate(wrap('ریسک: ' + str(p.get('risk_fa', '')), 74, 3)):
            T(W - 50, y + 172 + j * 24, ln, 11.5, '#cbd5e1', 'right', fa=True)
        y += pick_h + 18
    if changes:
        T(W - 40, y + 20, 'چه چیزی از دیروز عوض شد', 16, INK, 'right', True, True)
        y += 56
        for lines in ch_lines:
            for ln in lines:
                T(W - 40, y, ln, 12.5, '#cbd5e1', 'right', fa=True)
                y += 30
            y += 14
    if wl:
        y += 20
        T(W - 40, y, 'نامزدهای بعدی:  ' + '  ·  '.join(wl), 13, AMBER, 'right', True, True)
    T(W / 2, H - 38, 'پیش‌بینی قطعی و توصیه‌ی خرید نیست؛ فقط سهم‌هایی که شرایط رشد بیشتری دارند.',
      10.5, MUTED, 'center', fa=True)
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import report_fonts
    report_fonts.apply(fig)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
