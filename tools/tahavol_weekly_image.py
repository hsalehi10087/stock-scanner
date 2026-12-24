"""تصویر هفتگی «عملکرد تحول بنیادی». Usage: python tools/tahavol_weekly_image.py <font_dir> <weekly.json> <out.png>
فونت‌ها: Titr.bold.ttf (تیتر) و Nazanin.regular.ttf (متن)."""
import html
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

FA = str.maketrans('0123456789,.', '۰۱۲۳۴۵۶۷۸۹٬٫')
MAX_ROWS = 20


def esc(s):
    return html.escape(str(s))


def fa(s):
    return str(s).translate(FA)


def num(v, d=0):
    s = f'{abs(v):,.{d}f}'.translate(FA)
    return f'<bdi dir="ltr">{"−" if v < 0 else ""}{s}</bdi>'


def pct(v):
    if v is None:
        return '—'
    c = 'up' if v > 0 else 'dn' if v < 0 else 'fl'
    sign = '+' if v > 0 else ''
    return f'<b class="{c}"><bdi dir="ltr">{sign}{fa(f"{v:.1f}") if v >= 0 else "−" + fa(f"{abs(v):.1f}")}٪</bdi></b>'


def tile(label, value, cls=''):
    return f'<div class="tile {cls}"><div class="tl">{label}</div><div class="tv">{value}</div></div>'


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    s = d['stats']
    n = s['priced']
    avg_cls = 'up' if (s['avg'] or 0) > 0 else 'dn' if (s['avg'] or 0) < 0 else 'fl'
    tiles = ''.join([
        tile('اولین سیگنال', fa(d['first_date']), 'blue'),
        tile('تعداد سیگنال', num(s['signals']), 'blue'),
        tile('سودده', num(s['win']), 'green'),
        tile('زیان‌ده', num(s['loss']), 'red'),
        tile('بدون تغییر', num(s['flat']), 'gray'),
        tile('میانگین بازده', pct(s['avg']), avg_cls),
    ])
    bar = ''
    if n:
        w, l, f = (s['win'] / n * 100, s['loss'] / n * 100, s['flat'] / n * 100)
        bar = (f'<div class="bar"><i style="width:{w:.1f}%;background:#2fbf71"></i><i style="width:{f:.1f}%;background:#6b7a90"></i>'
               f'<i style="width:{l:.1f}%;background:#ef5b5b"></i></div>')
    notes = []
    if n and s['win'] == 0 and s['loss'] == 0:
        notes.append('هنوز قیمتی بعد از سیگنال‌ها ثبت نشده است؛ بازده همه‌ی سهم‌ها صفر است و با باز شدن بازار تغییر می‌کند.')
    elif d['days'] < 7:
        notes.append(f"فقط {num(d['days'])} روز از اولین سیگنال گذشته؛ نتیجه‌ها هنوز زود است و نباید مبنای قضاوت شود.")
    if s.get('best'):
        notes.append(f"بهترین: {esc(s['best'])} {pct(s['best_ret'])}")
    if s.get('worst'):
        notes.append(f"بدترین: {esc(s['worst'])} {pct(s['worst_ret'])}")
    weeks = ''.join(
        f"<tr><td>{fa(w['from'])} تا {fa(w['to'])}</td><td>{num(w['n'])}</td><td class='up'>{num(w['win'])}</td>"
        f"<td class='dn'>{num(w['loss'])}</td><td>{pct(w['avg'])}</td></tr>" for w in d['weeks'])
    rows = ''
    for r in d['rows'][:MAX_ROWS]:
        ret = r['ret']
        c = 'up' if (ret or 0) > 0 else 'dn' if (ret or 0) < 0 else 'fl'
        pr = f"{num(r['entry'])} ← {num(r['last'])}" if r.get('entry') else '—'
        tags = '، '.join(esc(k) for k in r['kinds'])
        rows += (f"<tr class='r-{c}'><td><b>{esc(r['sym'])}</b><div class='nm'>{tags}</div></td><td>{fa(r['date'])}</td>"
                 f"<td>{pr}</td><td>{pct(ret)}</td></tr>")
    more = f"<div class='foot'>و {num(len(d['rows']) - MAX_ROWS)} سیگنال دیگر.</div>" if len(d['rows']) > MAX_ROWS else ''
    price_day = f" · قیمت‌ها تا پایانی {fa(d['price_date'])}" if d.get('price_date') else ''
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:26px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:21px;line-height:1.55}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:26px;margin:18px 0 8px;color:#8fc7ff}}
.sub{{color:#9fb0c4;margin-bottom:14px}}
.tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.tile{{background:#1a2635;border-radius:14px;padding:10px 14px;border-top:5px solid #4aa3ff}}
.tile.green{{border-color:#2fbf71}} .tile.red{{border-color:#ef5b5b}} .tile.gray{{border-color:#6b7a90}}
.tile.up{{border-color:#2fbf71}} .tile.dn{{border-color:#ef5b5b}} .tile.fl{{border-color:#6b7a90}}
.tl{{color:#9fb0c4;font-size:18px}} .tv{{font-family:T;font-size:30px}}
.bar{{display:flex;height:16px;border-radius:8px;overflow:hidden;margin:12px 0;background:#1a2635;direction:ltr}}
.bar i{{display:block;height:100%}}
table{{width:100%;border-collapse:collapse;background:#1a2635;border-radius:14px;overflow:hidden}}
td,th{{padding:6px 10px;border-bottom:1px solid #2a3a50;text-align:right}}
th{{color:#9fb0c4;font-weight:400;font-size:18px;background:#223248}}
tr.r-up{{border-right:5px solid #2fbf71}} tr.r-dn{{border-right:5px solid #ef5b5b}} tr.r-fl{{border-right:5px solid #6b7a90}}
.up{{color:#5fe09b}} .dn{{color:#ff8b8b}} .fl{{color:#b9c4d2}}
.nm{{color:#9fb0c4;font-size:16px}}
.note{{background:#33290f;color:#f3c55f;border-radius:12px;padding:8px 14px;margin:12px 0;font-size:20px}}
.foot{{color:#9fb0c4;font-size:18px;margin-top:10px}}
</style><body><h1>📊 عملکرد تحول بنیادی</h1>
<div class="sub">گزارش هفتگی {fa(d['date'])}{price_day}</div>
<div class="tiles">{tiles}</div>{bar}
{''.join(f'<div class="note">{x}</div>' for x in notes)}
<h2>هفته به هفته</h2>
<table><tr><th>هفته (شنبه تا جمعه)</th><th>سیگنال</th><th>سودده</th><th>زیان‌ده</th><th>میانگین</th></tr>{weeks}</table>
<h2>سیگنال‌ها از بهترین به بدترین</h2>
<table><tr><th>نماد و نوع تحول</th><th>تاریخ سیگنال</th><th>قیمت ورود ← امروز (ریال)</th><th>بازده</th></tr>{rows}</table>{more}
<div class="foot">قیمت ورود = آخرین قیمت پایانی پیش از انتشار سیگنال؛ بازده با تعدیل افزایش سرمایه و سود نقدی حساب شده و کارمزد و مالیات ندارد.
سودده یعنی قیمت بالاتر از قیمت ورود است. منبع: کدال و بورس تهران. این گزارش توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


def main():
    font_dir, src, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]).resolve()
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    page_file = out.with_suffix('.html')
    page_file.write_text(build(data, font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={'width': 760, 'height': 900}, device_scale_factor=2, java_script_enabled=False)
        page.goto(page_file.as_uri(), wait_until='load')
        page.wait_for_timeout(800)
        page.screenshot(path=str(out), full_page=True)
        b.close()


if __name__ == '__main__':
    main()
