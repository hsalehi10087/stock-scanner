"""ثبت بازده آینده‌ی سیگنال‌های «رشد بیش از ۱۰٪» برای همه‌ی بازارها (فقط ثبت و آمار؛ چیزی به تلگرام نمی‌فرستد).

بازارها: us (آمریکا)، jp، cn، tw، in، kr. برای هر سیگنال در data/<dir>/20*.csv:
  - gap      : فاصله‌ی قیمت بازشدن روز بعد با بسته‌شدن روز سیگنال (هزینه‌ی «دنبال‌کردن جهش»)
  - o1/o5/o10: بازده از قیمت بازشدن روز T+1 (ورود واقع‌بینانه) تا بسته‌شدن T+1 / T+5 / T+10
  - c1/c5/c10: بازده از بسته‌شدن روز سیگنال (روش قبلی ردیاب)
  - x1/x5/x10: بازده اضافه نسبت به شاخص بازار (o منهای بازده شاخص در همان بازه)
  - relvol   : حجم روز سیگنال تقسیم بر میانگین ۲۰ روز قبل
  - closepos : جای بسته‌شدن در دامنه‌ی روز (۰ = کف، ۱ = سقف)
  - gap0     : فاصله‌ی بازشدن روز سیگنال با بسته‌شدن روز قبل (جهش اولیه؛ نشانه‌ی خبر/گزارش سود)
  - dv       : ارزش دلاری/پولی معاملات روز سیگنال
  - regime   : ۱ اگر شاخص بازار آن روز بالای میانگین ۵۰ روزه بود، ۰ اگر پایین
  - cp       : سود خالص مثبت و جریان نقدی عملیاتی مثبت (هر دو معیار کیفیت)
  - nth      : چندمین سیگنال همان سهم
خروجی: data/gainers_forward/forward[_<mkt>].csv و summary[_<mkt>].md
"""
import ast
import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'data', 'gainers_forward')
HORIZONS = (1, 5, 10)
MIN_PRICE = 5.0
MIN_VOLUME = 100_000

MARKETS = {
    'us': dict(dir='gainers', bench='SPY', sym=lambda t: t, name='US', chg='chg'),
    'jp': dict(dir='jp_gainers', bench='^N225', sym=lambda t: f'{t}.T', name='Japan', chg='price_chg'),
    'cn': dict(dir='cn_gainers', bench='000001.SS', sym=lambda t: t, name='China', chg='price_chg'),
    'tw': dict(dir='tw_gainers', bench='^TWII', sym=lambda t: t, name='Taiwan', chg='price_chg'),
    'in': dict(dir='in_gainers', bench='^NSEI', sym=lambda t: f'{t}.NS', name='India', chg='price_chg'),
    'kr': dict(dir='kr_gainers', bench='^KS11', sym=lambda t: t, name='Korea', chg='price_chg'),
}


def _flag(v, key):
    try:
        return ast.literal_eval(v).get(key)
    except Exception:
        return None


def load_signals(market='us'):
    cfg = MARKETS[market]
    frames = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', cfg['dir'], '20*.csv'))):
        try:
            frames.append(pd.read_csv(f, dtype={'ticker': str}))
        except Exception:
            continue
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df['date'] = pd.to_datetime(df['date'])
    df = df.drop_duplicates(['ticker', 'date']).sort_values(['ticker', 'date']).reset_index(drop=True)
    df['chg'] = df[cfg['chg']] if cfg['chg'] in df else np.nan
    df['nth'] = df.groupby('ticker').cumcount() + 1
    flags = df['qs_flags'] if 'qs_flags' in df else pd.Series(None, index=df.index, dtype=object)
    df['cash'] = flags.map(lambda v: _flag(v, 'cash'))
    df['profit'] = flags.map(lambda v: _flag(v, 'profit'))
    df['cp'] = (df['cash'] == True) & (df['profit'] == True)  # noqa: E712
    qs = df['qs'] if 'qs' in df else pd.Series(np.nan, index=df.index)
    df['qs'] = qs
    if market == 'us':   # فیلتر قدیمی آمریکا برای جدا کردن داده‌ی پیش از فیلتر
        vol = df['volume'] if 'volume' in df else 0
        df['passes'] = (df['price'] >= MIN_PRICE) & (vol >= MIN_VOLUME) & (qs.fillna(0) >= 1)
        df['rule_pass'] = df['passes'] & (df['nth'] < 3) & (df['cash'] != False)  # noqa: E712
    else:
        df['passes'] = True
        df['rule_pass'] = True
    df['yahoo'] = df['ticker'].map(cfg['sym'])
    return df


def fetch_bars(tickers, start, chunk=100):
    """{ticker: DataFrame(Open, High, Low, Close, Volume)} از Yahoo."""
    import yfinance as yf
    out = {}
    tl = sorted(tickers)
    for i in range(0, len(tl), chunk):
        part = tl[i:i + chunk]
        try:
            df = yf.download(part, start=str(start), interval='1d', group_by='ticker', threads=True,
                             progress=False, auto_adjust=False)
        except Exception as e:
            print(f'⚠️ gainers_forward دسته {i}: {e}', file=sys.stderr)
            continue
        for t in part:
            try:
                sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                b = sub[['Open', 'High', 'Low', 'Close', 'Volume']].dropna(subset=['Open', 'Close'])
                if len(b):
                    b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
                    out[t] = b
            except Exception:
                continue
    return out


def compute(signals, bars, bench):
    rows = []
    sma = bench['Close'].rolling(50).mean() if bench is not None else None
    for r in signals.itertuples():
        b = bars.get(r.yahoo)
        rec = {'ticker': r.ticker, 'date': r.date.date(), 'nth': r.nth, 'passes': bool(r.passes),
               'rule_pass': bool(r.rule_pass), 'cash': r.cash, 'cp': bool(r.cp),
               'qs': r.qs, 'chg': r.chg}
        if b is not None:
            idx = b.index.searchsorted(r.date)
            if idx < len(b) and b.index[idx] == r.date:
                c0 = float(b['Close'].iloc[idx])
                rec['price'] = c0
                v0 = float(b['Volume'].iloc[idx]) if 'Volume' in b else np.nan
                rec['dv'] = c0 * v0
                if idx >= 20:
                    pv = b['Volume'].iloc[idx - 20:idx].mean()
                    rec['relvol'] = v0 / pv if pv else np.nan
                hi, lo = float(b['High'].iloc[idx]), float(b['Low'].iloc[idx])
                rec['closepos'] = (c0 - lo) / (hi - lo) if hi > lo else np.nan
                if idx >= 1:
                    rec['gap0'] = (float(b['Open'].iloc[idx]) / float(b['Close'].iloc[idx - 1]) - 1) * 100
                if sma is not None and r.date in sma.index and not np.isnan(sma.loc[r.date]):
                    rec['regime'] = int(float(bench['Close'].loc[r.date]) > float(sma.loc[r.date]))
                if idx + 1 < len(b):
                    o1 = float(b['Open'].iloc[idx + 1])
                    rec['gap'] = (o1 / c0 - 1) * 100
                    bi = bench.index.searchsorted(b.index[idx + 1]) if bench is not None else None
                    for k in HORIZONS:
                        if idx + k < len(b):
                            ck = float(b['Close'].iloc[idx + k])
                            rec[f'o{k}'] = (ck / o1 - 1) * 100
                            rec[f'c{k}'] = (ck / c0 - 1) * 100
                            if bench is not None and bi is not None and bi < len(bench) and bench.index[bi] == b.index[idx + 1]:
                                bd = b.index[idx + k]
                                if bd in bench.index:
                                    bo = float(bench['Open'].iloc[bi])
                                    rec[f'x{k}'] = rec[f'o{k}'] - (float(bench['Close'].loc[bd]) / bo - 1) * 100
        rows.append(rec)
    return pd.DataFrame(rows)


def _stat(s):
    s = s.dropna()
    if s.empty:
        return None
    return len(s), s.median(), s.mean(), (s > 0).mean() * 100


def _block(title, groups):
    lines = [f'### {title}', '', '| گروه | تعداد | میانه | میانگین | مثبت٪ |', '|---|---|---|---|---|']
    for name, d in groups:
        st = _stat(d)
        if st:
            lines.append(f'| {name} | {st[0]} | {st[1]:+.1f} | {st[2]:+.1f} | {st[3]:.0f} |')
    return lines + ['']


def _terciles(p, col, vcol, label):
    s = p[col].dropna()
    if len(s) < 30:
        return []
    q = s.quantile([1 / 3, 2 / 3]).values
    parts = [(f'{label} پایین', p[p[col] <= q[0]][vcol]), (f'{label} متوسط', p[(p[col] > q[0]) & (p[col] <= q[1])][vcol]),
             (f'{label} بالا', p[p[col] > q[1]][vcol])]
    return _block(f'به تفکیک {label} (سه‌ک)', parts)


def summarize(fw, market='us'):
    nm = MARKETS[market]['name']
    out = [f'# آمار بازده سیگنال‌های رشد — {nm} (به‌روز: {pd.Timestamp.now().date()})', '',
           'o = بازده از بازشدن روز بعد (ورود واقع‌بینانه)، x = o منهای بازده شاخص بازار، c = از بسته‌شدن روز جهش. همه به ٪.', '']
    p = fw[fw.passes]
    for col in ('o1', 'o5', 'o10', 'x5', 'x10'):
        if col not in fw or fw[col].dropna().empty:
            continue
        out.append(f'## {col}')
        if market == 'us':
            out += _block('به تفکیک فیلتر', [('فیلترشده (قیمت≥۵، حجم، کیفیت≥۱)', fw[fw.passes][col]),
                                            ('فیلترنشده/قدیمی', fw[~fw.passes][col])])
            out += _block('با معیارهای حذف (تکرار<۳ و پشتوانه‌ی نقدی)', [('نگه‌داشته‌شده', fw[fw.rule_pass][col]),
                                                                       ('حذف‌شده (از بین فیلترشده‌ها)', fw[fw.passes & ~fw.rule_pass][col])])
        out += _block('سود مثبت و جریان نقدی مثبت (cp)', [('هر دو دارد', p[p.cp][col]), ('ندارد/نامعلوم', p[~p.cp][col])])
        if 'regime' in p:
            out += _block('رژیم بازار روز سیگنال', [('شاخص بالای میانگین ۵۰ روزه', p[p.regime == 1][col]),
                                                   ('شاخص زیر میانگین ۵۰ روزه', p[p.regime == 0][col])])
        out += _block('به تفکیک چندمین سیگنال', [(f'سیگنال {n if n < 3 else "۳+"}', d[col])
                                                for n, d in p.assign(n=p.nth.clip(upper=3)).groupby('n')])
        if p['qs'].notna().any():
            out += _block('به تفکیک امتیاز کیفیت', [(f'کیفیت {int(q)}', d[col]) for q, d in p.groupby('qs')])
        for c, lab in (('relvol', 'حجم نسبی'), ('closepos', 'جای بسته‌شدن'), ('gap0', 'جهش اولیه'), ('dv', 'ارزش معاملات')):
            if c in p:
                out += _terciles(p, c, col, lab)
    if 'gap' in fw:
        out += ['## فاصله‌ی بازشدن روز بعد با بسته‌شدن روز جهش (٪)', '']
        out += _block('همه', [('همه‌ی سیگنال‌ها', p.gap)])
    return '\n'.join(out)


def _paths(market):
    suf = '' if market == 'us' else f'_{market}'
    return os.path.join(OUT_DIR, f'forward{suf}.csv'), os.path.join(OUT_DIR, f'summary{suf}.md')


def update(market='us'):
    sig = load_signals(market)
    if sig.empty:
        print(f'gainers_forward[{market}]: سیگنالی نیست')
        return None
    start = (sig['date'].min() - pd.Timedelta(days=100)).date()
    bars = fetch_bars(sig['yahoo'].unique(), start)
    bb = fetch_bars([MARKETS[market]['bench']], start)
    bench = bb.get(MARKETS[market]['bench'])
    if bench is not None:
        common = len(set(sig['date']) & set(bench.index))
        print(f'  شاخص: {len(bench)} روز ({bench.index.min().date()} تا {bench.index.max().date()})، تاریخ مشترک با سیگنال‌ها: {common}/{sig["date"].nunique()}')
    fw = compute(sig, bars, bench)
    os.makedirs(OUT_DIR, exist_ok=True)
    csv_path, md_path = _paths(market)
    fw.to_csv(csv_path, index=False, encoding='utf-8')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(summarize(fw, market))
    n5 = fw['o5'].notna().sum() if 'o5' in fw else 0
    print(f'gainers_forward[{market}]: {len(fw)} سیگنال، {n5} با بازده ۵روزه، شاخص={"بله" if bench is not None else "خیر"}')
    return fw


if __name__ == '__main__':
    for m in (sys.argv[1:] or ['us']):
        update(m)
