"""اسکن روزانه‌ی سهام آمریکا (NASDAQ + NYSE/AMEX): سهم‌هایی که امروز بیش از ۱۰٪ رشد کرده‌اند.

منابع (بدون کلید): فهرست نمادها از nasdaqtrader.com، قیمت‌ها از Yahoo (yfinance).
خروجی: جدول تصویری + خلاصه به تلگرام، و فایل تاریخچه‌ی CSV در data/gainers/YYYY-MM-DD.csv
"""
import io
import os
import re
import sys

import pandas as pd
import requests
import yfinance as yf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'market_summary'))
import summary as S  # noqa: E402
import text_card as TC  # noqa: E402
import signal_tracker as T  # noqa: E402
import quality as Q  # noqa: E402
import follow as FW  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST_DIR = os.path.join(ROOT, 'data', 'gainers')
THRESHOLD = 10.0
MIN_PRICE = 5.0  # زیر این قیمت نویز سهام پِنی/پامپ‌ودامپ زیاد است
MIN_VOLUME = 100_000
FILTER_DATE = '2026-11-13'  # از این تاریخ فیلتر قیمت/حجم/کیفیت فعال است؛ سیگنال‌های قدیمی‌تر در آمار خلاصه نمی‌آیند
UA = {'User-Agent': 'Mozilla/5.0 (compatible; gainers-scan/1.0)'}


MAX_REPEAT = 3  # سهمی که برای بار سوم (یا بیشتر) سیگنال می‌شود در فهرست نمی‌آید (جهش‌وبرگشت مکرر = ناپایدار)


def is_hidden(count, flags):
    """معیارهای حذف از فهرست/آمار (بر پایه‌ی آمار ۴ هفته‌ی ثبت‌شده در data/gainers_forward):
    ۱) تکرار سیگنال ≥ ۳؛ ۲) نداشتن پشتوانه‌ی نقدی (جریان نقد عملیاتی منفی یا کمتر از سود خالص).
    سیگنال حذف‌شده در فایل تاریخچه و ثبت بازده می‌ماند؛ فقط از فهرست روزانه و پیام ردیاب بیرون می‌رود."""
    return (count or 1) >= MAX_REPEAT or (flags or {}).get('cash') is False


def universe():
    out = {}
    for url, sym_col in [('https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt', 'Symbol'),
                         ('https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt', 'ACT Symbol')]:
        r = requests.get(url, headers=UA, timeout=60)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text), sep='|', dtype=str)
        df = df[(df['Test Issue'] == 'N') & (df['ETF'] == 'N')]
        for sym, name in zip(df[sym_col], df['Security Name']):
            if isinstance(sym, str) and re.fullmatch(r'[A-Z]{1,5}', sym):
                out.setdefault(sym, name)
    return out


def daily_changes(symbols, chunk=200):
    res = {}
    for i in range(0, len(symbols), chunk):
        part = symbols[i:i + chunk]
        try:
            df = yf.download(part, period='5d', interval='1d', group_by='ticker',
                             threads=True, progress=False, auto_adjust=False)
        except Exception as e:
            print(f'⚠️ دسته {i}: {e}', file=sys.stderr)
            continue
        for s in part:
            try:
                close = df[s]['Close'].dropna()
                vol = df[s]['Volume'].dropna()
                if len(close) < 2:
                    continue
                last, prev = float(close.iloc[-1]), float(close.iloc[-2])
                res[s] = {'price': last, 'chg': (last / prev - 1) * 100,
                          'volume': float(vol.iloc[-1]) if len(vol) else 0.0,
                          'date': str(close.index[-1].date())}
            except Exception:
                continue
    return res


def fa_text(s):
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(s))
    except Exception:
        return s


def render_png(rows, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cells = []
    for r in rows:
        name = (r['name'] or '')
        name = name.split(' - ')[0].split(' Common')[0][:34]
        cells.append([r['ticker'], name[:28], f"${float(r['price']):,.2f}", f"+{float(r['chg']):.1f}%",
                      f"{int(r.get('count', 1))}x", f"{float(r.get('ret', 0)):+.1f}%",
                      f"{r['qs']}/5" if r.get('qs') is not None else '-'])
    heads = ['TICKER', 'COMPANY', 'PRICE', 'CHANGE', 'SIGNALS', 'SINCE 1ST', 'QUALITY']
    fig, ax = plt.subplots(figsize=(12.5, 0.45 * (len(cells) + 1) + 0.4))
    ax.axis('off')
    t = ax.table(cellText=cells, colLabels=heads, loc='center', cellLoc='center')
    t.auto_set_font_size(False)
    t.set_fontsize(11)
    t.scale(1, 1.5)
    widths = {0: 0.11, 1: 0.31, 2: 0.13, 3: 0.12, 4: 0.1, 5: 0.12, 6: 0.11}
    for (i, j), cell in t.get_celld().items():
        cell.set_width(widths[j])
        cell.set_edgecolor('#9ca3af')
        txt = cell.get_text()
        txt.set_fontweight('bold')
        if i == 0:
            cell.set_facecolor('#1f2937')
            txt.set_color('white')
        else:
            cell.set_facecolor('#f3f4f6' if i % 2 else 'white')
            if j == 3:
                txt.set_color('#15803d')
            if j == 5:
                txt.set_color('#15803d' if not txt.get_text().startswith('-') else '#b91c1c')
    fig.savefig(path, dpi=160, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chat_ids = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip() and c.strip() != 'none']
    dry = 'none' in os.getenv('TELEGRAM_CHAT_ID', '')   # none = فقط ساخت و چاپ، بدون ارسال
    if not token or (not chat_ids and not dry):
        print('❌ توکن یا شناسه‌ی چت تنظیم نشده', file=sys.stderr)
        return 1

    names = universe()
    print(f'نمادهای بررسی‌شده: {len(names)}')
    prices = daily_changes(sorted(names))
    checked = len(prices)
    rows = []
    for s, d in prices.items():
        if d['chg'] > THRESHOLD and d['price'] >= MIN_PRICE and d['volume'] >= MIN_VOLUME:
            rows.append({'ticker': s, 'name': names.get(s, ''), 'price': d['price'],
                         'chg': d['chg'], 'volume': d['volume'], 'date': d['date']})
    rows.sort(key=lambda r: -r['chg'])
    Q.annotate(rows, 'us', limit=25)
    date = rows[0]['date'] if rows else (next(iter(prices.values()))['date'] if prices else 'نامشخص')

    os.makedirs(HIST_DIR, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(HIST_DIR, f'{date}.csv'), index=False, encoding='utf-8')

    # پیگیری: چند بار سیگنال شده و بازده از اولین سیگنال
    state = T.load('gainers')
    if state is None:
        state = T.bootstrap('gainers', HIST_DIR, price_col='price')
    # فیلتر مشترک (همان فیلتری که در fund_growth.py اعمال شد): فقط سهم‌هایی که امتیاز کیفیت گرفته‌اند
    # (یعنی جزو ۲۵ تای برتر رشد روزانه بوده‌اند) و دست‌کم ۱ معیار کیفیت را دارند وارد پیگیری بلندمدت می‌شوند.
    # قبلاً هر سهمی که فقط امروز >۱۰٪ رشد کرده بود بدون هیچ غربالی اضافه می‌شد، و همین باعث می‌شد سهام
    # پنی/پامپ‌ودامپ تک‌سیگنالی (مثل NIVF، JAGX با qs=۰) در «بدترین بازده» سر برآورند.
    for r in rows:
        if r.get('qs') is None or r['qs'] < 1:
            continue
        T.add(state, r['ticker'], date, date, r['price'], {'qs': r['qs'], 'qs_flags': r.get('qs_flags')})
    T.save('gainers', state)
    trk = {x['ticker']: x for x in T.returns(state, {s: d['price'] for s, d in prices.items()})}
    for r in rows:
        r['count'] = trk.get(r['ticker'], {}).get('count', 1)
        r['ret'] = trk.get(r['ticker'], {}).get('ret', 0.0)
    # فهرست روزانه: ۲۵ سهم برتر که معیارهای حذف را رد نکرده‌اند
    top = rows[:25]
    visible = [r for r in top if not is_hidden(r['count'], r.get('qs_flags'))]
    hidden_n = len(top) - len(visible)
    shown = FW.prioritize(visible, FW.TOP_N, key2='chg')   # سقف ۱۰ سهم؛ سود+جریان نقدی مثبت اول
    # آمار خلاصه فقط برای سیگنال‌های بعد از فعال‌شدن فیلتر (سیگنال‌های قدیمی در فایل می‌مانند ولی آمار را آلوده نمی‌کنند)
    cur = [x for x in trk.values() if x['first_date'] >= FILTER_DATE
           and not is_hidden(x['count'], (state.get(x['ticker']) or {}).get('qs_flags'))]
    since = min((x['first_date'] for x in cur), default=FILTER_DATE)
    track_msg = T.summary_text('رشد قیمت بیش از ۱۰٪', cur, since, 'بار')
    track_msg = '\n'.join([Q.best_line(shown), Q.LEGEND, '', track_msg]) if shown else track_msg

    try:   # ثبت بازده T+1/T+5/T+10 برای همه‌ی سیگنال‌ها (فقط ذخیره در data/gainers_forward؛ ارسالی ندارد)
        import gainers_forward as GF
        GF.update('us')
    except Exception as e:
        print(f'⚠️ gainers_forward: {e}', file=sys.stderr)

    head = [f'<b>🚀 فهرست پیگیری سهام آمریکا با رشد بیش از ۱۰٪</b> — {date}',
            f'<i>{len(rows)} سهم از {checked} سهم بررسی‌شده'
            + (f' — {hidden_n} سهم ناپایدار/بدون پشتوانه‌ی نقدی از جدول کنار گذاشته شد' if hidden_n else '') + '</i>']
    head += [x for x in (FW.regime_line('us'), FW.NOTE + ' تا امروز میانه‌ی بازده ۵ روزه‌ی این سهام منفی بوده است.') if x]
    if shown:
        png = os.path.join(__import__('tempfile').mkdtemp(), 'gainers.png')
        render_png(shown, png)
        more = f'\nفقط {FW.TOP_N} سهم برتر (سود و جریان نقدی مثبت اول) نمایش داده شد؛ بقیه در فایل تاریخچه‌ی ریپو ثبت شده است.' if len(visible) > FW.TOP_N else ''
        ok = True
        for cid in chat_ids:
            with open(png, 'rb') as f:
                ok &= S.tg_post(token, cid, 'sendPhoto', data={'chat_id': cid, 'caption': '\n'.join(head) + more,
                                                              'parse_mode': 'HTML'}, files={'photo': f})
    else:
        ok = TC.send_cards(token, chat_ids, '\n'.join(head) + ('\nسهم جدیدی که معیارهای فهرست را رد کند نبود.' if rows else '\nامروز سهمی بیش از ۱۰٪ رشد نکرد.'), 'سهام رشدکرده', post=S.tg_post)
    if track_msg:
        ok &= TC.send_cards(token, chat_ids, track_msg, 'پیگیری سیگنال‌های قبلی', post=S.tg_post)
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())
