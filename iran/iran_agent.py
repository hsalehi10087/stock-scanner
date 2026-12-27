"""ایجنت «احتمال رشد تکنیکال و بنیادی — بورس ایران» (بخش پایتونی؛ بخش داده در مرورگر کامپیوتر ایران اجرا می‌شود).

مرورگر (iran/browser/*.js) داده‌ی tsetmc و کدال را می‌گیرد؛ این اسکریپت:
  plan   results.json            ← فهرست نمادهایی که رشد کدالشان باید گرفته شود (کش ۳۰ روزه؛ نمادهای ناموفق بعد از ۷ روز)
  merge  results.json codal.json track.json [regime.json]
                                 ← کش کدال را به‌روز می‌کند، صافی رشد را اعمال می‌کند، سیگنال تازه را در تاریخچه می‌نویسد
                                   و پیام روزانه (سیگنال‌ها + بهترین/بدترین از روز سیگنال) را می‌سازد.
قاعده‌ی بنیادی: P/E پیش‌بینی ≤ P/E گروه (از tsetmc)  و  رشد فروش > ۱۰٪  و  رشد سود خالص > ۱۵٪ (کدال، آخرین صورت مالی،
با تطبیق «درصد تغییر» خود کدال). اگر داده‌ی کدال نیامد، سهم «ناقص» حساب می‌شود و سیگنال نمی‌شود (عدد نمی‌سازیم).
"""
import csv
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'iran_growth')
HIST = os.path.join(OUT, 'history.csv')
CACHE = os.path.join(OUT, 'codal_cache.json')
TRACK = os.path.join(OUT, 'track.json')
MSG = os.path.join(OUT, 'today_message.txt')
OPT_MSG = os.path.join(OUT, 'options_message.txt')
OPT_JSON = os.path.join(OUT, 'options_today.json')
COLS = ['date', 'ticker', 'name', 'price', 'setups', 'pe', 'sector_pe', 'chart', 'chart_score', 'sector', 'insCode',
        'rev_growth', 'np_growth']
SETUP_FA = {'longpat': 'الگوی نموداری بلندمدت', 'breakout': 'شکست با حجم', 'trend': 'روند صعودی منظم',
            'vcp': 'فشردگی نزدیک سقف', 'pullback': 'برگشت به میانگین ۵۰'}
MIN_REV, MIN_NP = 10.0, 15.0
OK_DAYS, MISS_DAYS = 30, 7
FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def nz(t):
    """نرمال‌سازی حروف عربی tsetmc به فارسی (ي→ی، ك→ک) تا با تاریخچه و کدال یکی شود."""
    return t.replace('ي', 'ی').replace('ك', 'ک').strip() if isinstance(t, str) else t


def norm_res(res):
    for x in res.get('final', []):
        for k in ('sym', 'name', 'sector', 'cp'):
            x[k] = nz(x.get(k))
    return res


def fa(x):
    return str(x).translate(FA)


def g2j(gy, gm, gd):
    """تبدیل میلادی به شمسی (الگوریتم استاندارد)."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    jm = 1 + days // 31 if days < 186 else 7 + (days - 186) // 30
    jd = 1 + (days % 31 if days < 186 else (days - 186) % 30)
    return jy, jm, jd


def jdate(x, short=False):
    """'2026-11-25' یا 20261125 ← '1405/09/04' (short: '09/04')؛ اگر قابل‌خواندن نبود همان را برمی‌گرداند."""
    s = str(x).replace('-', '').replace('/', '')
    if len(s) != 8 or not s.isdigit():
        return str(x)
    jy, jm, jd = g2j(int(s[:4]), int(s[4:6]), int(s[6:]))
    return f"{jm:02d}/{jd:02d}" if short else f"{jy}/{jm:02d}/{jd:02d}"


def jload(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def need_fetch(cache, sym, today):
    c = cache.get(sym)
    if not c:
        return True
    age = (today - dt.date.fromisoformat(c['fetched'])).days
    return age >= (MISS_DAYS if c.get('none') else OK_DAYS)


def status(c):
    """pass / fail / missing"""
    if not c or c.get('none') or c.get('rev_growth') is None or c.get('np_growth') is None or not c.get('verified'):
        return 'missing'
    return 'pass' if c['rev_growth'] > MIN_REV and c['np_growth'] > MIN_NP else 'fail'


def plan(res_path):
    res = norm_res(jload(res_path, {'final': []}))
    cache = jload(CACHE, {})
    today = dt.date.today()
    syms = [x['sym'] for x in res['final'] if need_fetch(cache, x['sym'], today)]
    print(json.dumps({'syms': syms, 'total': len(res['final']), 'cached': len(res['final']) - len(syms)}, ensure_ascii=False))


def read_hist():
    if not os.path.exists(HIST):
        return []
    return list(csv.DictReader(open(HIST, encoding='utf-8')))


HOLD = 60  # سیگنال بعد از ۶۰ جلسه «بسته» حساب می‌شود و نتیجه‌اش بازده همان ۶۰ جلسه است


def sig_result(t):
    """(بازده، برتری از شاخص، بسته‌شده؟) — برای سیگنال بسته بازده ۶۰ جلسه، وگرنه تا امروز."""
    closed = (t.get('sessions') or 0) >= HOLD and t.get(f'r{HOLD}') is not None
    if closed:
        return t[f'r{HOLD}'], t.get(f'x{HOLD}'), True
    return t['ret_pct'], t.get('x_ret'), False


def perf_lines(items):
    """کارنامه: برتری از شاخص کل (نه فقط سود خام)، افق‌های ۵/۲۰/۶۰ جلسه، و جدا کردن سیگنال‌های بسته‌شده."""
    L = []
    rs = [(t,) + sig_result(t) for t in items]
    xs = [x for _, _, x, _ in rs if x is not None]
    act = [r for r in rs if not r[3]]
    clo = [r for r in rs if r[3]]
    L.append(f"📊 کارنامه‌ی {fa(len(rs))} سیگنال ({fa(len(act))} فعال، {fa(len(clo))} بسته‌شده بعد از {fa(HOLD)} جلسه)")
    if xs:
        beat = sum(x > 0 for x in xs)
        L.append(f"   از شاخص کل بهتر: {fa(beat)} از {fa(len(xs))} | میانگین برتری از شاخص {sum(xs) / len(xs):+.1f}٪ | "
                 f"میانگین بازده خام {sum(r for _, r, _, _ in rs) / len(rs):+.1f}٪")
        for h in (5, 20, 60):
            v = [t[f'x{h}'] for t in items if t.get(f'x{h}') is not None]
            if v:
                L.append(f"   بعد از {fa(h)} جلسه: {fa(sum(x > 0 for x in v))} از {fa(len(v))} بهتر از شاخص، میانگین برتری {sum(v) / len(v):+.1f}٪")
    else:
        L.append(f"   میانگین بازده خام {sum(r for _, r, _, _ in rs) / len(rs):+.1f}٪ — داده‌ی شاخص کل امروز نیامد، پس برتری از بازار معلوم نیست.")
    key = (lambda r: -(r[2] if r[2] is not None else r[1]))
    rk = sorted(rs, key=key)
    k = min(5, max(1, len(rk) // 2))
    lab = 'برتری از شاخص' if xs else 'بازده'

    def ln(i, r):
        t, ret, x, c = r
        xt = f" | نسبت به شاخص {x:+.1f}٪" if x is not None else ''
        return f"{fa(i)}. {t['ticker']} (از {jdate(t['date'], True)}{'، بسته' if c else ''}): {ret:+.1f}٪{xt}"
    L.append(f'🏆 بهترین سیگنال‌ها (بر اساس {lab})')
    L += [ln(i, r) for i, r in enumerate(rk[:k], 1)]
    L.append(f'⚠️ بدترین سیگنال‌ها (بر اساس {lab})')
    L += [ln(i, r) for i, r in enumerate(reversed(rk[-k:]), 1)]
    L.append('بازده با قیمت تعدیل‌شده‌ی tsetmc؛ «برتری از شاخص» = بازده سهم منهای بازده شاخص کل در همان بازه.')
    return L


def merge(res_path, codal_path, track_path, regime_path=None):
    res = norm_res(jload(res_path, {'meta': {}, 'final': []}))
    reg = jload(regime_path, None) if regime_path else None
    up_set = {nz(x) for x in (reg or {}).get('up', [])}
    cod = jload(codal_path, {'res': {}, 'status': 'none'})
    trk = jload(track_path, [])
    today = dt.date.today()
    cache = jload(CACHE, {})
    for sym, rec in (cod.get('res') or {}).items():
        sym = nz(sym)
        rec = dict(rec)
        if rec.get('none') or rec.get('np_growth') is None:
            rec['none'] = rec.get('none') or 'no_data'
        rec['fetched'] = str(today)
        cache[sym] = rec
    os.makedirs(OUT, exist_ok=True)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    passed, failed, missing = [], [], []
    for x in res['final']:
        c = cache.get(x['sym'])
        s = status(c)
        {'pass': passed, 'fail': failed, 'missing': missing}[s].append((x, c))

    hist = read_hist()
    have = {h['ticker'] for h in hist}
    new = []
    for x, c in passed:
        if x['sym'] in have:
            continue
        row = {'date': str(today), 'ticker': x['sym'], 'name': x['name'], 'price': x['last'], 'setups': '|'.join(x['st']),
               'pe': round(x['fpe'], 2), 'sector_pe': x['spe'], 'chart': x['cp'], 'chart_score': x['cps'],
               'sector': x.get('sector') or '', 'insCode': x['code'], 'rev_growth': c['rev_growth'], 'np_growth': c['np_growth']}
        hist.append(row)
        new.append(x['sym'])
    with open(HIST, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for h in hist:
            w.writerow({k: h.get(k, '') for k in COLS})
    json.dump({'date': str(today), 'items': trk}, open(TRACK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    m = res.get('meta', {})
    L = ['📈 احتمال رشد تکنیکال و بنیادی — بورس ایران',
         f"آخرین جلسه: {jdate(m.get('date', '؟'))} | {fa(m.get('total', '؟'))} سهم بررسی شد، {fa(m.get('liquid', '؟'))} تا نقدشوندگی کافی داشتند، "
         f"{fa(m.get('tech', '؟'))} تا از صافی تکنیکال گذشتند، {fa(len(res['final']))} تا از P/E؛ "
         f"از این‌ها رشد فروش و سود کدال: {fa(len(passed))} قبول، {fa(len(failed))} رد، {fa(len(missing))} ناقص.", '']
    if reg and reg.get('breadth'):
        b = reg['breadth']
        tot = max(1, b['up'] + b['range'] + b['down'])
        pc = lambda v: fa(round(100 * v / tot))
        L += [f"🧭 رژیم بازار ({fa(tot)} سهم نقدشونده؛ اجماع K-Means و چینش میانگین‌ها): صعودی {pc(b['up'])}٪ | رنج {pc(b['range'])}٪ | نزولی {pc(b['down'])}٪", '']
    if passed:
        L.append(f"سیگنال‌های امروز ({fa(len(passed))} سهم؛ {fa(len(new))} تازه):")
        for i, (x, c) in enumerate(sorted(passed, key=lambda p: (0 if (not reg or p[0]['sym'] in up_set) else 1, -len(p[0]['st']), -p[0]['rank']))[:12], 1):
            st = '، '.join(SETUP_FA.get(s, s) for s in x['st'])
            tag = ' 🆕' if x['sym'] in new else ''
            rg = '' if not reg else (' | 🧭 رژیم: صعودی تأییدشده' if x['sym'] in up_set else ' | 🧭 رژیم: رنج/مختلط (احتیاط)')
            L += [f"{fa(i)}. {x['sym']} — {x['name'].strip()} | قیمت {x['last']:,.0f} ریال{tag}{rg}",
                  f"   📊 {st}", f"   🗺 {({'up': 'روند صعودی', 'down': 'روند نزولی', 'range': 'خنثی'}).get(x['cp'], x['cp'])} (امتیاز نمودار {fa(x['cps'])} از ۳)",
                  f"   ✅ P/E پیش‌بینی {x['fpe']:.2f} در برابر گروه {x['spe']} | رشد فروش {c['rev_growth']:+.1f}٪، رشد سود {c['np_growth']:+.1f}٪"
                  f" ({'تلفیقی' if c.get('consolidated') else 'شرکتی'}، دوره {c.get('period', '؟')})"]
    else:
        L.append('امروز سهمی از هر سه صافی (تکنیکال، P/E، رشد کدال) نگذشت.')
    if reg:
        opt = jload(OPT_JSON, {}) or {}
        has_put = {nz(x) for x in opt.get('undsDown', [])}
        L += ['', '📉 سهم‌های رو به نزول (برای نخریدن، خروج، یا بررسی اختیار فروش)']
        dn = reg.get('down', [])
        if dn:
            L.append('اجماع هر دو روش نزولی:')
            for i, x in enumerate(dn[:8], 1):
                L.append(f"{fa(i)}. {nz(x['sym'])} | قیمت {x['last']:,.0f} | ۲۰ روز {x['r20']:+.1f}٪ | از میانگین ۵۰: {x['d50']:+.1f}٪، از ۲۰۰: {x['d200']:+.1f}٪"
                         + (' | اختیار فروش دارد' if nz(x['sym']) in has_put else ''))
        else:
            L.append('امروز هیچ سهم نقدشونده‌ای اجماع نزولی نداشت (بازار کلی صعودی است).')
        wk = reg.get('weak', [])
        if wk:
            L.append('هشدار ضعیف‌تر (فقط یکی از دو روش نزولی):')
            for x in wk[:5]:
                L.append(f"• {nz(x['sym'])} | قیمت {x['last']:,.0f} | ۲۰ روز {x['r20']:+.1f}٪ | از میانگین ۵۰: {x['d50']:+.1f}٪"
                         + (' | اختیار فروش دارد' if nz(x['sym']) in has_put else ''))
        L.append('اعتبار (بک‌تست خارج از نمونه، ۳۶۰ سهم نقدشونده): برچسب نزولی حدود ۱۰٪ ضعیف‌تر از بازار در ۲۰ روز بعد بود (در هر دو نیمه‌ی زمانی)؛ '
                 'برچسب صعودی فقط حدود ۱.۵٪ بهتر از بازار — پس رژیم بیشتر فیلتر ریسک است تا تضمین. فروش استقراضی سهم در بورس ایران عملاً محدود است.')
    if missing:
        L += ['', f"⚠️ رشد کدال برای {fa(len(missing))} سهم هنوز خوانده نشده (کدال محدودیت دارد؛ به‌تدریج تکمیل می‌شود): "
                  + '، '.join(x['sym'] for x, _ in missing[:15]) + (' …' if len(missing) > 15 else '')]
    ok = [t for t in trk if t.get('ret_pct') is not None and t.get('ticker') != '__bench__']
    old = [t for t in ok if (today - dt.date.fromisoformat(t['date'])).days >= 1]
    if old:
        L += [''] + perf_lines(old)
    L += ['', 'همه‌ی سیگنال‌های تازه در تاریخچه ثبت می‌شود و سود/زیانشان از روز سیگنال پیگیری می‌شود. صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست.']
    open(MSG, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))
    print(json.dumps({'new': new, 'pass': len(passed), 'fail': len(failed), 'missing': len(missing)}, ensure_ascii=False), file=sys.stderr)


MAX_RATIO = 2.0  # قراردادی که نوسان ضمنی‌اش بیش از دو برابر نوسان واقعی پایه است «گران» حساب می‌شود و نمی‌آید


OPT_HIST = os.path.join(OUT, 'options_history.csv')
OPT_COLS = ['date', 'side', 'sym', 'und', 'S', 'K', 'exp', 'dte', 'prem', 'iv', 'hv', 'ratio']


def record_options(d, calls, puts, day):
    """موقعیت‌های پیشنهادی هر روز در options_history.csv ثبت می‌شود تا بعداً کارنامه‌شان (تا سررسید) حساب شود."""
    rows = list(csv.DictReader(open(OPT_HIST, encoding='utf-8'))) if os.path.exists(OPT_HIST) else []
    seen = {(r['date'], r['sym']) for r in rows}
    for side, lst in (('call', calls), ('put', puts)):
        for x in lst:
            if (day, x['sym']) not in seen:
                rows.append({'date': day, 'side': side, **{k: x.get(k, '') for k in OPT_COLS[2:]}})
    with open(OPT_HIST, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=OPT_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in OPT_COLS})
    return len({r['date'] for r in rows}), len(rows)


def options(res_path, session=None):
    """پیام «موقعیت های آپشن ایران» را از خروجی iran/browser/options_screen.js می‌سازد (فقط همان عددها).
    session (اختیاری، YYYYMMDD از GetMarketOverview): اگر تاریخ داده‌ی پایه یک جلسه عقب‌تر بود، خط تاریخ درست نوشته می‌شود."""
    d = jload(res_path, None)
    if not d or d.get('error') or 'cov' not in d:
        sys.exit('options: نتیجه‌ی معتبر نیست: ' + json.dumps(d, ensure_ascii=False)[:200])
    os.makedirs(OUT, exist_ok=True)
    json.dump(d, open(OPT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = d['cov']

    def row(i, x, sign):
        return [f"{fa(i)}. {x['sym']} — {x['und']} (قیمت {x['S']:,.0f}) | اعمال {x['K']:,.0f} | سررسید {x['exp'][5:]} ({fa(x['dte'])} روز)",
                f"   قیمت آپشن {x['prem']:,.0f} ریال | سربه‌سر: پایه باید {abs(x['be']):.1f}٪ {sign} برود | {fa(x['trades'])} معامله",
                f"   نوسان ضمنی {fa(x['iv'])}٪ در برابر واقعی {fa(x['hv'])}٪ ({x['ratio']:.1f} برابر) | بازده ۲۰ روزه‌ی پایه {x['ret20']:+.1f}٪"]

    dd = str(d.get('date', '')).replace('-', '')
    if session and dd and dd < str(session):
        when = f"قیمت‌ها: جلسه‌ی {jdate(session)} (میانگین ۵۰ روزه و نوسان پایه تا {jdate(dd)})"
    else:
        when = f"آخرین جلسه: {jdate(d.get('date', '؟'))}"
    L = ['🎯 موقعیت های آپشن ایران',
         f"{when} | {fa(c['total'])} قرارداد، {fa(c['traded'])} تا معامله شدند روی {fa(d['unds'])} دارایی پایه؛ "
         f"{fa(d['liq'])} تا نقدشونده بودند ({fa(d['liqCalls'])} کال، {fa(d['liqPuts'])} پوت).", '']
    calls = [x for x in d.get('calls', []) if x['ratio'] <= MAX_RATIO]
    puts = [x for x in d.get('puts', []) if x['ratio'] <= MAX_RATIO]
    ndays, nrec = record_options(d, calls, puts, str(session or dd or dt.date.today().strftime('%Y%m%d')))
    if calls:
        L.append('📈 کال (پایه بالای میانگین ۵۰ روزه؛ از ارزان به گران):')
        for i, x in enumerate(calls, 1):
            L += row(i, x, 'بالا')
    else:
        L.append('📈 کال: امروز کال نقدشونده‌ای با قیمت قابل‌قبول روی پایه‌ی صعودی نبود.')
    L.append('')
    if puts:
        L.append('📉 پوت (پایه زیر میانگین ۵۰ روزه؛ از ارزان به گران):')
        for i, x in enumerate(puts, 1):
            L += row(i, x, 'پایین')
    else:
        dn = d.get('undsDown') or []
        L.append('📉 پوت: امروز پوت نقدشونده‌ای با قیمت قابل‌قبول روی پایه‌ی نزولی نبود'
                 + (f" (پایه‌های زیر میانگین ۵۰ روزه: {'، '.join(dn[:8])})." if dn else '.'))
    L += ['', f"نوسان ضمنی با نرخ بهره‌ی {fa(d['rate'])}٪ حساب شده (میانه‌ی {fa(d['ratePairs'])} جفت کال/پوت بازار؛ نیمی از جفت‌ها بین {fa(d['rateLo'])} تا {fa(d['rateHi'])}٪)، پس تقریبی است. "
              'قیمت‌ها قیمت پایانی جلسه است.']
    skipped = c.get('unparsed', 0) + c.get('noUnd', 0) + c.get('noDate', 0)
    if skipped:
        L.append(f"⚠️ {fa(skipped)} قرارداد خوانده نشد (نام یا تاریخ ناشناخته).")
    L += [f"همه‌ی پیشنهادها ثبت می‌شوند تا کارنامه‌شان تا سررسید حساب شود ({fa(nrec)} پیشنهاد در {fa(ndays)} روز تا امروز).",
          'صرفاً غربال‌گری برای بررسی بیشتر؛ توصیه‌ی خرید نیست. خریدار آپشن ممکن است کل مبلغ پرداختی را از دست بدهد.']
    open(OPT_MSG, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'plan':
        plan(sys.argv[2])
    elif cmd == 'merge':
        merge(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else None)
    elif cmd == 'options':
        options(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        sys.exit('plan | merge | options')
