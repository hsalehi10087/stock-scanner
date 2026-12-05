"""شکارچی روش — بازده ۳ سال اخیر هر روش آزموده‌شده (فقط خواندنی؛ به results.json دست نمی‌زند).

برای هر روش با status: implemented همان موتور engine روی کل داده اجرا می‌شود (تا اندیکاتورها گرم باشند)،
سپس فقط بازده‌های ۳ سال اخیر (یا مقدار LOOKBACK_YEARS) جمع زده می‌شود. خروجی: data/strategy_hunter/last3y.json
شامل سود کل ۳ ساله، سود سالانه، بیشترین افت، نگه‌داشتن ساده، بازده تقویمی هر سال،
و همین سنجه‌ها جدا برای هر نماد (روش‌های چندنمادی).
"""
import datetime as dt
import glob
import json
import os
import sys
import traceback

import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.path.join(ROOT, 'strategy_hunter', 'specs')
OUT = os.path.join(ROOT, 'data', 'strategy_hunter')
YEARS = float(os.getenv('LOOKBACK_YEARS', '3'))
THRESHOLD = float(os.getenv('THRESHOLD_PCT', '120'))


def window_stats(r, ppy):
    s = E.stats(r, ppy)
    s['yearly'] = {str(y): round(float((1 + g).prod() - 1) * 100, 2) for y, g in r.groupby(r.index.year)}
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    out, cache = {}, {}
    for f in sorted(glob.glob(os.path.join(SPECS, '*.yaml'))):
        spec = yaml.safe_load(open(f, encoding='utf-8'))
        if spec.get('status') != 'implemented':
            continue
        sid, ac, tf = spec['id'], spec.get('asset_class', 'stock'), spec.get('timeframe', '1d')
        try:
            key = (tuple(spec['symbols']), tf, spec.get('start', '2010-01-01'))
            if key not in cache:
                cache[key] = E.load_prices(*([list(key[0])] + list(key[1:])))
            prices = cache[key]
            ppy = E.BARS_PER_YEAR[tf].get(ac, E.BARS_PER_YEAR[tf]['default'])
            rets, bhs, per = [], [], {}
            for s, df in prices.items():
                x = E.build_frame(df, spec)
                r, _ = E.option_proxy(x, spec) if ac == 'option' else E.simulate(x, spec, ac)
                b = df.close.pct_change().fillna(0)
                rets.append(r.rename(s))
                bhs.append(b.rename(s))
            R = pd.concat(rets, axis=1).fillna(0)
            B = pd.concat(bhs, axis=1).fillna(0)
            if R.index.tz is not None:
                R.index, B.index = R.index.tz_convert(None), B.index.tz_convert(None)
            since = R.index[-1] - pd.DateOffset(days=int(round(365.25 * YEARS)))
            Rw, Bw = R[R.index > since], B[B.index > since]
            for s in R.columns:
                st = E.stats(Rw[s], ppy)
                per[s] = {'total': st['total'], 'cagr': st['cagr'], 'max_dd': st['max_dd'],
                          'buyhold_total': E.stats(Bw[s], ppy)['total']}
            port = window_stats(Rw.mean(axis=1), ppy)
            out[sid] = {'name_fa': spec.get('name_fa'), 'symbols': spec['symbols'], 'asset_class': ac, 'timeframe': tf,
                        'window': f'{Rw.index[0].date()} → {Rw.index[-1].date()}',
                        'strategy': port, 'buyhold': window_stats(Bw.mean(axis=1), ppy),
                        'exposure': round(float((Rw.mean(axis=1) != 0).mean()), 2),
                        'per_symbol': per,
                        'above_threshold': port['total'] >= THRESHOLD,
                        'symbols_above_threshold': sorted(s for s, v in per.items() if v['total'] >= THRESHOLD)}
        except Exception as e:
            traceback.print_exc()
            out[sid] = {'name_fa': spec.get('name_fa'), 'error': repr(e)[:200]}
    ranked = sorted((k for k in out if 'strategy' in out[k]), key=lambda k: -out[k]['strategy']['total'])
    json.dump({'updated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'lookback_years': YEARS,
               'threshold_pct': THRESHOLD, 'ranked': ranked, 'results': out},
              open(os.path.join(OUT, 'last3y.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    for k in ranked:
        v = out[k]
        print(f"{k[:45]:45} total {v['strategy']['total']:>8} cagr {v['strategy']['cagr']:>7} dd {v['strategy']['max_dd']:>7}"
              f" | B&H {v['buyhold']['total']:>8} | {v['window']} | >{THRESHOLD:.0f}%: {v['symbols_above_threshold']}")


if __name__ == '__main__':
    main()
