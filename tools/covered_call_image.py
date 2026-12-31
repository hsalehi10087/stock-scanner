"""تصویر «کاورد کال ایران». Usage: python tools/covered_call_image.py <font_dir> <out.png>
فونت‌ها: Titr.bold.ttf (B Titr) و Nazanin.regular.ttf (B Nazanin). ورودی: data/iran_growth/covered_today.json
(خروجی iran/browser/covered_call_screen.js، عیناً)."""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from leaders_image import jalali  # noqa: E402

DATA = ROOT / 'data' / 'iran_growth' / 'covered_today.json'
FA = str.maketrans('0123456789.,', '۰۱۲۳۴۵۶۷۸۹٫٬')
LATIN = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')


def num(s):
    return f'<bdi dir="ltr">{str(s).translate(FA)}</bdi>'


def pc(v, d=1):
    return num(f'{v:.{d}f}') + '٪'


def card(i, x, good):
    cls = 'good' if good else 'weak'
    msg = ('بهتر از سپرده‌ی بدون ریسک' if good else 'کمتر از سپرده‌ی بدون ریسک')
    return (f'<div class="card {cls}"><div class="top"><span class="sym">{num(i)}. {html.escape(x["sym"])}</span>'
            f'<span>سهم <b>{html.escape(x["und"])}</b></span></div>'
            f'<div class="step">① سهم را بخرید ({num(format(x["S"], ",.0f"))} ریال) &nbsp; ② این کال را بفروشید '
            f'(دریافت {num(format(x["bid"], ",.0f"))} ریال)</div>'
            f'<div class="grid"><div><small>قیمت اعمال</small><b>{num(format(x["K"], ",.0f"))}</b></div>'
            f'<div><small>مانده تا سررسید</small><b>{num(x["dte"])} روز</b></div>'
            f'<div><small>محافظت در برابر افت</small><b>{pc(x["prot"])}</b></div>'
            f'<div><small>معامله‌ی امروز</small><b>{num(format(x["trades"], ",d"))}</b></div></div>'
            f'<div class="ret {cls}">اگر سهم تغییر نکند: <b>{pc(x["flat"], 2)}</b> سود در {num(x["dte"])} روز '
            f'(سالانه {pc(x["ann"], 0)}) · {msg} ({pc(x["rf"], 2)})</div>'
            f'<div class="more">سقف سود اگر اعمال شود: {pc(x["maxr"], 2)} · سهم {pc(abs(x["itm"]))} '
            f'{"بالاتر" if x["itm"] >= 0 else "پایین‌تر"} از قیمت اعمال است</div></div>')


def build(font_dir):
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if d.get('error') or 'beat' not in d:
        raise SystemExit('covered_today.json معتبر نیست: ' + json.dumps(d, ensure_ascii=False)[:200])
    day = num(jalali(d['date']).translate(LATIN))
    if d['beat']:
        body = '<h2>✅ بهتر از سپرده‌ی بدون ریسک</h2>' + ''.join(card(i, x, True) for i, x in enumerate(d['beat'], 1))
    else:
        body = ('<h2>امروز موردی نبود</h2><div class="box">هیچ کاورد کال نقدشونده‌ای بازدهی بالاتر از سپرده‌ی بدون ریسک '
                'نداشت. بهترین‌ها برای مقایسه در زیر آمده است.</div><h2>بهترین‌های امروز (زیر نرخ بدون ریسک)</h2>'
                + ''.join(card(i, x, False) for i, x in enumerate(d['best'], 1)))
    font = pathlib.Path(font_dir).resolve().as_uri()
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:24px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:25px;line-height:1.5}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:27px;margin:24px 0 10px}}
.sub,.foot,small,.more{{color:#a9bbd0}} .sub{{font-size:22px}}
.card,.box{{background:#1a2635;border-radius:16px;padding:12px 18px;margin-bottom:14px}}
.card.good{{border-right:7px solid #5fe09b}} .card.weak{{border-right:7px solid #ffd166}}
.top{{display:flex;justify-content:space-between;align-items:center}} .sym{{font-family:T;font-size:30px;color:#ffd166}}
.step{{font-size:23px;margin:4px 0}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;margin:6px 0 8px}}
small{{display:block;font-size:19px}} .grid b{{font-size:27px}}
.ret{{border-radius:10px;padding:4px 12px;font-size:24px}} .ret.good{{background:#15432f}} .ret.weak{{background:#4a3d12}}
.more{{font-size:20px;margin-top:5px}} .foot{{font-size:21px;margin-top:8px}}
</style><body><h1>🛡 کاورد کال ایران</h1>
<div class="sub">جلسه‌ی {day} · نرخ بدون ریسک بازار {num(d['rate'])}٪ سالانه · {num(d['eligible'])} کال نقدشونده بررسی شد</div>
{body}
<h2>راهنما</h2><div class="box foot">
<b>کاورد کال:</b> سهم را می‌خرید و همان لحظه کالِ آن را می‌فروشید و پریمیوم را می‌گیرید. سود شما محدود می‌شود، ولی تا اندازه‌ی پریمیوم در برابر افت محافظت دارید.<br>
<b>سود اگر سهم تغییر نکند:</b> پریمیوم منهای بخشی که ارزش ذاتی کال است؛ یعنی فقط «ارزش زمانی». پریمیوم با قیمت خرید کال حساب شده تا واقع‌بینانه باشد.<br>
<b>هشدار:</b> سهم باید تا سررسید بلوکه بماند و ریسک افت سهم با شماست. کارمزد و مالیات حساب نشده. توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


def main():
    from playwright.sync_api import sync_playwright
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    page = out.with_suffix('.html')
    page.write_text(build(font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 760, 'height': 600}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page.as_uri(), wait_until='load')
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True)
        b.close()


if __name__ == '__main__':
    main()
