"""بورس کره (KOSPI + KOSDAQ): سهم‌هایی که امروز بیش از ۱۰٪ رشد کرده‌اند و سود خالص فصلی‌شان نسبت به سال قبل بیش از ۱۰٪ رشد داشته.

همان منطق ژاپن/هند. فهرست شرکت‌ها از KRX KIND (با پشتیبان FinanceDataReader)، قیمت و صورت‌های مالی از Yahoo (نماد .KS / .KQ).
خروجی: جدول تصویری به تلگرام، و CSV در data/kr_gainers/YYYY-MM-DD.csv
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
HIST_DIR = os.path.join(ROOT, 'data', 'kr_gainers')
PRICE_TH = 10.0
GROWTH_TH = 10.0
MIN_PRICE_KRW = 1000
MIN_VOLUME = 100_000
KIND_URL = 'https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
DIAG = []


def kind_list():
    r = requests.get(KIND_URL, headers=UA, timeout=60)
    DIAG.append(f'KIND {r.status_code} len={len(r.content)}')
    r.raise_for_status()
    df = pd.read_html(io.StringIO(r.content.decode('euc-kr', errors='ignore')), header=0)[0]
    cols = {c: str(c) for c in df.columns}
    name_c = next(c for c in cols if '회사명' in cols[c])
    code_c = next(c for c in cols if '종목코드' in cols[c])
    mkt_c = next((c for c in cols if '시장' in cols[c]), None)
    out = {}
    for _, row in df.iterrows():
        code = str(row[code_c]).strip().zfill(6)
        m = str(row[mkt_c]) if mkt_c else ''
        suf = '.KQ' if '코스닥' in m or 'KOSDAQ' in m.upper() else ('.KS' if m == '' or '유가' in m or 'KOSPI' in m.upper() else None)
        if suf and code.isdigit():
            out[f'{code}{suf}'] = str(row[name_c]).strip()
    return out


def fdr_list():
    import FinanceDataReader as fdr
    df = fdr.StockListing('KRX')
    DIAG.append(f'FDR rows={len(df)}')
    out = {}
    for _, r in df.iterrows():
        m = str(r.get('Market', ''))
        suf = '.KQ' if m.startswith('KOSDAQ') else ('.KS' if m == 'KOSPI' else None)
        if suf:
            out[f"{str(r['Code']).zfill(6)}{suf}"] = str(r.get('Name', ''))
    return out


def universe():
    cache = os.path.join(HIST_DIR, 'universe.csv')
    for fn in (kind_list, fdr_list):
        try:
            got = fn()
            if len(got) > 1000:
                os.makedirs(HIST_DIR, exist_ok=True)
                pd.DataFrame({'ticker': list(got), 'name': list(got.values())}).to_csv(cache, index=False, encoding='utf-8')
                return got
            DIAG.append(f'{fn.__name__}: too few ({len(got)})')
        except Exception as e:
            DIAG.append(f'ERR {fn.__name__}: {str(e)[:200]}')
    if os.path.exists(cache):
        df = pd.read_csv(cache, dtype=str)
        DIAG.append(f'used cached universe: {len(df)}')
        return dict(zip(df['ticker'], df['name']))
    raise RuntimeError('فهرست سهام کره دریافت نشد')


def main():
    token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chat_ids = [c.strip() for c in os.getenv('TELEGRAM_CHAT_ID', '').split(',') if c.strip()]
    if not token or not chat_ids:
        print('❌ توکن یا شناسه‌ی چت تنظیم نشده', file=sys.stderr)
        return 1
    names = universe()
    prices = gainers.daily_changes(sorted(names))
    cands = [(s, d) for s, d in prices.items()
             if d['chg'] > PRICE_TH and d['price'] >= MIN_PRICE_KRW and d['volume'] >= MIN_VOLUME]
    DIAG.append(f'tickers={len(names)} priced={len(prices)} price_gainers={len(cands)}')
    rows = []
    for s, d in cands:
        g = jp_growth.net_income_growth(s)
        if g and g[0] > GROWTH_TH:
            rows.append({'ticker': s, 'name': TI.en_name(s) or names[s], 'price_chg': d['chg'],
                         'ni_growth': g[0], 'ni_cur_m': g[1] / 1e6, 'ni_prev_m': g[2] / 1e6, 'date': d['date']})
    rows.sort(key=lambda r: -r['price_chg'])
    Q.annotate(rows, 'kr', sym_of=lambda r: r['ticker'])
    date = rows[0]['date'] if rows else (cands[0][1]['date'] if cands else str(dt.date.today()))
    os.makedirs(HIST_DIR, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(HIST_DIR, f'{date}.csv'), index=False, encoding='utf-8')

    head = [f'<b>🇰🇷 فهرست پیگیری بورس کره: رشد قیمت بیش از ۱۰٪ + رشد سود خالص بیش از ۱۰٪</b> — {date}',
            f'<i>{len(rows)} سهم از {len(cands)} سهم با رشد قیمت بیش از ۱۰٪</i>']
    ok = TI.send(S, Q, token, chat_ids, rows, head, f'KOREA (KOSPI/KOSDAQ) — price > +10% & net profit > +10% — {date}',
                 'PRICE (1D)', 'امروز سهمی با هر دو شرط پیدا نشد.', market='kr')
    try:
        import gainers_forward as GF
        GF.update('kr')
    except Exception as e:
        print(f'⚠️ gainers_forward[kr]: {e}', file=sys.stderr)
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
