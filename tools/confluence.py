"""«هم‌پوشانی ایجنت‌ها»: سهم‌هایی که امروز هم‌زمان در چند ایجنت بورس ایران آمده‌اند.

فقط خروجی‌هایی را می‌خواند که ایجنت‌ها در ریپو ثبت کرده‌اند (هیچ عددی ساخته نمی‌شود):
  data/iran_growth/today_results.json + codal_cache.json  سیگنال «احتمال رشد» (هر سه صافی)
  data/iran_growth/today_regime.json                       رژیم صعودی/نزولی
  data/buyer_radar/today.json                              ⭐ خریدار قوی+حجم، 💪 قدرت خریدار، 🔥 خرید عمده‌ها، 🚨 فروش عمده‌ها، 🔻 خریدار ضعیف
  data/leaders/today.json                                  لیدر گروه در حرکت
  data/tahavol/today.json                                  تحول بنیادی کدال
فقط داده‌ی همان جلسه حساب می‌شود؛ فایلی که تاریخش امروز نیست کنار می‌رود و در پیام نوشته می‌شود.

Usage: python3 tools/confluence.py [YYYYMMDD]   ← data/confluence/today.json و message.txt
"""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'iran'))
import iran_agent as ia  # noqa: E402

D = ROOT / 'data'
OUT = D / 'confluence'
FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
POS = {'growth': '📈 احتمال رشد', 'radar_star': '⭐ خریدار قوی+حجم', 'radar_power': '💪 قدرت خریدار',
       'radar_major': '🔥 خرید عمده‌ها', 'leader': '🧭 لیدر گروه', 'tahavol': '🔄 تحول بنیادی'}
NEG = {'major_sell': '🚨 فروش عمده‌ها', 'weak_buyers': '🔻 خریدار ضعیف', 'regime_down': '📉 رژیم نزولی'}


def fa(x):
    return str(x).translate(FA)


def load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def g_from_j(js):
    """شمسی ← میلادی YYYYMMDD با جست‌وجو در بازه‌ی نزدیک (بدون وابستگی تازه)."""
    en = str(js).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789'))
    try:
        jy, jm, jd = (int(x) for x in en.split('/'))
    except Exception:
        return None
    d = dt.date.today()
    for k in range(0, 40):
        g = d - dt.timedelta(days=k)
        if ia.g2j(g.year, g.month, g.day) == (jy, jm, jd):
            return g.strftime('%Y%m%d')
    return None


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else None
    hits, neg, stale, used = {}, {}, [], []

    def add(sym, tag, store=hits):
        store.setdefault(ia.nz(sym), set()).add(tag)

    radar = load(D / 'buyer_radar' / 'today.json')
    if radar and not day:
        day = str(radar.get('date'))
    if not day:
        sys.exit('تاریخ جلسه معلوم نیست')

    # احتمال رشد
    res = load(D / 'iran_growth' / 'today_results.json')
    cache = load(D / 'iran_growth' / 'codal_cache.json') or {}
    if res and str(res.get('meta', {}).get('date')) == day:
        used.append('احتمال رشد')
        for x in ia.norm_res(res)['final']:
            if ia.status(cache.get(x['sym'])) == 'pass':
                add(x['sym'], 'growth')
    else:
        stale.append('احتمال رشد')
    reg = load(D / 'iran_growth' / 'today_regime.json')
    if reg and str(reg.get('date')) == day:
        for x in reg.get('down', []):
            add(x['sym'] if isinstance(x, dict) else x, 'regime_down', neg)
    # رادار
    if radar and str(radar.get('date')) == day:
        used.append('رادار خریداران')
        for r in radar.get('G', []):
            add(r[0], 'radar_star')
        for r in radar.get('A', []):
            add(r[0], 'radar_power')
        for r in radar.get('B', []):
            add(r[0], 'radar_major')
        for r in radar.get('C', []):
            add(r[0], 'major_sell', neg)
        for r in radar.get('D', []):
            add(r[0], 'weak_buyers', neg)
    else:
        stale.append('رادار خریداران')
    # لیدرها
    ld = load(D / 'leaders' / 'today.json')
    if ld and str(ld.get('date')) == day:
        used.append('لیدر گروه‌ها')
        for r in (ld.get('new') or []) + (ld.get('go') or []):
            add(r[7], 'leader')
    else:
        stale.append('لیدر گروه‌ها')
    # تحول بنیادی (تاریخ شمسی)
    th = load(D / 'tahavol' / 'today.json')
    if th and g_from_j(th.get('date')) == day:
        used.append('تحول بنیادی')
        for c in th.get('cards', []):
            add(c['sym'], 'tahavol')
        for s in th.get('more', []):
            add(s, 'tahavol')
    else:
        stale.append('تحول بنیادی')

    agent = lambda t: t.split('_')[0]  # ⭐ و 💪 و 🔥 هر سه از یک ایجنت (رادار) هستند و یک بار شمرده می‌شوند
    rows = sorted(({'sym': s, 'agents': len({agent(x) for x in t}), 'pos': sorted(t, key=list(POS).index),
                    'neg': sorted(neg.get(s, set()), key=list(NEG).index)}
                   for s, t in hits.items() if len({agent(x) for x in t}) >= 2),
                  key=lambda r: (-r['agents'], -len(r['pos']), len(r['neg']), r['sym']))
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump({'date': day, 'used': used, 'stale': stale, 'rows': rows}, open(OUT / 'today.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    L = [f'🧩 هم‌پوشانی ایجنت‌ها — {ia.jdate(day)}',
         f"سهم‌هایی که امروز دست‌کم در دو ایجنت آمده‌اند ({fa(len(rows))} سهم). منبع: {'، '.join(used) or '—'}."]
    if stale:
        L.append(f"⚠️ داده‌ی امروزِ این‌ها نبود و حساب نشد: {'، '.join(stale)}.")
    L.append('')
    if rows:
        for i, r in enumerate(rows[:15], 1):
            ng = (' | ' + '، '.join(NEG[t] for t in r['neg'])) if r['neg'] else ''
            L.append(f"{fa(i)}. {r['sym']} ({fa(r['agents'])} ایجنت): {'، '.join(POS[t] for t in r['pos'])}{ng}")
        if len(rows) > 15:
            L.append(f"… و {fa(len(rows) - 15)} سهم دیگر با دو ایجنت.")
    else:
        L.append('امروز سهمی در دو ایجنت یا بیشتر هم‌زمان نیامد.')
    L += ['', 'هرچه ایجنت‌های بیشتری یک سهم را نشان دهند، نشانه قوی‌تر است؛ علامت‌های منفی کنار نام یعنی احتیاط. صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست.']
    (OUT / 'message.txt').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
