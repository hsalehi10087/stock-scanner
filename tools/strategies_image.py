"""تصویر «استراتژی‌های آپشن ایران». Usage: python tools/strategies_image.py <font_dir> <out.png>
ورودی: data/iran_growth/strategies_today.json (خروجی iran/browser/strategies_screen.js، عیناً)."""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from leaders_image import jalali  # noqa: E402

DATA = ROOT / 'data' / 'iran_growth' / 'strategies_today.json'
FA = str.maketrans('0123456789.,', '۰۱۲۳۴۵۶۷۸۹٫٬')
LATIN = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')


def num(s):
    return f'<bdi dir="ltr">{str(s).translate(FA)}</bdi>'


def pc(v, d=1):
    return num(f'{v:.{d}f}') + '٪'


def rl(v):
    return num(format(round(v), ',d'))


def card(title, x, lines, color='#5fe09b'):
    body = ''.join(f'<div class="ln">{l}</div>' for l in lines)
    return (f'<div class="card" style="border-right-color:{color}"><div class="top"><span class="sym">{html.escape(title)}</span>'
            f'<span>سهم <b>{html.escape(x["und"])}</b> · {num(x.get("dte", x.get("dteF", "")))} روز</span></div>{body}</div>')


def sections(d):
    S = []
    def sec(name, why, cards):
        S.append(f'<h2>{name}</h2><div class="why">{why}</div>' + (''.join(cards) if cards else '<div class="box">امروز مورد مناسبی نبود.</div>'))
    sec('۱) پوت محافظ', 'سهم + خرید پوت = حد ضرر مشخص؛ بیمه‌ی ارزان‌تر بهتر است.',
        [card(x['put'], x, [f'سهم را بخرید ({rl(x["S"])}) و پوت با اعمال {rl(x["K"])} را بخرید ({rl(x["pr"])} ریال)',
                            f'هزینه‌ی بیمه: <b>{pc(x["ins"])}</b> · بیشترین ضرر تا سررسید: <b>{pc(x["maxLoss"])}</b>']) for x in d['married']])
    sec('۲) کالر', 'سهم + خرید پوت + فروش کال؛ پریمیوم کال بیمه را می‌پردازد، سود سقف دارد.',
        [card(x['put'] + ' + ' + x['call'], x, [f'پوت {rl(x["Kp"])} بخرید، کال {rl(x["Kc"])} بفروشید؛ خالص {("پرداخت " if x["net"] > 0 else "دریافت ")}{rl(abs(x["net"]))} ریال',
                                                (f'بیشترین ضرر <b>{pc(x["maxLoss"])}</b>' if x["maxLoss"] >= 0 else f'<b>بدون ضرر</b> (کمترین سود {pc(-x["maxLoss"])})') + f' · بیشترین سود <b>{pc(x["maxGain"])}</b> · نرخ بدون ریسک {pc(x["rf"])}']) for x in d['collar']])
    sec('۳) اسپرد کال صعودی', 'خرید کال پایین‌تر و فروش کال بالاتر؛ ضرر و سود هر دو محدود.',
        [card(x['buy'] + ' / ' + x['sell'], x, [f'بخرید {rl(x["K1"])} و بفروشید {rl(x["K2"])}؛ هزینه {rl(x["debit"])} ریال',
                                                f'ضرر حداکثر {pc(x["maxLoss"])} · سود حداکثر <b>{pc(x["maxGain"])}</b> · سر‌به‌سر {pc(x["be"])} بالاتر از قیمت سهم']) for x in d['bullcall']])
    sec('۴) اسپرد پوت نزولی', 'خرید پوت بالاتر و فروش پوت پایین‌تر؛ برای انتظار افت.',
        [card(x['buy'] + ' / ' + x['sell'], x, [f'بخرید {rl(x["K1"])} و بفروشید {rl(x["K2"])}؛ هزینه {rl(x["debit"])} ریال',
                                                f'ضرر حداکثر {pc(x["maxLoss"])} · سود حداکثر <b>{pc(x["maxGain"])}</b> · سر‌به‌سر {pc(x["be"])} پایین‌تر از قیمت سهم']) for x in d['bearput']], )
    sec('۵) استرادل / استرنگل', 'خرید کال و پوت با هم؛ فقط اگر انتظار حرکت بزرگ (به هر سو) دارید. کمترین حرکت لازم اول است.',
        [card(x['kind'] + ' ' + x['call'], x, [f'کال {rl(x["Kc"])} + پوت {rl(x["Kp"])}؛ هزینه‌ی کل {pc(x["cost"])} سهم',
                                               f'سود بعد از رشد <b>{pc(x["up"])}</b> یا افت <b>{pc(x["dn"])}</b>']) for x in d['straddle']], )
    sec('۶) اسپرد تقویمی', 'فروش کال نزدیک و خرید کال دورتر با همان قیمت اعمال؛ از گذر زمان سود می‌برد.',
        [card(x['near'] + ' ← ' + x['far'], {'und': x['und'], 'dte': x['dteF']}, [f'اعمال {rl(x["K"])}؛ هزینه‌ی خالص {rl(x["debit"])} ریال ({pc(x["maxLoss"])} سهم) = بیشترین ضرر',
                                                                        f'پریمیوم فروخته‌شده {pc(x["carry"])} از پریمیوم خریده‌شده']) for x in d['calendar']], )
    sec('۷) آربیتراژ برابری (کانورژن)', 'سهم + خرید پوت + فروش کال با یک قیمت اعمال: سود در سررسید ثابت است؛ فقط اگر از سپرده‌ی بدون ریسک بیشتر باشد ارزش دارد.',
        [card(x['call'] + ' / ' + x['put'], x, [f'سرمایه {rl(x["cost"])} ریال برای هر سهم، تحویل در {rl(x["K"])}',
                                                f'سود قطعی <b>{pc(x["profit"], 2)}</b> در برابر سپرده {pc(x["rf"], 2)} · برتری {pc(x["edge"], 2)}']) for x in d['parity']], )
    return ''.join(S)


def build(font_dir):
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if d.get('error') or 'married' not in d:
        raise SystemExit('strategies_today.json معتبر نیست: ' + json.dumps(d, ensure_ascii=False)[:200])
    day = num(jalali(d['date']).translate(LATIN))
    font = pathlib.Path(font_dir).resolve().as_uri()
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:24px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:24px;line-height:1.5}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:28px;margin:26px 0 2px;color:#ffd166}}
.sub,.why,.foot{{color:#a9bbd0}} .sub{{font-size:22px}} .why{{font-size:20px;margin-bottom:8px}}
.card,.box{{background:#1a2635;border-radius:16px;padding:10px 18px;margin-bottom:12px}}
.card{{border-right:7px solid #5fe09b}} .top{{display:flex;justify-content:space-between;align-items:center}}
.sym{{font-family:T;font-size:26px}} .ln{{font-size:22px}} .foot{{font-size:21px;margin-top:8px}}
</style><body><h1>🧩 استراتژی‌های آپشن ایران</h1>
<div class="sub">جلسه‌ی {day} · نرخ بدون ریسک بازار {num(d['rate'])}٪ سالانه · {num(d['eligible'])} آپشن نقدشونده بررسی شد</div>
{sections(d)}
<h2>راهنما و هشدار</h2><div class="box foot">
خرید با قیمت فروشنده و فروش با قیمت خریدار حساب شده تا واقع‌بینانه باشد. کارمزد، مالیات و بلوکه‌شدن سهم یا وجه تضمین حساب نشده. آربیتراژ برابری از آخرین قیمت سهم استفاده می‌کند و باید قبل از اقدام با قیمت لحظه‌ای چک شود. اسپردها و کالر چند پای هم‌زمان‌اند؛ پای نقدشونده‌ی کمتر را اول بسنجید. توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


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
