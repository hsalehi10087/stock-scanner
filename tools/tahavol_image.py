"""تصویر روزانه‌ی «تحول بنیادی». Usage: python tools/tahavol_image.py <font_dir> <today.json> <out.png>
فونت‌ها: Titr.bold.ttf (تیتر) و Nazanin.regular.ttf (متن)."""
import html
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

FA = str.maketrans('0123456789,.', '۰۱۲۳۴۵۶۷۸۹٬٫')


def esc(s):
    return html.escape(str(s))


def num(v, d=0):
    s = f'{abs(v):,.{d}f}'.translate(FA)
    return f'<bdi dir="ltr">{"−" if v < 0 else ""}{s}</bdi>'


def money(v):  # میلیون ریال ← میلیارد تومان
    t = v / 10000
    return num(t, 0 if abs(t) >= 100 else 1)


def change(cur, prev):
    if prev <= 0:
        return '<b class="up">از زیان به سود</b>' if cur > 0 else '—'
    g = (cur / prev - 1) * 100
    return f'<b class="{"up" if g >= 0 else "dn"}"><bdi dir="ltr">{"+" if g >= 0 else "−"}{num(abs(g))}٪</bdi></b>'


def story(c):
    om_p, om_c = c['op_prev'] / c['rev_prev'] * 100, c['op_cur'] / c['rev_cur'] * 100
    return (f"از هر ۱۰۰ تومان فروش، {num(om_c)} تومان سود عملیاتی مانده؛ سال قبل {num(om_p)} تومان بود."
            if om_p >= 0 else
            f"سال قبل از کار اصلی زیان می‌داد؛ حالا از هر ۱۰۰ تومان فروش {num(om_c)} تومان سود عملیاتی دارد.")


def card(i, c):
    rows = ''.join(
        f'<tr><td>{t}</td><td>{money(c[k + "_prev"])}</td><td>{money(c[k + "_cur"])}</td><td>{change(c[k + "_cur"], c[k + "_prev"])}</td></tr>'
        for t, k in (('فروش / درآمد', 'rev'), ('سود عملیاتی', 'op'), ('سود خالص', 'np')))
    facts = []
    if c.get('pe'):
        facts.append(f"قیمت به سود: {num(c['pe'], 1)}" + (f" (گروه {num(c['spe'], 1)})" if c.get('spe') else ''))
    if c.get('m1') is not None:
        facts.append(f"قیمت در یک ماه: <bdi dir=\"ltr\">{'+' if c['m1'] >= 0 else '−'}{num(abs(c['m1']))}٪</bdi>")
    if not c.get('pe') and c.get('m1') is None:
        facts.append('قیمت از tsetmc نیامد (نامشخص)')
    tags = ''.join(f'<span>{esc(k)}</span>' for k in c['kinds'])
    warn = f'<div class="warn">⚠️ {"؛ ".join(esc(x) for x in c["caution"])}</div>' if c['caution'] else ''
    period = f"{num(c['months'])} ماهه تا {esc(c['period'].translate(FA))} · {'حسابرسی شده' if c['audited'] else 'حسابرسی نشده'}" \
             f"{' · تلفیقی' if c['consolidated'] else ''} · {esc(c['market'])}"
    return (f'<div class="card"><div class="head"><h2>{num(i)}. {esc(c["sym"])}</h2><div class="tags">{tags}</div></div>'
            f'<div class="nm">{esc(c["name"])}<br>{period}</div>'
            f'<table><tr><th>میلیارد تومان</th><th>سال قبل</th><th>امسال</th><th>تغییر</th></tr>{rows}</table>'
            f'<div class="story">{story(c)}</div>'
            f'<div class="facts">{" &nbsp;|&nbsp; ".join(facts)}</div>{warn}</div>')


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    s = d['stats']
    cards = ''.join(card(i, c) for i, c in enumerate(d['cards'], 1)) or '<div class="card">امروز سهمی شرط‌های تحول بنیادی را نداشت.</div>'
    extra = []
    if d.get('more'):
        extra.append('سایر سهم‌های واجد شرط: ' + '، '.join(esc(x) for x in d['more']))
    if s.get('non_operating'):
        extra.append('کنار گذاشته شد چون سودشان بیشتر از کار اصلی نیست: ' + '، '.join(esc(x) for x in s['non_operating']))
    if s.get('pending'):
        extra.append(f"{num(s['pending'])} گزارش هنوز خوانده نشده و در اجرای بعد بررسی می‌شود.")
    if s.get('incomplete', 0) + s.get('mismatch', 0):
        extra.append(f"{num(s.get('incomplete', 0) + s.get('mismatch', 0))} گزارش عدد کامل و قابل تطبیق نداشت و حساب نشد (مثل بانک‌ها و بیمه‌ها).")
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:760px;padding:26px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:21px;line-height:1.55}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:36px}} h2{{font-size:27px}}
.sub{{color:#9fb0c4;margin-bottom:14px}}
.card{{background:#1a2635;border-radius:16px;padding:14px 18px;margin-bottom:14px;border-right:6px solid #2fbf71}}
.head{{display:flex;justify-content:space-between;align-items:center}}
.tags span{{background:#244a38;color:#8ef0b8;border-radius:20px;padding:2px 12px;margin-right:6px;font-size:18px}}
.nm{{color:#9fb0c4;font-size:18px}}
table{{width:100%;border-collapse:collapse;margin:8px 0}} td,th{{padding:3px 8px;border-bottom:1px solid #2a3a50;text-align:right}}
th{{color:#9fb0c4;font-weight:400;font-size:18px}} .up{{color:#5fe09b}} .dn{{color:#ff8b8b}}
.facts{{color:#c5d3e4}} .warn{{color:#f3c55f;font-size:19px}}
.foot{{color:#9fb0c4;font-size:18px}}
</style><body><h1>🔄 تحول بنیادی</h1>
<div class="sub">{esc(d['date'].translate(FA))} — {num(s['read'])} صورت مالی تازه در بورس و فرابورس بررسی شد؛ {num(len(d['cards']) + len(d.get('more', [])))} سهم تحول داشت.</div>
{cards}
<div class="foot">{'<br>'.join(extra)}<br>
شرط تحول (مقایسه با دوره‌ی مشابه سال قبل): از زیان به سود با رشد فروش ۳۰٪؛ یا رشد سود ۱۰۰٪ و فروش ۶۰٪؛
یا ۱۰ واحد بهتر شدن حاشیه‌ی سود عملیاتی. دست‌کم ۶۰٪ سود باید از کار اصلی باشد.<br>
منبع: کدال و بورس تهران. این گزارش توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


def main():
    font_dir, src, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]).resolve()
    with open(src, encoding='utf-8') as f:
        data = json.load(f)
    page_file = out.with_suffix('.html')
    page_file.write_text(build(data, font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={'width': 760, 'height': 900}, device_scale_factor=2, java_script_enabled=False)
        page.goto(page_file.as_uri(), wait_until='load')
        page.wait_for_timeout(800)
        page.screenshot(path=str(out), full_page=True)
        b.close()


if __name__ == '__main__':
    main()
