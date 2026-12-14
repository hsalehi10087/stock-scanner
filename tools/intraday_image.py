"""تصویر روزانه‌ی «اسکن درون‌روزی آمریکا». Usage: python tools/intraday_image.py <font_dir> <out.png>
فونت‌ها: Titr.bold.ttf (تیتر) و Nazanin.regular.ttf (متن). آخرین روز ثبت‌شده در data/intraday را می‌خواند."""
import datetime as dt
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from leaders_image import jalali  # noqa: E402

FA = str.maketrans('0123456789.', '۰۱۲۳۴۵۶۷۸۹٫')
LAB = {'drop': '🔴 افت شدید', 'ma50': '🔴 شکست میانگین ۵۰ روزه'}


def num(s):
    return f'<bdi dir="ltr">{str(s).translate(FA)}</bdi>'


def pct(v):
    return f'<span class="{"up" if v > 0 else "dn"}">{"▲" if v > 0 else "▼"}{num(f"{abs(v):.1f}")}٪</span>'


def load_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def day_files():
    return sorted((ROOT / 'data' / 'intraday').glob('20*.jsonl'))


def rows(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def jdate(d):
    return jalali(int(d.strftime('%Y%m%d')))


def fund(t, price, metrics, iv):
    m, v = metrics.get(t) or {}, iv.get(t) or {}
    out = []
    if m.get('revenue_growth_pct') is not None:
        out.append('رشد فروش ' + pct(m['revenue_growth_pct']))
    if v.get('iv'):
        r = price / v['iv']
        tag = 'ارزان' if r < 0.8 else ('حدود ارزش' if r <= 1.2 else 'گران')
        out.append(f'قیمت به ارزش ذاتی {num(f"{r:.2f}")} ({tag})')
    elif v.get('reason') == 'debt':
        out.append('ارزش ذاتی: بدهی بیشتر از ارزش جریان نقد')
    elif v.get('reason') == 'loss':
        out.append('ارزش ذاتی: زیان‌ده؛ قابل محاسبه نیست')
    return ' · '.join(out)


def table(head, body):
    if not body:
        return '<div class="box">هشداری ثبت نشد.</div>'
    return '<table><tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr>' + body + '</table>'


def cells(x):
    return f'<td>{num(x["price"])}$</td><td>{pct(x["chg"])}</td><td>{num(x["rvol"])} برابر</td></tr>'


def build(font_dir):
    files = day_files()
    day = dt.date.fromisoformat(files[-1].stem)
    metrics = load_json(ROOT / 'data' / 'ai_stocks' / 'metrics.json').get('stocks', {})
    iv = load_json(ROOT / 'data' / 'quality' / 'iv_cache.json')
    risk = ''.join(
        f'<tr><td class="t">{html.escape(x["ticker"])}</td><td>{LAB[x["signal"]]}'
        f'<small>{fund(x["ticker"], x["price"], metrics, iv)}</small></td>' + cells(x)
        for x in rows(files[-1]) if x['signal'] in LAB)
    monday = day - dt.timedelta(days=day.weekday())
    stars = ''
    for f in files:
        d = dt.date.fromisoformat(f.stem)
        if d < monday:
            continue
        seen = set()
        for x in rows(f):
            if x['urgent'] and x['signal'] not in LAB and x['ticker'] not in seen:
                seen.add(x['ticker'])
                stars += f'<tr><td class="t">{html.escape(x["ticker"])}</td><td>{jdate(d)}</td>' + cells(x)
    font = pathlib.Path(font_dir).resolve().as_uri()
    return day, f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:820px;padding:26px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:23px;line-height:1.5}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:35px}} h2{{font-size:25px;margin:22px 0 8px}}
.sub,.foot{{color:#9fb0c4}} .foot{{font-size:18px;margin-top:18px}} small{{display:block;font-size:18px;color:#9fb0c4}}
table{{width:100%;border-collapse:collapse;background:#1a2635;border-radius:14px;overflow:hidden}}
td,th{{padding:9px 8px;border-bottom:1px solid #2a3a50;text-align:center}} th{{font-family:T;font-weight:400;color:#9fb0c4;font-size:16px}}
td.t{{font-family:T;font-size:22px;color:#ffd166}} .up{{color:#5fe09b}} .dn{{color:#ff6b6b}}
.box{{background:#1a2635;border-radius:12px;padding:9px 14px}}
</style><body><h1>⚡ اسکن درون‌روزی آمریکا</h1>
<div class="sub">هشدارهای ثبت‌شده‌ی {jdate(day)}</div>
<h2>هشدار ریسک سهم‌های زیر نظر</h2>{table(['نماد', 'هشدار', 'قیمت هشدار', 'تغییر روز', 'حجم'], risk)}
<h2>هشدارهای صعودی ⭐ این هفته</h2>{table(['نماد', 'تاریخ', 'قیمت هشدار', 'تغییر روز', 'حجم'], stars)}
<div class="foot">قیمت‌ها مربوط به لحظه‌ی هشدار است، نه قیمت فعلی. حجم = برآورد حجم کل روز نسبت به میانگین ۲۰ روزه.<br>
ارزش ذاتی تخمینی است. این گزارش توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


def main():
    from playwright.sync_api import sync_playwright
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    day, text = build(font_dir)
    page = out.with_suffix('.html')
    page.write_text(text, encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 820, 'height': 600}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page.as_uri(), wait_until='load')
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True)
        b.close()
    out.with_suffix('.day').write_text(str(day))


if __name__ == '__main__':
    main()
