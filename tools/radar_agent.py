"""کمک‌کار «رادار خریداران». دستورها:
  rows                     سیگنال‌های ثبت‌شده برای کارنامه (ورودی radar_eod.js)
  check <file.json>        کنترل رونویسی خروجی مرورگر (جمع اعداد = check)
  plan  <today.json>       نمادهایی که رشد کدالشان باید گرفته شود (حداکثر ۱۰)
  codal <cdr.json>         افزودن خروجی codal_growth.js به کش
  record <file.json>       ثبت سیگنال‌ها در history.csv (today.json یا intraday.json)"""
import csv, datetime, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'buyer_radar'
HIST, CACHE = DATA / 'history.csv', DATA / 'codal_cache.json'
FIELDS = ['list', 'insCode', 'date', 'price', 'sym']


def load(p, default=None):
    p = pathlib.Path(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default


def nz(s):
    return s.replace('ي', 'ی').replace('ك', 'ک').replace('\u200c', ' ').strip()


def total(v):
    if isinstance(v, bool):
        return 0
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        return int(v[-6:]) if len(v) >= 10 and v.isascii() and v.isdigit() else 0
    if isinstance(v, dict):
        return sum(total(x) for k, x in v.items() if k != 'check')
    return sum(total(x) for x in v)


def cache():
    c = load(ROOT / 'data' / 'iran_growth' / 'codal_cache.json', {})
    c.update(load(CACHE, {}))
    return {nz(k): v for k, v in c.items()}


def history():
    return list(csv.DictReader(open(HIST, encoding='utf-8'))) if HIST.exists() else []


def main():
    cmd, arg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
    DATA.mkdir(parents=True, exist_ok=True)
    if cmd == 'rows':
        print(json.dumps([[h['list'], h['insCode'], int(h['date']), float(h['price'])] for h in history()]))
        return
    d = load(arg)
    if cmd == 'check':
        if abs(total(d) - d['check']) > 0.2:
            sys.exit(f'رونویسی اشتباه: {total(d):.2f} != {d["check"]}')
        print('ok', d['date'])
    elif cmd == 'plan':
        c, today = cache(), datetime.date.today()
        syms = []
        for r in d['G'] + d['A']:
            old = c.get(nz(r[0]))
            fresh = old and (today - datetime.date.fromisoformat(old.get('fetched', '2000-01-01'))).days < 30
            if not fresh and r[0] not in syms:
                syms.append(r[0])
        print(json.dumps({'syms': syms[:10]}, ensure_ascii=False))
    elif cmd == 'codal':
        c = load(CACHE, {})
        for k, v in d.get('res', {}).items():
            c[nz(k)] = {**v, 'fetched': datetime.date.today().isoformat()}
        CACHE.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding='utf-8')
        print('cached', len(d.get('res', {})))
    elif cmd == 'record':
        h = history()
        seen = {(x['list'], x['insCode'], x['date']) for x in h}
        if 'rec' in d:
            new = [(l, code, price, sym) for l, code, sym, price in d['rec']]
        else:
            new = [('I', r[7], r[8], r[0]) for r in d['rows']]
        for l, code, price, sym in new:
            if (l, code, str(d['date'])) not in seen:
                h.append(dict(zip(FIELDS, [l, code, str(d['date']), price, sym])))
        with open(HIST, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(h)
        print('history', len(h))


if __name__ == '__main__':
    main()
