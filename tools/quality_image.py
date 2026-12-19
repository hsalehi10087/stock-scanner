"""تصویر رنگی «امتیاز کیفیت هفتگی» — برای هر بازار یک تصویر.
Usage: python tools/quality_image.py <font_dir> <data_dir> <out_dir>   ← فایل‌های weekly_<jp|us|cn|tw>.json را می‌خواند
فونت‌ها: Titr.bold.ttf (تیتر) و Nazanin.regular.ttf (متن). خروجی: <out_dir>/quality_<m>.png و فهرست مسیرها."""
import datetime as dt
import html
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from leaders_image import jalali  # noqa: E402

FA = str.maketrans('0123456789.', '۰۱۲۳۴۵۶۷۸۹٫')
CJK = re.compile(r'[぀-ヿ㐀-鿿가-힯＀-￯]')
MARKETS = {  # نام، پرچم، رنگ اصلی، رنگ دوم
    'jp': ('ژاپن', '🇯🇵', '#ef4444', '#f97316'),
    'us': ('آمریکا', '🇺🇸', '#3b82f6', '#8b5cf6'),
    'cn': ('چین', '🇨🇳', '#dc2626', '#eab308'),
    'tw': ('تایوان', '🇹🇼', '#10b981', '#06b6d4'),
}
CRIT = [('growth', 'رشد پیوسته'), ('cash', 'پشتوانه‌ی نقدی'), ('profit', 'سودآوری'),
        ('momentum', 'مومنتوم'), ('analysts', 'تحلیلگران')]
STAR = {5: '#fbbf24', 4: '#34d399', 3: '#60a5fa', 2: '#a78bfa', 1: '#94a3b8', 0: '#64748b'}


def esc(s):
    return html.escape(str(s))


def num(s):
    return f'<bdi dir="ltr">{str(s).translate(FA)}</bdi>'


def row(i, m, r):
    t = r['ticker'].replace('.T', '') if m == 'jp' else r['ticker']
    nm = CJK.sub('', str(r.get('name') or '')).strip(' -,')[:34]
    sc = int(r['score'])
    col = STAR[sc]
    fl = r.get('flags') or {}
    dots = ''.join(f'<i class="d {"on" if fl.get(k) else "off"}" title="{esc(n)}"></i>' for k, n in CRIT)
    chips = []
    peg = (r.get('badges') or {}).get('peg')
    if peg is not None and 0 < peg < 50:
        chips.append(f'<span class="chip peg">PEG {num(f"{peg:.2f}")}</span>')
    if (r.get('badges') or {}).get('dilution_pct', 0) > 3:
        chips.append('<span class="chip warn">⚠️ رقیق‌شدن</span>')
    if r.get('known', 5) < 5:
        chips.append(f'<span class="chip unk">{num(5 - r["known"])} نامعلوم</span>')
    return (f'<div class="r" style="border-right-color:{col}"><div class="n">{num(i)}</div>'
            f'<div class="t"><b><bdi dir="ltr">{esc(t)}</bdi></b><span class="nm"><bdi dir="ltr">{esc(nm)}</bdi></span></div>'
            f'<div class="ch">{"".join(chips)}</div><div class="dots">{dots}</div>'
            f'<div class="st" style="color:{col}">{"★" * sc}<span>{"★" * (5 - sc)}</span></div></div>')


def build(m, v, font):
    fa, flag, c1, c2 = MARKETS[m]
    dist = v.get('distribution', {})
    d5, d4 = dist.get('5', 0), dist.get('4', 0)
    rows = ''.join(row(i, m, r) for i, r in enumerate(v['top'], 1))
    dropped = ''
    if v.get('dropped'):
        dropped = '<div class="drop">🔻 از ⭐۵ هفته‌ی قبل افت کردند: ' + '، '.join(
            f'<bdi dir="ltr">{esc(x["ticker"].replace(".T", "") if m == "jp" else x["ticker"])}</bdi> (⭐{num(x["score"])})'
            for x in v['dropped'][:10]) + '</div>'
    legend = ''.join(f'<span><i class="d on"></i>{esc(n)}</span>' for _, n in CRIT)
    bars = ''.join(
        f'<div class="b"><div class="bar" style="height:{max(4, 70 * dist.get(str(s), 0) // (max(dist.values()) or 1))}px;background:{STAR[s]}"></div>'
        f'<small>{num(dist.get(str(s), 0))}</small><em style="color:{STAR[s]}">★{num(s)}</em></div>' for s in range(5, -1, -1))
    day = dt.date.fromisoformat(v['date'])
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
*{{box-sizing:border-box}}
body{{margin:0;width:820px;padding:22px;background:#0b1020;color:#eef2fa;font-family:N,'DejaVu Sans',sans-serif;font-size:21px;line-height:1.5}}
.hd{{background:linear-gradient(120deg,{c1},{c2});border-radius:20px;padding:16px 24px;display:flex;justify-content:space-between;align-items:center}}
h1{{font-family:T,'DejaVu Sans';font-weight:400;font-size:36px;margin:0;color:#fff}}
.hd .sub{{color:#fff;opacity:.92;font-size:20px}}
.sum{{display:flex;gap:12px;margin:14px 0}}
.box{{flex:1;background:#151c33;border-radius:16px;padding:10px 16px;border-top:4px solid #fbbf24}}
.box.g{{border-top-color:#34d399}} .box.b2{{border-top-color:#60a5fa}}
.box b{{font-family:T,'DejaVu Sans';font-weight:400;font-size:30px;display:block}} .box span{{color:#9fb0c8;font-size:18px}}
.hist{{flex:1.6;background:#151c33;border-radius:16px;padding:8px 14px;display:flex;justify-content:space-around;align-items:flex-end;height:112px}}
.b{{text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}}
.bar{{width:26px;border-radius:6px 6px 0 0}} .b small{{font-size:15px;color:#cbd5e1;line-height:1.1}} .b em{{font-style:normal;font-size:16px;line-height:1.1}}
.r{{display:flex;align-items:center;gap:10px;background:#131a30;border-radius:14px;border-right:6px solid;padding:7px 14px;margin-bottom:7px}}
.r:nth-child(even){{background:#17203b}}
.n{{width:34px;text-align:center;color:#7d8aa5;font-size:22px}}
.t{{flex:1;display:flex;flex-direction:column;min-width:0}} .t b{{font-size:25px;color:#fff}} .nm{{color:#9fb0c8;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-family:'DejaVu Sans',N}}
.ch{{display:flex;gap:6px}} .chip{{border-radius:20px;padding:0 10px;font-size:16px}}
.peg{{background:#12363a;color:#5eead4}} .warn{{background:#4a2d12;color:#fdba74}} .unk{{background:#2a2f45;color:#94a3b8}}
.dots{{display:flex;gap:5px}} .d{{display:inline-block;width:15px;height:15px;border-radius:50%;margin-left:5px}}
.dots .d{{margin:0}} .on{{background:#34d399;box-shadow:0 0 6px #34d39988}} .off{{background:#2b3350}}
.st{{width:120px;text-align:left;font-size:22px;letter-spacing:1px;direction:ltr}} .st span{{color:#2b3350}}
.lg{{margin-top:12px;background:#111830;border-radius:14px;padding:10px 16px;color:#b6c3da;font-size:18px;display:flex;flex-wrap:wrap;gap:6px 18px}}
.lg span{{display:inline-flex;align-items:center}}
.drop{{margin-top:10px;background:#3b1a22;color:#fda4af;border-radius:14px;padding:8px 16px;font-size:19px}}
.ft{{margin-top:12px;text-align:center;color:#7d8aa5;font-size:17px}}
</style><body>
<div class="hd"><h1>{flag} امتیاز کیفیت رشد — {fa}</h1><div class="sub">هفتگی · {esc(str(jalali(int(day.strftime('%Y%m%d')))).translate(FA))}</div></div>
<div class="sum"><div class="box"><b>{num(d5)}</b><span>سهم با ★۵</span></div><div class="box g"><b>{num(d4)}</b><span>سهم با ★۴</span></div>
<div class="box b2"><b>{num(v.get('scored', 0))}</b><span>سهم امتیاز گرفتند</span></div><div class="hist">{bars}</div></div>
{rows}{dropped}
<div class="lg">{legend}<span style="color:#7d8aa5">دایره‌ی سبز = معیار را دارد · خاکستری = ندارد یا نامعلوم</span></div>
<div class="ft">۲۰ سهم برتر · صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست.</div></body></html>"""


def main():
    font, data, out = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for m in MARKETS:
            try:
                v = json.loads((data / f'weekly_{m}.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if not v.get('top'):
                continue
            f = out / f'quality_{m}.html'
            f.write_text(build(m, v, font.as_uri()), encoding='utf-8')
            pg = b.new_page(viewport={'width': 820, 'height': 800}, device_scale_factor=2, java_script_enabled=False)
            pg.goto(f.as_uri(), wait_until='load')
            pg.wait_for_timeout(600)
            png = out / f'quality_{m}.png'
            pg.screenshot(path=str(png), full_page=True)
            pg.close()
            paths.append(str(png))
        b.close()
    print('\n'.join(paths))


if __name__ == '__main__':
    main()
