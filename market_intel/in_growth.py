"""بورس هند (NSE): سهم‌هایی که امروز بیش از ۱۰٪ رشد کرده‌اند و سود خالص فصلی‌شان نسبت به سال قبل بیش از ۱۰٪ رشد داشته.

همان منطق ژاپن/تایوان. منابع (بدون کلید): فهرست شرکت‌ها از NSE، قیمت و صورت‌های مالی فصلی از Yahoo (نماد .NS).
خروجی: جدول تصویری به تلگرام، و CSV در data/in_gainers/YYYY-MM-DD.csv
"""
import datetime as dt
import io
import os
import sys

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'market_summary'))
import gainers  # noqa: E402
import jp_growth  # noqa: E402
import summary as S  # noqa: E402
import quality as Q  # noqa: E402
import table_image as TI  # noqa: E402

ROOT = os.path.dirname(HERE)
HIST_DIR = os.path.join(ROOT, 'data', 'in_gainers')
PRICE_TH = 10.0
GROWTH_TH = 10.0
MIN_PRICE_INR = 50
MIN_VOLUME = 100_000
NSE_URL = 'https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36',
      'Accept': 'text/csv,*/*'}
DIAG = []


def nse_list():
    """{SYMBOL.NS: نام شرکت} فقط سری EQ (سهام عادی)."""
    r = requests.get(NSE_URL, headers=UA, timeout=60)
    DIAG.append(f'NSE {r.status_code} len={len(r.content)}')
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df[df['SERIES'].str.strip() == 'EQ']
    return {f"{s.strip()}.NS": n.strip() for s, n in zip(df['SYMBOL'], df['NAME OF COMPANY'])}


def universe():
    cache = os.path.join(HIST_DIR, 'universe.csv')
    try:
        got = nse_list()
        if len(got) > 800:
            os.makedirs(HIST_DIR, exist_ok=True)
            pd.DataFrame({'ticker': list(got), 'name': list(got.values())}).to_csv(cache, index=False, encoding='utf-8')
        return got
    except Exception as e:
        DIAG.append(f'ERR nse_list: {str(e)[:200]}')
        if os.path.exists(cache):
            df = pd.read_csv(cache, dtype=str)
            DIAG.append(f'used cached universe: {len(df)}')
            return dict(zip(df['ticker'], df['name']))
        raise


def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chat_ids = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip()]
    if not token or not chat_ids:
        print('❌ توکن یا شناسه‌ی چت تنظیم نشده', file=sys.stderr)
        return 1
    names = universe()
    prices = gainers.daily_changes(sorted(names))
    cands = [(s, d) for s, d in prices.items()
             if d['chg'] > PRICE_TH and d['price'] >= MIN_PRICE_INR and d['volume'] >= MIN_VOLUME]
    DIAG.append(f'tickers={len(names)} priced={len(prices)} price_gainers={len(cands)}')
    rows = []
    for s, d in cands:
        g = jp_growth.net_income_growth(s)
        if g and g[0] > GROWTH_TH:
            rows.append({'ticker': s.replace('.NS', ''), 'name': names[s], 'price_chg': d['chg'],
                         'ni_growth': g[0], 'ni_cur_m': g[1] / 1e6, 'ni_prev_m': g[2] / 1e6, 'date': d['date']})
    rows.sort(key=lambda r: -r['price_chg'])
    Q.annotate(rows, 'in', sym_of=lambda r: r['ticker'] + '.NS')
    date = rows[0]['date'] if rows else (cands[0][1]['date'] if cands else str(dt.date.today()))
    os.makedirs(HIST_DIR, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(HIST_DIR, f'{date}.csv'), index=False, encoding='utf-8')

    head = [f'<b>🇮🇳 فهرست پیگیری بورس هند: رشد قیمت بیش از ۱۰٪ + رشد سود خالص بیش از ۱۰٪</b> — {date}',
            f'<i>{len(rows)} سهم از {len(cands)} سهم با رشد قیمت بیش از ۱۰٪</i>']
    ok = TI.send(S, Q, token, chat_ids, rows, head, f'INDIA (NSE) — price > +10% & net profit > +10% — {date}',
                 'PRICE (1D)', 'امروز سهمی با هر دو شرط پیدا نشد.', market='in')
    try:   # ثبت بازده T+1/T+5/T+10 و بازده نسبت به شاخص (فقط ذخیره؛ ارسالی ندارد)
        import gainers_forward as GF
        GF.update('in')
    except Exception as e:
        print(f'⚠️ gainers_forward[in]: {e}', file=sys.stderr)
    return 0 if ok else 2


if __name__ == '__main__':
    try:
        code = main()
    except Exception as e:
        DIAG.append(f'ERROR: {e}')
        code = 3
    os.makedirs(HIST_DIR, exist_ok=True)
    with open(os.path.join(HIST_DIR, 'diagnostics.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(DIAG) + '\n')
    sys.exit(code)
