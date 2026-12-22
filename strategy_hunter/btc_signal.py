"""هشدار روزانه‌ی «سیگنال محتاط بیت‌کوین» (روش e4eeca06e0) — فقط وقتی خرید یا فروش تازه بدهد.

قانون همان فایل strategy_hunter/specs/e4eeca06e0-btc-prudential-signal.yaml است و با همان موتور (engine.py) حساب می‌شود.
داده: کندل روزانه‌ی BTC/USD از Alpaca (کندل ناتمام امروز کنار گذاشته می‌شود). سیگنال روی بسته‌شدن دیروز (UTC) است
و طبق موتور، اجرا در بازگشایی کندل بعد (یعنی همین حالا).
خروجی: یک عکس رنگی با فونت B Titr و B Nazanin که با sendPhoto به تلگرام می‌رود. هیچ سفارشی ثبت نمی‌شود.

اجرا: python3 strategy_hunter/btc_signal.py [--force]
  --force: حتی بدون سیگنال تازه، وضعیت فعلی را بفرست (برای آزمایش).
متغیرها: PERSIAN_FONT_DIR (پوشه‌ی Titr.bold.ttf و Nazanin.regular.ttf)، TELEGRAM_BOT_TOKEN، TELEGRAM_CHAT_ID،
OUT_PNG (اختیاری: فقط عکس را بساز و نفرست).
"""
import datetime as dt
import html
import json
import os
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'tools'))
import alpaca_test as A  # noqa: E402
import engine as E  # noqa: E402
from leaders_image import jalali  # noqa: E402

SPEC_ID = 'e4eeca06e0-btc-prudential-signal'
STATE = ROOT / 'data' / 'strategy_hunter' / 'btc_signal_state.json'

LOOK = {   # برچسب، رنگ اصلی، رنگ پس‌زمینه‌ی کارت، توضیح
    'buy': ('خرید', '#22c55e', '#0f2a1c', 'سیگنال تازه‌ی ورود: بیت‌کوین بالای میانگین ۲۰۰ روزه با RSI و حجم تأییدشده'),
    'sell': ('فروش', '#ef4444', '#2e1114', 'سیگنال تازه‌ی خروج: دو بسته‌شدن پشت سر هم زیر میانگین ۵۰ روزه'),
    'hold': ('نگه‌داری', '#38bdf8', '#0f2233', 'بدون تغییر: داخل بازار بمان'),
    'cash': ('نقد', '#94a3b8', '#1a2230', 'بدون تغییر: بیرون از بازار بمان'),
}


def fa(x):
    return str(x).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def position_series(x, spec):
    """وضعیت بعد از هر بسته‌شدن، مثل engine.simulate (بدون حد ضرر/سود که این روش ندارد): ۱ داخل، ۰ بیرون."""
    ent, exi = E.evaluate_expr(x, spec['entry']).values, E.evaluate_expr(x, spec['exit']).values
    pos, out = 0, []
    for e, q in zip(ent, exi):
        if pos == 0 and e:
            pos = 1
        elif pos == 1 and q:
            pos = 0
        out.append(pos)
    return out


def compute():
    spec = yaml.safe_load(open(HERE / 'specs' / f'{SPEC_ID}.yaml', encoding='utf-8'))
    df, _ = A.load_alpaca('BTC-USD', '2015-01-01T00:00:00Z')
    today = dt.datetime.now(dt.timezone.utc).date()
    df = df[df.index.date < today]                      # فقط کندل‌های بسته‌شده
    x = E.build_frame(df, spec)
    pos = position_series(x, spec)
    now, prev = pos[-1], pos[-2]
    sig = 'buy' if now and not prev else 'sell' if prev and not now else 'hold' if now else 'cash'
    last = x.iloc[-1]
    return {'signal': sig, 'bar_date': str(x.index[-1].date()), 'close': float(last.close),
            'sma50': float(last.sma50), 'sma200': float(last.sma200), 'rsi14': float(last.rsi14)}


def page(info, font_dir):
    label, color, bg, why = LOOK[info['signal']]
    d = dt.date.fromisoformat(info['bar_date'])
    jd = jalali(int(d.strftime('%Y%m%d')))
    font = pathlib.Path(font_dir).resolve().as_uri()
    money = lambda v: fa(f'{v:,.0f}')
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:720px;padding:28px;box-sizing:border-box;background:#0b1220;color:#eef3f9;font-family:N,'DejaVu Sans';font-size:24px;line-height:1.6}}
h1{{font-family:T;font-weight:400;font-size:34px;margin:0}}
.sub{{color:#9fb0c4;font-size:21px}}
.card{{margin:20px 0;border:3px solid {color};background:{bg};border-radius:22px;padding:22px;text-align:center}}
.sig{{font-family:T;font-size:96px;line-height:1.25;color:{color}}}
.why{{font-size:24px;color:#eef3f9}}
table{{width:100%;border-collapse:collapse;background:#141e2e;border-radius:14px;overflow:hidden}}
td{{padding:9px 14px;border-bottom:1px solid #24324a}} td.k{{color:#9fb0c4}} td.v{{font-family:T;text-align:left;direction:ltr}}
.foot{{color:#9fb0c4;font-size:18px;margin-top:16px;text-align:center}}
</style><body><h1>سیگنال محتاط بیت‌کوین</h1>
<div class="sub">بر اساس بسته‌شدن روز {html.escape(jd)} (UTC) — اجرای سیگنال: بازگشایی روز بعد</div>
<div class="card"><div class="sig">{label}</div><div class="why">{why}</div></div>
<table><tr><td class="k">قیمت بسته‌شدن</td><td class="v">{money(info['close'])} $</td></tr>
<tr><td class="k">میانگین ۵۰ روزه</td><td class="v">{money(info['sma50'])} $</td></tr>
<tr><td class="k">میانگین ۲۰۰ روزه</td><td class="v">{money(info['sma200'])} $</td></tr>
<tr><td class="k">RSI چهارده‌روزه</td><td class="v">{fa(f"{info['rsi14']:.1f}")}</td></tr></table>
<div class="foot">فقط هشدار است؛ هیچ سفارشی ثبت نمی‌شود و توصیه‌ی مالی نیست.</div></body></html>"""


def render(info, font_dir, out):
    from playwright.sync_api import sync_playwright
    out = pathlib.Path(out).resolve()
    h = out.with_suffix('.html')
    h.write_text(page(info, font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 720, 'height': 600}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(h.as_uri(), wait_until='load')
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True)
        b.close()
    return out


def send(png, info):
    import requests
    tok = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chats = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip() and c.strip() != 'none']
    if not tok or not chats:
        print('(telegram skipped)')
        return True
    cap = f"<b>سیگنال محتاط بیت‌کوین: {LOOK[info['signal']][0]}</b>"
    ok = True
    for c in chats:
        with open(png, 'rb') as f:
            r = requests.post(f'https://api.telegram.org/bot{tok}/sendPhoto', timeout=60,
                              data={'chat_id': c, 'caption': cap, 'parse_mode': 'HTML'}, files={'photo': f})
        if r.status_code != 200 or '"ok":true' not in r.text:
            print(f'❌ sendPhoto {r.status_code} {r.text[:200]}', file=sys.stderr)
            ok = False
    return ok


def main():
    force = '--force' in sys.argv
    info = compute()
    print(json.dumps(info, ensure_ascii=False))
    state = json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    fresh = info['signal'] in ('buy', 'sell') and state.get('notified_bar') != info['bar_date']
    if not (fresh or force):
        print('بدون سیگنال تازه؛ چیزی فرستاده نشد.')
        return
    font_dir = os.environ['PERSIAN_FONT_DIR']
    out = os.getenv('OUT_PNG') or '/tmp/btc_signal.png'
    png = render(info, font_dir, out)
    if os.getenv('OUT_PNG'):
        print(f'image: {png}')
        return
    if not send(png, info):
        sys.exit(1)
    if fresh:
        STATE.write_text(json.dumps({'notified_bar': info['bar_date'], 'signal': info['signal']}, ensure_ascii=False,
                                    indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
