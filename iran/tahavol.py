"""ایجنت «تحول بنیادی» — بخش پایتونی (داده در مرورگر کامپیوتر ایران گرفته می‌شود؛ دستور کار: iran/TAHAVOL.md).

  request              ← data/tahavol/request.json را می‌سازد (از کجا کدال خوانده شود)
  eval   codal.json    ← صافی تحول؛ فهرست نمادهای منتخب را چاپ می‌کند و state.json را به‌روز می‌کند
  report price.json    ← data/tahavol/today.json (ورودی تصویر) و caption.txt را می‌سازد؛ سیگنال‌های تازه را به signals.json (دفتر سیگنال) می‌افزاید
  weekly wprice.json   ← گزارش هفتگی: data/tahavol/weekly.json (ورودی تصویر) و weekly_caption.txt (جمعه‌ها)
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'iran'))
from iran_agent import g2j  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'tahavol')
STATE, REQ = os.path.join(OUT, 'state.json'), os.path.join(OUT, 'request.json')
SEL, TODAY, CAP = (os.path.join(OUT, x) for x in ('selected.json', 'today.json', 'caption.txt'))
LEDGER, WEEKLY, WCAP = (os.path.join(OUT, x) for x in ('signals.json', 'weekly.json', 'weekly_caption.txt'))
FIRST_DAYS, OVERLAP_DAYS, MAX_PER_RUN, MAX_CARDS = 10, 3, 60, 6
MAX_PER_RUN_WEEKEND = 150


def jload(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def shamsi(days_ago=0):
    now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3, minutes=30) - dt.timedelta(days=days_ago)
    return '%d/%02d/%02d' % g2j(now.year, now.month, now.day)


def growth(cur, prev):
    if cur is None or prev is None or prev <= 0:
        return None
    return round((cur / prev - 1) * 100, 1)


def classify(r):
    """(نوع‌های تحول, دلیل رد). عددها از ستون دوره‌ی جاری و دوره‌ی مشابه سال قبل همان صورت مالی است."""
    need = ('np_cur', 'np_prev', 'rev_cur', 'rev_prev', 'op_cur', 'op_prev')
    if any(r.get(k) is None for k in need):
        return [], 'incomplete'
    np_g, rev_g, op_g = growth(r['np_cur'], r['np_prev']), growth(r['rev_cur'], r['rev_prev']), growth(r['op_cur'], r['op_prev'])
    pct = r.get('np_pct')
    if np_g is not None and pct is not None and abs(abs(np_g) - abs(pct)) > max(1.5, 0.01 * abs(pct)):
        return [], 'mismatch'
    if r['rev_cur'] <= 0 or r['rev_prev'] <= 0 or r['np_cur'] <= 0 or r['op_cur'] <= 0:
        return [], 'no'
    om_c, om_p = r['op_cur'] / r['rev_cur'] * 100, r['op_prev'] / r['rev_prev'] * 100
    kinds = []
    if r['np_prev'] < 0 and rev_g >= 30:
        kinds.append('از زیان به سود')
    if np_g is not None and np_g >= 100 and rev_g >= 60 and (op_g is None or op_g >= 100):
        kinds.append('جهش فروش و سود')
    if om_c - om_p >= 10 and rev_g >= 40 and (np_g is None or np_g >= 80):
        kinds.append('جهش حاشیه سود')
    if kinds and r['op_cur'] < 0.6 * r['np_cur']:
        return [], 'non_operating'
    return kinds, 'ok' if kinds else 'no'


def cmd_request():
    st = jload(STATE, {})
    since = st.get('since') or shamsi(FIRST_DAYS)
    # پنجشنبه و جمعه بازار بسته است و کدال خلوت‌تر؛ سهمیه‌ی بیشتر برای جبران گزارش‌های عقب‌مانده
    wd = (dt.datetime.utcnow() + dt.timedelta(hours=3, minutes=30)).weekday()
    mx = MAX_PER_RUN_WEEKEND if wd in (3, 4) else MAX_PER_RUN
    jsave(REQ, {'since': since, 'done': st.get('done', []), 'max': mx})
    print(open(REQ, encoding='utf-8').read())


def cmd_eval(path):
    th = jload(path, None)
    st = jload(STATE, {})
    sel, stats = [], {'read': len(th['res']), 'incomplete': 0, 'mismatch': 0, 'non_operating': []}
    for r in th['res']:
        kinds, why = classify(r)
        if kinds:
            r['kinds'] = kinds
            sel.append(r)
        elif why == 'non_operating':
            stats['non_operating'].append(r['sym'])
        elif why in ('incomplete', 'mismatch'):
            stats[why] += 1
    stats['pending'] = len(th['pending'])
    stats['blocked'] = th['status'] != 'done'

    def score(r):
        om = r['op_cur'] / r['rev_cur'] - r['op_prev'] / r['rev_prev']
        return (len(r['kinds']), om)
    sel.sort(key=score, reverse=True)
    st['done'] = (st.get('done', []) + [r['id'] for r in th['res']])[-3000:]
    # فردا از قدیمی‌ترین گزارش خوانده‌نشده ادامه بده؛ اگر چیزی نمانده، چند روز هم‌پوشانی
    if th['pending']:
        st['since'] = min(p['pub'] for p in th['pending'])[:10]
    elif th['status'] == 'done':
        st['since'] = shamsi(OVERLAP_DAYS)
    jsave(STATE, st)
    jsave(SEL, {'sel': sel, 'stats': stats})
    print(json.dumps([r['sym'] for r in sel], ensure_ascii=False))
    print(json.dumps(stats, ensure_ascii=False), file=sys.stderr)


def today_greg():
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3, minutes=30)).date()


def add_signals(sel, price):
    """هر نماد فقط یک بار، با تاریخ اولین سیگنال، در دفتر ثبت می‌شود."""
    led = jload(LEDGER, [])
    have = {x['sym'] for x in led}
    dates = [p['date'] for p in price.values() if p.get('date')]
    d = max(dates) if dates else int((today_greg() - dt.timedelta(days=1)).strftime('%Y%m%d'))
    for r in sel:
        if r['sym'] in have:
            continue
        p = price.get(r['sym'], {})
        led.append({'sym': r['sym'], 'name': r['name'], 'market': r['market'], 'kinds': r['kinds'], 'date': shamsi(),
                    'gd': today_greg().isoformat(), 'd': d, 'entry': p.get('last') if p.get('date') == d else None,
                    'url': r['url']})
    jsave(LEDGER, led)


def cmd_report(path):
    price = jload(path, {})
    data = jload(SEL, None)
    add_signals(data['sel'], price)
    cards, links = [], []
    for r in data['sel']:
        p = price.get(r['sym'], {})
        caution = []
        if not r['audited']:
            caution.append('صورت مالی حسابرسی نشده است')
        if 0 <= r['np_prev'] < 0.05 * r['rev_prev']:
            caution.append('سود سال قبل خیلی کم بوده و درصد رشد بزرگ دیده می‌شود')
        if (p.get('m1') or 0) > 30:
            caution.append('قیمت در یک ماه اخیر خیلی بالا رفته')
        if p.get('pe') and p.get('spe') and p['pe'] > p['spe']:
            caution.append('قیمت نسبت به سود گران‌تر از گروه است')
        cards.append({**{k: r[k] for k in ('sym', 'name', 'market', 'kinds', 'period', 'audited', 'consolidated',
                                           'rev_cur', 'rev_prev', 'op_cur', 'op_prev', 'np_cur', 'np_prev', 'url')},
                      'months': months(r['title']), 'pe': p.get('pe'), 'spe': p.get('spe'), 'm1': p.get('m1'),
                      'sector': p.get('sector'), 'caution': caution})
    shown = cards[:MAX_CARDS]
    for c in shown:
        links.append(f"{c['sym']}: {c['url']}")
    jsave(TODAY, {'date': shamsi(), 'stats': data['stats'], 'cards': shown, 'more': [c['sym'] for c in cards[MAX_CARDS:]]})
    cap = f'🔄 تحول بنیادی — {shamsi()}\nمتن کامل گزارش‌ها در کدال:'
    for line in links:
        if len(cap) + len(line) + 1 > 1000:
            break
        cap += '\n' + line
    with open(CAP, 'w', encoding='utf-8') as f:
        f.write(cap if links else f'🔄 تحول بنیادی — {shamsi()}\nامروز سهمی شرط‌ها را نداشت.')
    print(json.dumps({'cards': len(shown), 'more': len(cards) - len(shown), 'stats': data['stats']}, ensure_ascii=False))


def months(title):
    t = title.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789'))
    import re
    m = re.search(r'دوره\s*(\d+)\s*ماهه', t)
    return int(m.group(1)) if m else 12


def week_start(gd):
    """شروع هفته‌ی ایرانی (شنبه) برای تاریخ میلادی."""
    return gd - dt.timedelta(days=(gd.weekday() + 2) % 7)


def d2shamsi(gd):
    return '%d/%02d/%02d' % g2j(gd.year, gd.month, gd.day)


def cmd_weekly(path):
    price = jload(path, {})
    led = jload(LEDGER, [])
    rows = []
    for x in led:
        p = price.get(x['sym'])
        if p and p.get('entry'):
            x['entry'] = p['entry']
            x['d'] = p.get('entry_date', x['d'])
        if not p or p.get('ret') is None or not x.get('entry'):
            rows.append({**{k: x[k] for k in ('sym', 'name', 'market', 'kinds', 'date', 'gd')}, 'ret': None})
            continue
        ld = str(p['date'])
        rows.append({**{k: x[k] for k in ('sym', 'name', 'market', 'kinds', 'date', 'gd')}, 'entry': p['entry'],
                     'last': p['last'], 'ret': p['ret'], 'last_date': d2shamsi(dt.date(int(ld[:4]), int(ld[4:6]), int(ld[6:])))})
    jsave(LEDGER, led)
    ok = [r for r in rows if r['ret'] is not None]
    rets = sorted(r['ret'] for r in ok)
    n = len(ok)
    stats = {'signals': len(rows), 'priced': n, 'win': sum(r > 0 for r in rets), 'loss': sum(r < 0 for r in rets),
             'flat': sum(r == 0 for r in rets), 'avg': round(sum(rets) / n, 2) if n else None,
             'median': round((rets[(n - 1) // 2] + rets[n // 2]) / 2, 2) if n else None,
             'best': max(ok, key=lambda r: r['ret'])['sym'] if n and rets[-1] > 0 else None, 'best_ret': rets[-1] if n and rets[-1] > 0 else None,
             'worst': min(ok, key=lambda r: r['ret'])['sym'] if n and rets[0] < 0 else None, 'worst_ret': rets[0] if n and rets[0] < 0 else None}
    weeks = {}
    for r in rows:
        g = dt.date.fromisoformat(r['gd'])
        ws = week_start(g)
        w = weeks.setdefault(ws.isoformat(), {'from': d2shamsi(ws), 'to': d2shamsi(ws + dt.timedelta(days=6)), 'n': 0, 'rets': []})
        w['n'] += 1
        if r['ret'] is not None:
            w['rets'].append(r['ret'])
    wk = []
    for k in sorted(weeks, reverse=True):
        w = weeks[k]
        wk.append({'from': w['from'], 'to': w['to'], 'n': w['n'], 'win': sum(x > 0 for x in w['rets']), 'loss': sum(x < 0 for x in w['rets']),
                   'avg': round(sum(w['rets']) / len(w['rets']), 2) if w['rets'] else None})
    first = min((x['gd'] for x in led), default=None)
    first_g = dt.date.fromisoformat(first) if first else None
    this_ws = week_start(today_greg())
    new_week = sum(dt.date.fromisoformat(x['gd']) >= this_ws for x in led)
    last_dates = [r['last_date'] for r in ok]
    out = {'date': shamsi(), 'first_date': min((x['date'] for x in led), default=None),
           'days': (today_greg() - first_g).days if first_g else 0, 'new_week': new_week, 'price_date': max(last_dates) if last_dates else None,
           'stats': stats, 'weeks': wk, 'rows': sorted(rows, key=lambda r: (r['ret'] is None, -(r['ret'] or 0)))}
    jsave(WEEKLY, out)
    cap = f"📊 گزارش هفتگی تحول بنیادی — {shamsi()}\nاولین سیگنال: {out['first_date']} | تعداد سیگنال: {len(rows)}"
    if n:
        cap += f"\nسودده: {stats['win']} | زیان‌ده: {stats['loss']} | میانگین بازده: {stats['avg']}٪"
    with open(WCAP, 'w', encoding='utf-8') as f:
        f.write(cap)
    print(json.dumps({'signals': len(rows), 'priced': n, 'stats': stats, 'weeks': wk}, ensure_ascii=False))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'request':
        cmd_request()
    elif cmd == 'eval':
        cmd_eval(sys.argv[2])
    elif cmd == 'report':
        cmd_report(sys.argv[2])
    elif cmd == 'weekly':
        cmd_weekly(sys.argv[2])
