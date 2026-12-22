"""تصویرهای «رادار خریداران». Usage: python tools/radar_image.py <font_dir> <today.json|intraday.json> <out_prefix>
فونت‌ها: BNazanin.ttf و BMitra.ttf (بسته‌ی npm micro-persian-fonts). هیچ عددی ساخته نمی‌شود."""
import json, pathlib, shutil, sys, tempfile
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from radar_agent import cache, load, nz  # noqa: E402
from leaders_image import jalali  # noqa: E402
FA=str.maketrans('0123456789.','۰۱۲۳۴۵۶۷۸۹٫')
def n(v,dec=0,sign=False):
    s=f'{abs(v):,.{dec}f}'.translate(FA).replace(',','٬')
    p='−' if v<0 else ('+' if sign and v>0 else '')
    return f'<bdi dir="ltr">{p}{s}</bdi>'
def t(s): return s.replace('ك','ک').replace('ي','ی')
def pc(v): return f'<span class="{"g" if v>0 else "r" if v<0 else ""}">{n(v,1,True)}٪</span>'
def table(head,rows): return '<table><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</table>'
def sec(cls,title,sub,body): return f'<section class="{cls}"><h2>{title}</h2><p>{sub}</p>{body}</section>'
sym=lambda s:f'<b class="s">{t(s)}</b>'
def bar(v,mx,label): return f'<div class="bar"><i style="width:{min(100,v/mx*100):.0f}%"></i><span>{label}</span></div>'
CODAL = cache()
def fund(sym):
    c = CODAL.get(nz(sym))
    if not c or c.get('rev_growth') is None or c.get('np_growth') is None:
        return '<em class="na">کدال: نامشخص</em>'
    return '<em class="ok">بنیاد ✓</em>' if c['rev_growth'] > 10 and c['np_growth'] > 15 else '<em class="amb">بنیاد ضعیف</em>'
def trend(tr, grp):
    a = {1: '<em class="ok">صعودی</em>', 0: '<em class="na">خنثی</em>', -1: '<em class="red">نزولی</em>'}[tr]
    return a + (' <em class="ok">گروه قوی</em>' if grp else '')
def warn(own, fnd, spc=99):
    w = []
    if own <= -1: w.append('<em class="red">مالک عمده فروشنده</em>')
    elif fnd <= -1: w.append('<em class="amb">صندوق فروشنده</em>')
    if spc <= 5: w.append('<em class="amb">فروشنده‌ی خرد</em>')
    return ' '.join(w) or '—'
def head(title, part, date):
    return f'<header><div><h1>{title}</h1><span>{date} · بورس و فرابورس</span></div><b>{part}</b></header>'
FOOT = '<footer>منبع: tsetmc.com و کدال · سهم‌های با میانه‌ی ارزش معاملات روزانه زیر ۱ میلیارد تومان نیامده‌اند · این فهرست بررسی است، نه توصیه‌ی خرید.</footer>'

def eod(d):
    date = jalali(d['date']); m = d['market']
    tot = max(1, m[5] + m[6] + m[7])
    stats = '<div class="stats">' + ''.join(f'<div class="{c}"><b>{v}</b><span>{l}</span></div>' for c, v, l in [
        ('c1', n(m[0]), 'سهم نقدشونده'), ('c2', n(m[1]), 'سهم مثبت'), ('c3', n(m[2]), 'خریدار قوی (۲ برابر)'),
        ('c4', n(m[3]), 'حجم ۲ برابر عادی'), ('c5', n(m[4], 0, True), 'ورود پول حقیقی (میلیارد تومان)')]) + '</div>'
    reg = f'<div class="reg">وضعیت بازار (میانگین ۵۰ و ۲۰۰ روزه): <span class="g">صعودی {n(100*m[5]/tot)}٪</span> · خنثی {n(100*m[6]/tot)}٪ · <span class="r">نزولی {n(100*m[7]/tot)}٪</span></div>'
    G = [[sym(r[0]), n(r[1], 1) + ' برابر', n(r[8], 1) + ' برابر', n(r[6], 0, True), pc(r[7]), trend(r[11], r[12]), fund(r[0]), warn(r[9], r[10], r[3])] for r in d['G']]
    A = [[sym(r[0]), bar(r[1], 6, n(r[1], 1)), f'{n(r[2])} / {n(r[3])}', f'{n(r[4])} : {n(r[5])}', n(r[6], 0, True), pc(r[7]), trend(r[11], r[12]) + ' ' + fund(r[0]), warn(r[9], r[10], r[3])] for r in d['A']]
    B = [[sym(r[0]), bar(r[1], 5, n(r[1], 1) + ' برابر'), f'{n(r[2])} ← {n(r[3])}', f'{n(r[4],1)}٪ ← {n(r[5],1)}٪', n(r[6], 1), pc(r[7]), trend(r[8], r[9])] for r in d['B']]
    C = [[sym(r[0]), bar(-r[1], 12, n(-r[1], 1)), n(r[2], 1, True), f'{n(r[3],1)}٪ ← {n(r[4],1)}٪', f'<small>{t(r[7])}</small> ({n(r[8],1)})', pc(r[5])] for r in d['C']]
    D = [[sym(r[0]), n(r[3] / max(r[2], 1), 1) + ' برابر', f'{n(r[3])} / {n(r[2])}', f'{n(r[4])} : {n(r[5])}', n(r[6], 0, True), pc(r[7])] for r in d['D']]
    empty = lambda rows, hd: table(hd, rows) if rows else '<p>امروز سهمی با این شرط نبود.</p>'
    p1 = head('رادار خریداران بازار', '۱ از ۲', date) + stats + reg + \
        sec('gold', '⭐ خریدار قوی + حجم غیرعادی', f'قدرت خریدار ۱٫۵ برابر به بالا، حجم ۲ برابر میانگین ۳۰ روز، قیمت مثبت · {n(len(G))} سهم از {n(d["n"][1])}', empty(G, ['نماد', 'قدرت', 'حجم', 'ورود پول', 'قیمت', 'روند و گروه', 'کدال', 'هشدار'])) + \
        sec('green', '💪 قدرت خریداران بالا', 'سرانه‌ی خرید ÷ سرانه‌ی فروش حقیقی. ترتیب: بیشترین ورود پول (میلیارد تومان). سرانه به میلیون تومان.', empty(A, ['نماد', 'قدرت', 'سرانه خرید/فروش', 'خریدار : فروشنده', 'ورود پول', 'قیمت', 'روند و کدال', 'هشدار'])) + \
        sec('blue', '🔥 حجم غیرعادی و خرید سهامداران عمده', 'سهامداران بالای ۱٪ در برابر حدود ۲۰ روز معاملاتی قبل.', empty(B, ['نماد', 'حجم', 'تعداد عمده‌ها', 'درصد عمده‌ها', 'قدرت خریدار', 'قیمت', 'روند و گروه']))
    T = d['track']
    def tr_row(name, v):
        cell = lambda k, ex, win: f'{pc(ex)} <small>({n(win)}٪ موفق، {n(k)} سیگنال)</small>' if k else 'هنوز زود است'
        return [name, cell(*v[:3]), cell(*v[3:])]
    tracking = table(['فهرست', 'بعد از ۵ روز', 'بعد از ۲۰ روز'], [tr_row('⭐ خریدار + حجم', T['G']), tr_row('💪 خریدار قوی', T['A']), tr_row('⏱ هشدار حین بازار', T['I'])])
    bt = table(['نشانه', 'برتری ۵ روزه', 'دفعات بهتر از بازار', 'اگر فردا جهش نکرده بود'], [
        ['خریدار قوی + حجم + قیمت مثبت', pc(1.9), n(58) + '٪', pc(-0.2)], ['فقط خریدار قوی', pc(1.2), n(55) + '٪', pc(-0.4)],
        ['فقط حجم ۲ برابر', pc(0.3), n(49) + '٪', '—'], ['فروشنده‌ی قوی', pc(-0.9), n(42) + '٪', '—']])
    p2 = head('فروشندگان و کارنامه', '۲ از ۲', date) + \
        sec('red', '🚨 مالکان عمده در حال فروش', f'کاهش سهم مالکان عمده (بدون صندوق و بازارگردان) در حدود ۲۰ روز، واحد درصد · {n(len(C))} سهم از {n(d["n"][3])}', empty(C, ['نماد', 'فروش مالک', 'تغییر صندوق‌ها', 'درصد عمده‌ها', 'بزرگ‌ترین فروشنده (تغییر)', 'قیمت'])) + \
        sec('orange', '🔻 فروشندگان درشت', 'سرانه‌ی فروش چند برابر سرانه‌ی خرید است.', empty(D, ['نماد', 'قدرت فروشنده', 'سرانه فروش/خرید', 'خریدار : فروشنده', 'ورود پول', 'قیمت'])) + \
        sec('purple', '📒 کارنامه‌ی سیگنال‌های ایجنت', 'برتری نسبت به سهم میانه‌ی بازار در همان بازه؛ خرید در پایان روز بعد (هشدار: قیمت لحظه‌ی هشدار).', tracking) + \
        sec('purple', '🧪 آزمون گذشته (حدود ۲۵۰ روز تا آذر ۱۴۰۵)', 'میانگین برتری نسبت به سهم میانه، بدون کارمزد. برتری بیشتر از سهم‌هایی آمده که فردا هم جهش کرده‌اند و خریدشان سخت است.', bt) + FOOT
    return [p1, p2]

def intraday(d):
    rows = [[sym(r[0]), n(r[1], 1) + ' برابر', f'{n(r[2])} : {n(r[3])}', n(r[4], 0, True), pc(r[5]), n(r[6], 1) + ' برابر', fund(r[0])] for r in d['rows']]
    body = table(['نماد', 'قدرت خریدار', 'خریدار : فروشنده', 'ورود پول', 'قیمت', 'سرعت حجم', 'کدال'], rows) if rows else '<p>الان سهمی با این شرط نیست.</p>'
    return [head('هشدار حین بازار (آزمایشی)', n(int(d['time'][:2])) + ':' + d['time'][3:].translate(FA), jalali(d['date'])) +
            sec('gold', '⏱ خریدار قوی، هنوز به سقف نرسیده', 'قدرت ۲ برابر به بالا و حجم برآوردی ۲ برابر عادی. این روش هنوز آزمایش نشده؛ نتیجه‌اش در کارنامه‌ی شب ثبت می‌شود.', body) + FOOT]

css='''@font-face{font-family:N;src:url(BNazanin.ttf)}@font-face{font-family:M;src:url(BMitra.ttf)}
body{margin:0;width:1000px;padding:24px;box-sizing:border-box;background:#f1f4fb;font-family:M;font-size:23px;color:#1c2438}
header{background:linear-gradient(120deg,#312e81,#7c3aed,#db2777);color:#fff;border-radius:22px;padding:14px 28px;display:flex;justify-content:space-between;align-items:center}
h1{font-family:N;margin:0;font-size:46px}header b{font-family:N;font-size:28px;background:#ffffff33;border-radius:12px;padding:2px 14px}
.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-top:14px}.stats div{color:#fff;border-radius:16px;text-align:center;padding:8px 4px}
.stats b{display:block;font-family:N;font-size:40px}.stats span{font-size:18px}.c1{background:#2563eb}.c2{background:#059669}.c3{background:#0d9488}.c4{background:#ea580c}.c5{background:#7c3aed}
section{background:#fff;border-radius:20px;margin-top:18px;overflow:hidden;box-shadow:0 3px 14px #1c24381a;padding-bottom:6px}
h2{font-family:N;margin:0;padding:8px 20px;color:#fff;font-size:31px;background:var(--c)}p{margin:6px 18px;font-size:20px;color:#55607a}
.gold{--c:linear-gradient(90deg,#b45309,#f59e0b);--l:#fff7e0}.green{--c:linear-gradient(90deg,#047857,#10b981);--l:#e8faf2}.blue{--c:linear-gradient(90deg,#1d4ed8,#38bdf8);--l:#e9f4ff}
.red{--c:linear-gradient(90deg,#b91c1c,#f43f5e);--l:#ffecef}.orange{--c:linear-gradient(90deg,#c2410c,#fb923c);--l:#fff1e6}.purple{--c:linear-gradient(90deg,#5b21b6,#a855f7);--l:#f4ecff}
table{width:100%;border-collapse:collapse}th{font-family:N;background:var(--l);font-size:21px;padding:4px}td{text-align:center;padding:4px;border-bottom:1px solid #eef0f6}
tr:nth-child(odd) td{background:#fafbfe}.s{font-family:N;font-size:27px}small{font-size:18px}.g{color:#047857;font-weight:bold}.r{color:#c81e3a;font-weight:bold}
.bar{position:relative;background:var(--l);border-radius:8px;min-width:120px;height:30px;overflow:hidden}.bar i{position:absolute;right:0;top:0;bottom:0;background:var(--c);opacity:.35}.bar span{position:relative;font-weight:bold}
em{font-style:normal;font-size:17px;border-radius:8px;padding:1px 7px;white-space:nowrap;display:inline-block}em.red{background:#fde0e4;color:#a50f2a}em.amb{background:#fdf0c8;color:#7a4b00}em.ok{background:#dcf7e9;color:#056443}
.note{margin:10px 16px;padding:8px 14px;background:#fff7e0;border-right:7px solid #f59e0b;border-radius:10px;font-size:22px}
footer{font-size:18px;color:#6b7590;margin-top:12px;text-align:center}'''
EXTRA = '.reg{background:#fff;border-radius:14px;margin-top:10px;padding:4px;text-align:center}em.na{background:#eceff5;color:#56607a}td{font-size:21px}\n'

def main():
    font_dir, src, prefix = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    d = load(src)
    pages = eod(d) if 'market' in d else intraday(d)
    tmp = pathlib.Path(tempfile.mkdtemp())
    for f in ('BNazanin.ttf', 'BMitra.ttf'):
        shutil.copy(font_dir / f, tmp / f)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1000, 'height': 400}, device_scale_factor=1.5)
        for i, body in enumerate(pages, 1):
            f = tmp / f'p{i}.html'
            f.write_text(f'<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>{css}{EXTRA}</style><body>{body}</body></html>', encoding='utf-8')
            pg.goto(f.as_uri())
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(400)
            pg.screenshot(path=f'{prefix}_{i}.png', full_page=True)
        b.close()


if __name__ == '__main__':
    main()
