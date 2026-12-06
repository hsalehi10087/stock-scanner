"""نسخه‌ی تصویری و خلاصه‌ی گزارش میان‌صبح.

خروجی‌ها (همه PNG با فونت فارسی وزیرمتن):
  • cover(): کارت خلاصه‌ی روز — جدول سهم‌های برگزیده (ارزش، کیفیت، ریسک)، کارنامه‌ی سیگنال‌های قبلی و موقعیت هج‌فاندها در ارزها.
  • stock_card(): برای هر سهم یک کارت جدا — سربرگ فارسی (چرا انتخاب شد، ارزش، کیفیت، سطوح) + نمودار تکنیکال.
  • short_caption(): کپشن کوتاه سه‌خطی تلگرام برای هر کارت.
داده‌ها را growth_report.py در growth_visual.json و cot.py در cot_visual.json (داخل DIGEST_DIR) می‌نویسند.
"""
import datetime as dt
import os
import re

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, 'assets', 'fonts')
FONT = 'DejaVu Sans'
for f in ('Vazirmatn-Regular.ttf', 'Vazirmatn-Bold.ttf'):
    p = os.path.join(FONT_DIR, f)
    if os.path.exists(p):
        fm.fontManager.addfont(p)
        FONT = 'Vazirmatn'
plt.rcParams['font.family'] = [FONT, 'DejaVu Sans']

# matplotlib ۳٫۱۱ به بالا خودش متن فارسی را شکل می‌دهد؛ برای نسخه‌های قدیمی‌تر reshaper و bidi
RAQM = tuple(int(x) for x in matplotlib.__version__.split('.')[:2]) >= (3, 11)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except Exception:
    arabic_reshaper = None

INK, GREY, LINE, BG = '#111827', '#6B7280', '#E5E7EB', '#FFFFFF'
GREEN, RED, AMBER, BLUE = '#15803D', '#B91C1C', '#B45309', '#1D4ED8'
GREEN_BG, RED_BG, AMBER_BG, BLUE_BG, GREY_BG = '#DCFCE7', '#FEE2E2', '#FEF3C7', '#DBEAFE', '#F3F4F6'
FA = str.maketrans('0123456789.-', '۰۱۲۳۴۵۶۷۸۹٫−')


def t(s):
    s = str(s)
    if RAQM or arabic_reshaper is None:
        return s
    return get_display(arabic_reshaper.reshape(s))


def fa(x):
    return str(x).translate(FA)


def pct(x, d=1):
    return '—' if x is None else fa(f'{x:+.{d}f}') + '٪'


def num(x):
    if x is None:
        return '—'
    return fa(f'{x:,.2f}' if x < 1000 else f'{x:,.0f}').replace(',', '٬')


def value_badge(r):
    """(متن، رنگ متن، رنگ زمینه) برای نسبت قیمت به ارزش ذاتی."""
    if r is None:
        return 'نامعلوم', GREY, GREY_BG
    if r < 0.8:
        return f'ارزان {fa(f"{r:.2f}")}', GREEN, GREEN_BG
    if r <= 1.2:
        return f'حدود ارزش {fa(f"{r:.2f}")}', AMBER, AMBER_BG
    return f'گران {fa(f"{r:.2f}")}', RED, RED_BG


def risk_badge(r):
    if r is None:
        return '—', GREY, GREY_BG
    c = (GREEN, GREEN_BG) if r <= 6 else ((AMBER, AMBER_BG) if r <= 9 else (RED, RED_BG))
    return f'{fa(f"{r:.1f}")}٪', c[0], c[1]


def stars(n):
    return '—' if not n else '★' * n + '☆' * (5 - n)


def chip(ax, x, y, text, fg, bg, size=12, ha='center', bold=True):
    ax.text(x, y, t(text), ha=ha, va='center', fontsize=size, color=fg, fontweight='bold' if bold else 'normal',
            bbox=dict(boxstyle='round,pad=0.35,rounding_size=0.6', fc=bg, ec='none'))


# ------------------------------------------------------------------ کارت خلاصه‌ی روز
def cover(g, cot, path, title='گزارش میان‌صبح'):
    rows = g.get('rows', [])
    n = max(len(rows), 1)
    has_cot = bool(cot and cot.get('currencies'))
    tr = g.get('track') or {}
    h_head, h_row = 2.0, 0.72
    h_track = 3.0 if tr.get('n') else 0
    h_cot = 1.6 + 0.45 * len(cot['currencies']) if has_cot else 0
    H = h_head + 0.9 + n * h_row + 0.7 + h_track + h_cot + 0.6
    W = 12
    fig = plt.figure(figsize=(W, H), dpi=110)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis('off')
    y = H - 0.55
    date = fa((g.get('date') or str(dt.date.today())).replace('-', '/'))
    ax.text(W - 0.4, y, t(f'{title} — {date}'), ha='right', va='center', fontsize=24, fontweight='bold', color=INK)
    y -= 0.65
    ax.text(W - 0.4, y, t(f"{fa(f'{g.get('scored', 0):,}').replace(',', '٬')} سهم در {fa(g.get('n_markets', 0))} بورس بررسی شد؛ "
                          f"{fa(g.get('total', 0))} سهم از صافی نمودار و صافی مالی هر دو گذشت."),
            ha='right', va='center', fontsize=13, color=GREY)
    y -= 0.55
    weak = g.get('weak_markets') or []
    if weak:
        chip(ax, W - 0.4, y, f"بازار ضعیف (شاخص زیر میانگین ۵۰ روزه): {'، '.join(weak)} — احتیاط", RED, RED_BG, 11.5, ha='right')
    else:
        chip(ax, W - 0.4, y, 'همه‌ی بورس‌ها بالای میانگین ۵۰ روزه', GREEN, GREEN_BG, 11.5, ha='right')
    y -= 0.85
    # ستون‌ها از راست به چپ
    cols = [('#', 11.6), ('بورس', 11.0), ('نماد و نام', 9.9), ('قیمت', 7.45), ('ارزش', 6.2),
            ('کیفیت', 4.55), ('ریسک تا حد ضرر', 2.95), ('روند', 1.05)]
    for name, x in cols:
        ax.text(x, y, t(name), ha='center' if name not in ('نماد و نام',) else 'right', va='center',
                fontsize=12, color=GREY, fontweight='bold')
    y -= 0.32
    ax.plot([0.3, W - 0.3], [y, y], color=LINE, lw=1.2)
    for i, r in enumerate(rows):
        y -= h_row
        if i % 2 == 0:
            ax.add_patch(FancyBboxPatch((0.3, y - h_row / 2 + 0.03), W - 0.6, h_row - 0.06,
                                        boxstyle='round,pad=0,rounding_size=0.08', fc='#F9FAFB', ec='none'))
        ax.text(11.6, y, fa(i + 1), ha='center', va='center', fontsize=13, color=INK, fontweight='bold')
        ax.text(11.0, y, t(r['market_fa']), ha='center', va='center', fontsize=11.5, color=INK)
        nm = re.sub(r'\s+(CO|LTD|INC|CORP|CORPORATION|LIMITED|HOLDINGS)\.?$', '', (r.get('name') or ''), flags=re.I)
        ax.text(9.9, y + 0.13, r['ticker'], ha='right', va='center', fontsize=13, color=INK, fontweight='bold')
        ax.text(9.9, y - 0.19, nm[:24], ha='right', va='center', fontsize=8.5, color=GREY)
        ax.text(7.45, y, num(r.get('price')), ha='center', va='center', fontsize=12, color=INK)
        chip(ax, 6.2, y, *value_badge(r.get('iv_ratio')), size=10.5)
        ax.text(4.55, y, stars(r.get('stars')), ha='center', va='center', fontsize=12.5, color=AMBER, family='DejaVu Sans')
        chip(ax, 2.95, y, *risk_badge((r.get('a') or {}).get('risk_pct')), size=10.5)
        tr_code = (r.get('a') or {}).get('trend')
        tc = {'full': ('صعودی کامل', GREEN, GREEN_BG), 'part': ('نیمه‌کامل', AMBER, AMBER_BG),
              'weak': ('ضعیف', RED, RED_BG)}.get(tr_code, ('—', GREY, GREY_BG))
        chip(ax, 1.05, y, *tc, size=10.5)
    y -= h_row / 2 + 0.25
    more = len(g.get('others') or [])
    note = 'ارزش = قیمت ÷ ارزش ذاتی تخمینی (زیر ۰٫۸ ارزان، بالای ۱٫۲ گران) | ریسک = فاصله‌ی قیمت تا حد ضرر'
    if more:
        note = f'{fa(more)} سهم دیگر هم گذشتند (در متن). ' + note
    ax.text(W - 0.4, y, t(note), ha='right', va='center', fontsize=10, color=GREY)
    y -= 0.5
    # کارنامه
    if tr.get('n'):
        ax.plot([0.3, W - 0.3], [y, y], color=LINE, lw=1.2)
        y -= 0.45
        ax.text(W - 0.4, y, t('کارنامه‌ی سیگنال‌های قبلی'), ha='right', va='center', fontsize=16, fontweight='bold', color=INK)
        y -= 0.6
        boxes = [(f"{fa(tr['n'])}", 'سیگنال در جریان', INK, GREY_BG),
                 (pct(tr.get('avg')), 'میانگین بازده', GREEN if (tr.get('avg') or 0) >= 0 else RED,
                  GREEN_BG if (tr.get('avg') or 0) >= 0 else RED_BG),
                 (f"{fa(tr.get('beat_pct', 0))}٪", 'بهتر از شاخص', BLUE, BLUE_BG),
                 (fa(tr.get('started', 0)), 'رشد ۱۰٪ به بالا', GREEN, GREEN_BG),
                 (fa(tr.get('stopped', 0)), 'حد ضرر خورد', RED, RED_BG)]
        bw = (W - 0.8) / len(boxes)
        for k, (v, lab, fg, bg) in enumerate(boxes):
            x0 = W - 0.4 - (k + 1) * bw
            ax.add_patch(FancyBboxPatch((x0 + 0.08, y - 0.75), bw - 0.16, 1.1, boxstyle='round,pad=0,rounding_size=0.12',
                                        fc=bg, ec='none'))
            ax.text(x0 + bw / 2, y - 0.05, t(v), ha='center', va='center', fontsize=17, fontweight='bold', color=fg)
            ax.text(x0 + bw / 2, y - 0.52, t(lab), ha='center', va='center', fontsize=10.5, color=INK)
        y -= 1.25
        for lab, lst, fg, bg in (('بهترین‌ها:', tr.get('best', []), GREEN, GREEN_BG),
                                 ('بدترین‌ها:', tr.get('worst', []), RED, RED_BG)):
            if not lst:
                continue
            x = W - 0.4
            ax.text(x, y, t(lab), ha='right', va='center', fontsize=11, color=GREY, fontweight='bold')
            x -= 1.3
            for b in lst[:3]:
                txt = f"{b['ticker']} {pct(b['ret'], 0)}"
                w = 0.1 * len(txt) + 0.4
                chip(ax, x - w / 2, y, txt, fg, bg, 10)
                x -= w + 0.15
            y -= 0.5
        y -= 0.1
    # موقعیت هج‌فاندها در ارزها
    if has_cot:
        ax.plot([0.3, W - 0.3], [y, y], color=LINE, lw=1.2)
        y -= 0.45
        ax.text(W - 0.4, y, t(f"فارکس: هج‌فاندها روی هر ارز چقدر خرید (+) یا فروش (−) دارند — گزارش {fa(cot['date'].replace('-', '/'))}"),
                ha='right', va='center', fontsize=14, fontweight='bold', color=INK)
        cur = sorted(cot['currencies'], key=lambda c: c['net'])
        m = max(abs(c['net']) for c in cur) or 1
        top = y - 0.35
        step = 0.45
        mid, half = 5.2, 3.6
        ax.plot([mid, mid], [top + 0.1, top - step * len(cur) + 0.1], color=LINE, lw=1)
        for k, c in enumerate(cur):
            yy = top - step * k - step / 2
            w = c['net'] / m * half
            ax.barh(yy, w, height=step * 0.62, left=mid, color=GREEN if w >= 0 else RED, alpha=0.85)
            ax.text(W - 0.4, yy, t(c['name']), ha='right', va='center', fontsize=11.5, color=INK)
            ax.text(mid + w + (0.12 if w >= 0 else -0.12), yy, pct(c['net']), ha='left' if w >= 0 else 'right',
                    va='center', fontsize=10.5, color=INK, fontweight='bold')
            pos = {1: ('خرید', GREEN), -1: ('فروش', RED)}.get(c.get('position'), (None, None))
            if pos[0]:
                ax.text(0.4, yy, t(pos[0]), ha='left', va='center', fontsize=11, color=pos[1], fontweight='bold')
        y = top - step * len(cur) - 0.15
        ax.text(W - 0.4, y, t(cot.get('note') or ''), ha='right', va='center', fontsize=10, color=GREY)
    ax.text(0.4, 0.25, t('صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست'), ha='left', va='center', fontsize=9.5, color=GREY)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
    return path


# ------------------------------------------------------------------ کارت هر سهم
def stock_card(r, chart_png, path, idx=None, n=None):
    """سربرگ فارسی + نمودار تکنیکال در یک تصویر."""
    img = plt.imread(chart_png)
    ih, iw = img.shape[:2]
    W = 12
    ch = W * ih / iw
    hh = 3.0
    fig = plt.figure(figsize=(W, ch + hh), dpi=110)
    fig.patch.set_facecolor(BG)
    head = fig.add_axes([0, ch / (ch + hh), 1, hh / (ch + hh)])
    head.set_xlim(0, W)
    head.set_ylim(0, hh)
    head.axis('off')
    a = r.get('a') or {}
    rank = f"{fa(idx)} از {fa(n)} — " if idx else ''
    head.text(W - 0.35, hh - 0.42, t(f"{rank}{r['market_fa']}"), ha='right', va='center', fontsize=12, color=GREY)
    head.text(W - 0.35, hh - 0.98, r['ticker'], ha='right', va='center', fontsize=24, fontweight='bold', color=INK)
    head.text(W - 0.55 - 0.3 * len(r['ticker']), hh - 0.98, (r.get('name') or '')[:34], ha='right', va='center',
              fontsize=13, color=GREY)
    head.text(0.35, hh - 0.98, t(f"قیمت {num(r.get('price'))}"), ha='left', va='center', fontsize=17, fontweight='bold', color=INK)
    # نشان‌ها
    x = W - 0.35
    vb = value_badge(r.get('iv_ratio'))
    badges = [('ارزش: ' + vb[0], vb[1], vb[2])]
    if r.get('stars'):
        badges.append((f"کیفیت {fa(r['stars'])} از ۵" + (' (رقیق‌شدن سهام)' if r.get('dilution') else ''),
                       AMBER, AMBER_BG))
    tc = {'full': ('روند صعودی کامل', GREEN, GREEN_BG), 'part': ('روند نیمه‌کامل', AMBER, AMBER_BG),
          'weak': ('زیر میانگین ۲۰۰', RED, RED_BG)}.get(a.get('trend'))
    if tc:
        badges.append(tc)
    rb = risk_badge(a.get('risk_pct'))
    badges.append((f'ریسک تا حد ضرر {rb[0]}', rb[1], rb[2]))
    if a.get('rsi') is not None:
        rs = a['rsi']
        badges.append((f"RSI {fa(round(rs))}" + (' داغ' if rs >= 70 else ''), RED if rs >= 70 else BLUE,
                       RED_BG if rs >= 70 else BLUE_BG))
    yb = hh - 1.62
    for txt, fg, bg in badges:
        w = 0.118 * len(txt) + 0.45
        if x - w < 0.3:
            break
        chip(head, x - w / 2, yb, txt, fg, bg, 11)
        x -= w + 0.15
    why = '، '.join(r.get('setups_fa') or [])
    fund = '، '.join(r.get('funds') or [])
    head.text(W - 0.35, hh - 2.2, t(f'چرا انتخاب شد: نمودار ← {why} | مالی ← {fund}'), ha='right', va='center',
              fontsize=11.5, color=INK)
    extra = []
    if r.get('sec_sales') is not None:
        extra.append(f"گزارش رسمی SEC: فروش {pct(r['sec_sales'], 0)}، سود {pct(r.get('sec_profit'), 0)} نسبت به سال قبل")
    if r.get('profit_streak') and r['profit_streak'] >= 2:
        extra.append(f"سود {fa(r['profit_streak'])} فصل پیاپی بالا رفته")
    lv = (f"مقاومت {num(a.get('pivot'))} | حمایت {num(a.get('low20'))} | حد ضرر {num(a.get('stop'))}"
          if a.get('stop') else '')
    head.text(W - 0.35, hh - 2.68, t(' | '.join(extra[:2]) or lv), ha='right', va='center', fontsize=11, color=GREY)
    if extra and lv:
        head.text(0.35, hh - 2.68, t(lv), ha='left', va='center', fontsize=11, color=GREY)
    body = fig.add_axes([0, 0, 1, ch / (ch + hh)])
    body.imshow(img)
    body.axis('off')
    fig.savefig(path, facecolor=BG)
    plt.close(fig)
    return path


def short_caption(r, idx, n):
    """کپشن سه‌خطی تلگرام."""
    import html
    a = r.get('a') or {}
    vb = value_badge(r.get('iv_ratio'))[0]
    lines = [f"{r.get('flag', '')} <b>{html.escape(r['ticker'])}</b> — {html.escape((r.get('name') or '')[:30])} | قیمت {num(r.get('price'))}",
             f"💎 {vb}" + (f" | ⭐{fa(r['stars'])}/۵" if r.get('stars') else '') +
             (f" | ⛔ حد ضرر {num(a.get('stop'))} ({pct(-a['risk_pct'])})" if a.get('stop') else '')]
    why = '، '.join((r.get('setups_fa') or [])[:2])
    if r.get('profit_streak') and r['profit_streak'] >= 2:
        why += f" + سود {fa(r['profit_streak'])} فصل پیاپی بالا"
    lines.append(f"📊 {why}")
    lines.append(f"<i>سهم {fa(idx)} از {fa(n)}</i>")
    return '\n'.join(lines)
