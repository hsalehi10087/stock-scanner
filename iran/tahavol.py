"""ایجنت «تحول بنیادی» — بخش پایتونی (داده در مرورگر کامپیوتر ایران گرفته می‌شود؛ دستور کار: iran/TAHAVOL.md).

  request              ← data/tahavol/request.json را می‌سازد (از کجا کدال خوانده شود)
  eval   codal.json    ← صافی تحول؛ فهرست نمادهای منتخب را چاپ می‌کند و state.json را به‌روز می‌کند
  report price.json    ← data/tahavol/today.json (ورودی تصویر) و caption.txt را می‌سازد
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
FIRST_DAYS, OVERLAP_DAYS, MAX_PER_RUN, MAX_CARDS = 10, 3, 60, 6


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
    jsave(REQ, {'since': since, 'done': st.get('done', []), 'max': MAX_PER_RUN})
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


def cmd_report(path):
    price = jload(path, {})
    data = jload(SEL, None)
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


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'request':
        cmd_request()
    elif cmd == 'eval':
        cmd_eval(sys.argv[2])
    elif cmd == 'report':
        cmd_report(sys.argv[2])
