"""تصویر «موقعیت های آپشن ایران». Usage: python tools/options_image.py <font_dir> <out.png>
فونت‌ها: Titr.bold.ttf (B Titr) و Nazanin.regular.ttf (B Nazanin). ورودی: data/iran_growth/options_today.json"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from leaders_image import jalali  # noqa: E402

DATA = ROOT / 'data' / 'iran_growth'
FA = str.maketrans('0123456789.,', '۰۱۲۳۴۵۶۷۸۹٫٬')


def num(s):
    return f'<bdi dir="ltr">{str(s).translate(FA)}</bdi>'


def date_line(d):
    """اگر پیام متنی تاریخ قیمت‌ها را اصلاح کرده (تاریخچه یک جلسه عقب)، همان نوشته شود."""
    msg = DATA / 'options_message.txt'
    line = msg.read_text(encoding='utf-8').splitlines()[1] if msg.exists() else ''
    m = re.match(r'قیمت‌ها: ([^|]+)\|', line)
    return 'قیمت‌ها: ' + num(m.group(1).strip()) if m else 'جلسه‌ی ' + num(jalali(d['date']).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')))


def card(i, x, side):
    be = abs(x['be'])
    lvl, word = ('g', 'نزدیک') if be <= 8 else (('y', 'متوسط') if be <= 15 else ('r', 'دور'))
    way = 'بالا برود' if side == 'call' else 'پایین بیاید'
    ratio = num(f"{x['ratio']:.1f}")

    def cell(label, value):
        return f'<div><small>{label}</small><b>{value}</b></div>'

    return (f'<div class="card {side}"><div class="top"><span class="sym">{num(i)}. {html.escape(x["sym"])}</span>'
            f'<span>روی سهم <b>{html.escape(x["und"])}</b></span></div><div class="grid">'
            + cell('قیمت آپشن (ریال)', num(f"{x['prem']:,.0f}"))
            + cell('قیمت سهم', num(f"{x['S']:,.0f}"))
            + cell('قیمت اعمال', num(f"{x['K']:,.0f}"))
            + cell('مانده تا سررسید', f"{num(x['dte'])} روز")
            + f'</div><div class="be {lvl}">برای سربه‌سر شدن، سهم باید {num(f"{be:.1f}")}٪ {way} <em>({word})</em></div>'
            f'<div class="more">گرانی: {ratio} برابر · معامله‌ی امروز: {num(format(x["trades"], ",d"))} · '
            f'سررسید {num(x["exp"])}</div></div>')


def build(font_dir):
    d = json.loads((DATA / 'options_today.json').read_text(encoding='utf-8'))
    c = d['cov']
    body = ''
    for side, key, title, empty in (('call', 'calls', '📈 کال‌ها: سود در صورت رشد سهم', 'امروز کال مناسبی نبود.'),
                                    ('put', 'puts', '📉 پوت‌ها: سود در صورت افت سهم', 'امروز پوت مناسبی نبود.')):
        items = [x for x in d.get(key, []) if x['ratio'] <= 2.0]
        body += f'<h2>{title}</h2>'
        body += ''.join(card(i, x, side) for i, x in enumerate(items, 1)) if items else f'<div class="box">{empty}</div>'
    font = pathlib.Path(font_dir).resolve().as_uri()
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:24px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:25px;line-height:1.5}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:27px;margin:24px 0 10px}}
.sub,.foot,small,.more{{color:#a9bbd0}} .sub{{font-size:22px}}
.card,.box{{background:#1a2635;border-radius:16px;padding:12px 18px;margin-bottom:14px}}
.card.call{{border-right:7px solid #5fe09b}} .card.put{{border-right:7px solid #ff6b6b}}
.top{{display:flex;justify-content:space-between;align-items:center}} .sym{{font-family:T;font-size:30px;color:#ffd166}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;margin:6px 0 8px}}
small{{display:block;font-size:19px}} .grid b{{font-size:28px}}
.be{{border-radius:10px;padding:4px 12px;font-size:26px}} em{{font-style:normal}}
.be.g{{background:#15432f}} .be.y{{background:#4a3d12}} .be.r{{background:#4d1f26}}
.more{{font-size:20px;margin-top:5px}} .foot{{font-size:21px;margin-top:8px}}
</style><body><h1>🎯 موقعیت‌های آپشن ایران</h1>
<div class="sub">{date_line(d)} · از {num(format(c['total'], ',d'))} قرارداد، {num(d['liq'])} تا نقدشونده بودند</div>
{body}
<h2>راهنما</h2><div class="box foot">
<b>سربه‌سر:</b> حرکتی که سهم تا سررسید باید بکند تا پول آپشن برگردد. سبز تا {num(8)}٪، زرد تا {num(15)}٪، قرمز بیشتر.<br>
<b>گرانی:</b> نوسان قیمت‌گذاری‌شده در آپشن نسبت به نوسان واقعی سهم؛ هرچه به {num(1)} نزدیک‌تر، ارزان‌تر (تقریبی).<br>
<b>هشدار:</b> خریدار آپشن ممکن است کل پولش را از دست بدهد. این گزارش توصیه‌ی خرید نیست.</div></body></html>"""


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
