"""تصویر روزانه‌ی «لیدر گروه‌ها». Usage: python tools/leaders_image.py <font_dir> <today.json> <out.png>
ورودی: خروجی عینی iran/browser/leaders.js. فیلد check (جمع همه‌ی عددها) برای کشف خطای رونویسی تطبیق داده می‌شود.
new/go: [گروه, تعداد نماد, در صف, تغییر٪, روزِ حرکت, ارزش/میانگین, پول حقیقی (میلیارد تومان), لیدر, روزِ صف لیدر, ساعت, q|t, هم‌زمان, بعدی‌ها]
ready: [گروه, تغییر٪, قدرت خریدار, پول حقیقی, ارزش/میانگین, نمادها]"""
import datetime as dt
import html
import json
import pathlib
import sys

FA = str.maketrans('0123456789,.', '۰۱۲۳۴۵۶۷۸۹٬٫')


def esc(s):
    return html.escape(str(s).replace('ي', 'ی').replace('ك', 'ک').strip())


def num(v, d=0, sign=False):
    s = f'{abs(v):,.{d}f}'.translate(FA)
    p = '−' if v < 0 else ('+' if sign and v > 0 else '')
    return f'<bdi dir="ltr">{p}{s}</bdi>'


def jalali(dint):
    g = dt.date(dint // 10000, dint // 100 % 100, dint % 100)
    gy = g.year
    gdm = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if g.month > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + g.day + gdm[g.month - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    jm, jd = (1 + days // 31, 1 + days % 31) if days < 186 else (7 + (days - 186) // 30, 1 + (days - 186) % 30)
    wd = ['دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه', 'شنبه', 'یکشنبه'][g.weekday()]
    return f'{wd} ' + f'{jy}/{jm:02d}/{jd:02d}'.translate(FA)


def total(v):
    if isinstance(v, bool):
        return 0
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, dict):
        return sum(total(x) for k, x in v.items() if k != 'check')
    if isinstance(v, list):
        return sum(total(x) for x in v)
    return 0


MAX_NEW = 6  # در بازار همه‌سبز ده‌ها گروه «تازه» می‌شوند؛ فقط قوی‌ترین‌ها در تصویر


def table(rows):
    out = ''
    for r in rows:
        name, n, q, chg, age, vr, flow, sym, day, time, by, same, nxt = r
        when = f'<bdi dir="ltr">{time.translate(FA)}</bdi>' if time else '—'
        tie = f'<small>+{num(same)} هم‌زمان</small>' if same > 0 else ''
        out += (f'<tr><td class="g">{esc(name)}<small>{num(q)} از {num(n)} نماد در صف'
                f'{" · روز " + num(age) + ("+" if age >= 11 else "") + " حرکت" if age > 1 else ""}</small></td>'
                f'<td class="s">{esc(sym)}<small>{"بعدی: " + esc(nxt) if nxt else ""}</small></td>'
                f'<td>{"روز " + num(day) if day > 1 else "امروز"}</td><td>{when}{tie}</td>'
                f'<td class="{"up" if flow >= 0 else "dn"}">{num(flow, sign=True)}</td></tr>')
    return ('<table><tr><th>گروه</th><th>لیدر</th><th>صف / سقف</th><th>ساعت</th><th>پول حقیقی<br>(میلیارد تومان)</th></tr>'
            + out + '</table>')


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    n, up, q, _err = d['market']
    mood = ''
    if up / max(n, 1) >= 0.7:
        mood = '<div class="note">⚠️ امروز بیشتر بازار هم‌زمان سبز است؛ لیدرِ گروه‌ها کمتر از روزهای عادی معنا دارد.</div>'
    # گروه‌های تازه: قوی‌ترین‌ها اول (سهم نمادهای در صف، بعد پول حقیقی)؛ فقط MAX_NEW تا در تصویر، بقیه با نام
    ranked = sorted(d['new'], key=lambda r: (-(r[2] / max(r[1], 1)), -r[6]))
    extra = ranked[MAX_NEW:]
    more = (f'<div class="hint">و {num(len(extra))} گروه تازه‌ی ضعیف‌تر: ' + '، '.join(esc(r[0]) for r in extra[:15])
            + (' …' if len(extra) > 15 else '') + '</div>') if extra else ''
    new = (table(ranked[:MAX_NEW]) + more) if d['new'] else '<div class="box">امروز گروه تازه‌ای حرکت را شروع نکرد.</div>'
    go = table(d['go']) if d['go'] else '<div class="box">گروهی در ادامه‌ی حرکت نبود.</div>'
    ready = ''.join(
        f'<div class="box"><b>{esc(g)}</b> — {esc(s)}<small>قدرت خریدار {num(pw, 1)} برابر فروشنده · '
        f'پول حقیقی {num(fl, sign=True)} میلیارد تومان · ارزش معاملات {num(vr, 1)} برابر معمول</small></div>'
        for g, c, pw, fl, vr, s in d['ready']) or '<div class="box">امروز گروه در حال استراحتی نشانه‌ی ورود پول نداشت.</div>'
    rest = ('<h2>😴 در حال استراحت</h2><div class="box">' + '، '.join(esc(x) for x in d['rest']) + '</div>') if d['rest'] else ''
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:T;src:url({font}/Titr.bold.ttf)}}
@font-face{{font-family:N;src:url({font}/Nazanin.regular.ttf)}}
body{{margin:0;width:820px;padding:24px;box-sizing:border-box;background:#0f1722;color:#eef3f9;font-family:N;font-size:21px;line-height:1.45}}
h1,h2{{font-family:T;font-weight:400;margin:0}} h1{{font-size:35px}} h2{{font-size:26px;margin:20px 0 6px}}
.sub,.hint{{color:#9fb0c4}} .hint{{font-size:17px;margin-bottom:6px}} small{{display:block;font-size:15px;color:#9fb0c4;font-weight:400}}
table{{width:100%;border-collapse:collapse;background:#1a2635;border-radius:14px;overflow:hidden}}
td,th{{padding:6px 8px;border-bottom:1px solid #2a3a50;text-align:center}} th{{color:#9fb0c4;font-weight:400;font-size:16px}}
td.g{{text-align:right;width:36%}} td.s{{font-family:T;font-size:22px;color:#ffd166}} td.s small{{font-family:N}}
.up{{color:#5fe09b}} .dn{{color:#ff6b6b}} .box{{background:#1a2635;border-radius:12px;padding:9px 14px;margin-bottom:7px}}
.note{{background:#3a3020;border-radius:12px;padding:8px 14px;margin-top:10px}} .foot{{font-size:16px;color:#9fb0c4;margin-top:16px}}
</style><body><h1>🧭 لیدر گروه‌های بورس</h1>
<div class="sub">{jalali(d['date'])} — {num(up)} سهم از {num(n)} سهم مثبت، {num(q)} سهم در صف خرید</div>{mood}
<h2>🚀 تازه شروع به حرکت کرده‌اند</h2><div class="hint">روز اول یا دوم حرکت گروه؛ {num(min(len(d['new']), MAX_NEW))} گروه قوی‌تر از {num(len(d['new']))} (بیشترین سهم نماد در صف، بعد پول حقیقی)</div>{new}
<h2>👀 آماده‌ی حرکت (هنوز راه نیفتاده)</h2><div class="hint">استراحت کرده‌اند ولی پول حقیقی و حجم در حال ورود است</div>{ready}
<h2>🔥 در ادامه‌ی حرکت</h2><div class="hint">سه روز یا بیشتر پشت سر هم؛ احتمال استراحت بیشتر است</div>{go}
{rest}
<div class="foot">لیدر: سهم در صف خریدی که چند روز بیشتر پشت سر هم به سقف رسیده؛ در تساوی، زودترین ساعت امروز. پول حقیقی = خرید منهای فروش حقیقی‌ها.<br>
منبع: tsetmc. فقط اطلاع‌رسانی است و توصیه‌ی خرید یا فروش نیست.</div></body></html>"""


def main():
    from playwright.sync_api import sync_playwright
    font_dir, src, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]).resolve()
    d = json.loads(pathlib.Path(src).read_text(encoding='utf-8'))
    if abs(total(d) - d['check']) > 0.2:
        sys.exit(f'check mismatch: {total(d):.1f} != {d["check"]} (رونویسی داده خطا دارد)')
    page = out.with_suffix('.html')
    page.write_text(build(d, font_dir), encoding='utf-8')
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 820, 'height': 900}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page.as_uri(), wait_until='load')
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True)
        b.close()


if __name__ == '__main__':
    main()
