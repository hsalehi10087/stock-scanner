"""تصویر روزانه‌ی «احتمال رشد تکنیکال و بنیادی — بورس ایران». Usage: python tools/growth_image.py <font_dir> <out.png>
فونت‌ها: Titr.bold.ttf (B Titr) و Nazanin.regular.ttf (B Nazanin).
ورودی‌ها (همه در data/iran_growth، خروجی عینی ایجنت iran/iran_agent.py):
  today_results.json  نتیجه‌ی غربال tsetmc (همان results.json)     today_regime.json  رژیم بازار (اختیاری)
  codal_cache.json    رشد کدال        history.csv  سیگنال‌های ثبت‌شده
  track.json          بازده تعدیل‌شده‌ی هر سیگنال از track.js    last_prices.json  قیمت خام روز سیگنال و آخرین جلسه
هیچ عددی ساخته نمی‌شود؛ اگر قیمتی نبود ردیف «نامشخص» نوشته می‌شود."""
import csv
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'iran'))
sys.path.insert(0, str(ROOT / 'tools'))
import iran_agent as ia  # noqa: E402
from leaders_image import jalali  # noqa: E402

DATA = ROOT / 'data' / 'iran_growth'
FA = str.maketrans('0123456789,.', '۰۱۲۳۴۵۶۷۸۹٬/')
N_CARDS, N_BEST, N_WORST = 5, 7, 7
ADJ_TOL = 3.0  # اختلاف بازده تعدیل‌شده با نسبت قیمت خام بیش از این (درصدی) = افزایش سرمایه/سود نقدی


def esc(s):
    return html.escape(ia.nz(str(s)))


def num(v, d=0, sign=False):
    s = f'{abs(v):,.{d}f}'.translate(FA)
    p = '−' if v < 0 else ('+' if sign and v > 0 else '')
    return f'<bdi dir="ltr">{p}{s}</bdi>'


def fdate(d):
    return '<bdi dir="ltr">' + ia.jdate(d).translate(FA) + '</bdi>'


def pct(v, d=1, sign=True):
    cls = 'g' if v > 0 else ('r' if v < 0 else '')
    return f'<span class="{cls}">{num(v, d, sign)}٪</span>'


def load():
    res = ia.norm_res(ia.jload(DATA / 'today_results.json', {'meta': {}, 'final': []}))
    reg = ia.jload(DATA / 'today_regime.json', None)
    cache = ia.jload(ia.CACHE, {})
    hist = list(csv.DictReader(open(ia.HIST, encoding='utf-8')))
    trk = {t['ticker']: t for t in ia.jload(ia.TRACK, {}).get('items', [])}
    px = ia.jload(DATA / 'last_prices.json', {}).get('prices', {})
    return res, reg, cache, hist, trk, px


def signals(res, reg, cache):
    up = {ia.nz(s) for s in (reg or {}).get('up', [])}
    ok, miss, fail = [], 0, 0
    for x in res['final']:
        c = cache.get(x['sym'])
        s = ia.status(c)
        if s == 'pass':
            ok.append((x, c))
        elif s == 'fail':
            fail += 1
        else:
            miss += 1
    ok.sort(key=lambda p: (0 if (not reg or p[0]['sym'] in up) else 1, -len(p[0]['st']), -p[0]['rank']))
    return ok, fail, miss, up


def card(i, x, c, up, reg):
    disc = (1 - x['fpe'] / x['spe']) * 100
    setups = '، '.join(ia.SETUP_FA.get(s, s) for s in x['st'])
    chart = {'up': 'روند صعودی', 'down': 'روند نزولی', 'range': 'خنثی'}.get(x['cp'], x['cp'])
    rg = '' if not reg else ('<span class="tag g">رژیم صعودی</span>' if x['sym'] in up else '<span class="tag y">رژیم رنج</span>')
    kind = 'تلفیقی' if c.get('consolidated') else 'شرکتی'

    def cell(label, value):
        return f'<div><small>{label}</small><b>{value}</b></div>'

    return (f'<div class="card"><div class="top"><span class="sym">{num(i)}. {esc(x["sym"])}</span>'
            f'<span class="price">{num(x["last"])} <small>ریال</small></span></div>'
            f'<div class="nm">{esc(x["name"])} {rg}</div>'
            f'<div class="tech"><b>تکنیکال:</b> {num(len(x["st"]))} از {num(5)} الگو · امتیاز نمودار {num(x["cps"], 1)} از {num(3)}'
            f'<br><em>{esc(setups)} · {esc(chart)}</em></div>'
            f'<div class="grid">'
            + cell('P/E پیش‌بینی', f'{num(x["fpe"], 1)} <small>(گروه {num(x["spe"], 1)})</small>')
            + cell('ارزان‌تر از گروه', pct(disc, 0, False))
            + cell('رشد فروش', pct(c['rev_growth']))
            + cell('رشد سود', pct(c['np_growth']))
            + f'</div><div class="more">کدال: {kind}، دوره‌ی <bdi dir="ltr">{str(c.get("period", "؟")).translate(FA)}</bdi></div></div>')


def perf_rows(hist, trk, px):
    """هر سیگنال: قیمت خام روز سیگنال/امروز (از last_prices.json) و بازده تعدیل‌شده‌ی track.json؛ ناقص = نامشخص."""
    rows = []
    for h in hist:
        t, p = trk.get(h['ticker']), px.get(h['ticker'])
        r = {'sym': h['ticker'], 'date': h['date'], 'ret': None, 'base': None, 'last': None, 'adj': False, 'x': None, 'closed': False}
        if t and t.get('ret_pct') is not None:
            r['ret'], r['x'], r['closed'] = ia.sig_result(t)
        if p and p.get('base') and p.get('last'):
            r['base'], r['last'], r['date'] = p['base'], p['last'], p['base_date']
            if r['ret'] is not None and not r['closed'] and abs((p['last'] / p['base'] - 1) * 100 - r['ret']) > ADJ_TOL:
                r['adj'] = True
        rows.append(r)
    return rows


def perf_html(rows):
    xs = [r['x'] for r in rows if r['ret'] is not None and r['x'] is not None]
    key = (lambda r: -(r['x'] if r['x'] is not None else r['ret'])) if xs else (lambda r: -r['ret'])
    known = sorted([r for r in rows if r['ret'] is not None], key=key)
    n = len(known)
    win, lose = sum(r['ret'] > 0 for r in known), sum(r['ret'] < 0 for r in known)
    flat = n - win - lose
    avg = sum(r['ret'] for r in known) / n if n else 0
    unknown = len(rows) - n
    show = known if n <= N_BEST + N_WORST else known[:N_BEST] + [None] + known[-N_WORST:]

    def line(r, tag=''):
        if r is None:
            return f'<tr class="gap"><td colspan="6">⋯ {num(n - N_BEST - N_WORST)} سیگنال میانی در تصویر نیامده ⋯</td></tr>'
        pr = (lambda v: num(v)) if r['base'] else (lambda v: 'نامشخص')
        star = ' <span class="y">✱</span>' if r['adj'] else ''
        return (f'<tr><td class="s">{esc(r["sym"])}{tag}</td><td>{fdate(r["date"])}</td>'
                f'<td>{pr(r["base"])}</td><td>{pr(r["last"])}</td><td class="ret">{pct(r["ret"])}{star}</td>'
                f'<td class="ret">{pct(r["x"]) if r["x"] is not None else "—"}{" <small>بسته</small>" if r["closed"] else ""}</td></tr>')

    body = []
    for r in show:
        tag = ''
        if r is not None and r is known[0]:
            tag = ' <span class="lab g">بهترین</span>'
        elif r is not None and r is known[-1]:
            tag = ' <span class="lab r">ضعیف‌ترین</span>'
        body.append(line(r, tag))
    head = ('<tr><th>نماد</th><th>تاریخ سیگنال</th><th>قیمت سیگنال</th><th>قیمت امروز</th><th>سود/زیان</th><th>نسبت به شاخص</th></tr>')
    summ = (f'<div class="box sum">از {num(len(rows))} سیگنال ثبت‌شده: <b class="g">{num(win)} سودده</b> · '
            f'<b class="r">{num(lose)} زیان‌ده</b>' + (f' · {num(flat)} بدون تغییر' if flat else '')
            + f' · میانگین بازده {pct(avg)}'
            + (f'<br>از شاخص کل بهتر: <b>{num(sum(x > 0 for x in xs))} از {num(len(xs))}</b> · میانگین برتری از شاخص {pct(sum(xs) / len(xs))}'
               if xs else '<br>داده‌ی شاخص کل نیامد؛ برتری از بازار معلوم نیست.')
            + f'<br><small>سیگنال بعد از {num(ia.HOLD)} جلسه «بسته» می‌شود و نتیجه‌اش بازده همان {num(ia.HOLD)} جلسه است.</small>'
            + (f'<br>{num(unknown)} سیگنال نامشخص (قیمتی نبود).' if unknown else '') + '</div>')
    note = ''
    if any(r['adj'] for r in known):
        note = ('<div class="foot"><span class="y">✱</span> افزایش سرمایه یا سود نقدی؛ بازده با قیمت تعدیل‌شده حساب شده و با '
                'نسبت قیمت‌های خام فرق دارد.</div>')
    return f'<table>{head}{"".join(body)}</table>{summ}{note}'


def build(font_dir):
    res, reg, cache, hist, trk, px = load()
    m = res.get('meta', {})
    ok, fail, miss, up = signals(res, reg, cache)
    day = jalali(m['date']) if m.get('date') else ''
    cards = ''.join(card(i, x, c, up, reg) for i, (x, c) in enumerate(ok[:N_CARDS], 1))
    shown = min(N_CARDS, len(ok))
    regime = ''
    if reg and reg.get('breadth'):
        b = reg['breadth']
        tot = max(1, b['up'] + b['range'] + b['down'])
        u, r_, d = (round(b[k] * 100 / tot) for k in ('up', 'range', 'down'))
        regime = (f'<div class="reg"><span class="g">صعودی {num(u)}٪</span><span class="y">رنج {num(r_)}٪</span>'
                  f'<span class="r">نزولی {num(d)}٪</span></div>')
    font = pathlib.Path(font_dir).resolve().as_uri()
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:24px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:25px;line-height:1.5}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:28px;margin:26px 0 10px}}
.sub,.foot,small,.more,em{{color:#a9bbd0}} .sub{{font-size:22px}} em{{font-style:normal;font-size:22px}}
.g{{color:#5fe09b}} .r{{color:#ff6b6b}} .y{{color:#ffd166}}
.stats{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:12px 0}}
.stats div{{background:#1a2635;border-radius:12px;text-align:center;padding:6px 2px}} .stats b{{display:block;font-size:30px;font-family:T;font-weight:400}}
.stats small{{font-size:18px}}
.reg{{display:flex;justify-content:space-around;background:#1a2635;border-radius:12px;padding:6px;font-size:25px}}
.card,.box{{background:#1a2635;border-radius:16px;padding:12px 18px;margin-bottom:14px}}
.card{{border-right:7px solid #5fe09b}}
.top{{display:flex;justify-content:space-between;align-items:center}} .sym{{font-family:T;font-size:31px;color:#ffd166}}
.price{{font-size:28px}} small{{font-size:19px}} .nm{{font-size:23px;color:#cfdbea}}
.tag{{font-size:19px;border-radius:8px;padding:0 8px;margin-right:6px}} .tag.g{{background:#15432f}} .tag.y{{background:#4a3d12}}
.tech{{margin:6px 0;font-size:24px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;margin:6px 0 4px;background:#142030;border-radius:10px;padding:6px 0}}
.grid b{{font-size:27px;display:block}} .grid small{{display:block}}
.more{{font-size:20px}} .foot{{font-size:20px;margin-top:8px}}
table{{width:100%;border-collapse:collapse;background:#1a2635;border-radius:14px;overflow:hidden;font-size:23px}}
th{{font-family:T;font-weight:400;background:#243448;font-size:20px;padding:6px 4px}} td{{text-align:center;padding:6px 4px;border-top:1px solid #243448}}
td.s{{font-family:T;color:#ffd166;font-size:24px}} td.ret{{font-size:25px}} tr.gap td{{color:#a9bbd0;font-size:19px}}
.lab{{font-size:17px;border-radius:7px;padding:0 6px;font-family:N;color:#0f1722}} .lab.g{{background:#5fe09b}} .lab.r{{background:#ff6b6b}}
.sum{{margin-top:10px;font-size:25px;text-align:center}}
</style><body><h1>📈 احتمال رشد تکنیکال و بنیادی — بورس ایران</h1>
<div class="sub">{day} · آخرین جلسه</div>
<div class="stats"><div><b>{num(m.get('total', 0))}</b><small>سهم بررسی‌شده</small></div>
<div><b>{num(m.get('liquid', 0))}</b><small>نقدشونده</small></div>
<div><b>{num(m.get('tech', 0))}</b><small>صافی تکنیکال</small></div>
<div><b>{num(len(res['final']))}</b><small>صافی P/E</small></div>
<div><b class="g">{num(len(ok))}</b><small>سیگنال کامل</small></div></div>
{regime}
<h2>قوی‌ترین سیگنال‌های امروز</h2>
<div class="sub" style="margin-bottom:8px">{num(shown)} سیگنال از {num(len(ok))} سیگنال امروز (رشد فروش بیش از {num(ia.MIN_REV)}٪ و سود بیش از {num(ia.MIN_NP)}٪)</div>
{cards}
<div class="foot">کدال: {num(fail)} سهم رد شد و {num(miss)} سهم هنوز ناقص است (سیگنال نمی‌شوند).</div>
<h2>عملکرد سیگنال‌های قبلی</h2>
{perf_html(perf_rows(hist, trk, px))}
<div class="foot">بازده از روز سیگنال تا آخرین جلسه. صرفاً برای بررسی بیشتر؛ توصیه‌ی خرید نیست.</div></body></html>"""


def main():
    from playwright.sync_api import sync_playwright
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    page = out.with_suffix('.html')
    page.write_text(build(font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 760, 'height': 600}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page.as_uri(), wait_until='load')
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True)
        b.close()


if __name__ == '__main__':
    main()
