"""Render the weekly 'block trades on numbered symbols' image.

Usage: python tools/block_image.py <font_dir> <out.png>
Env BLOCK_DATA = raw output of iran/browser/block_weekly.js: {"date":20261209,"n":11,"rows":[{...}]}
"""
import html, json, os, pathlib, sys
from playwright.sync_api import sync_playwright

FA = str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫")
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
fix = lambda s: str(s).replace("ي", "ی").replace("ك", "ک").replace("‌", " ").strip()
esc = lambda s: html.escape(fix(s))
num = lambda v: f"{int(round(v)):,}".translate(FA)


def g2j(gy, gm, gd):
    g_d = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d[gm - 1]
    jy = -1595 + 33 * (days // 12053); days %= 12053
    jy += 4 * (days // 1461); days %= 1461
    if days > 365:
        jy += (days - 1) // 365; days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def jdate(d, full=True):
    jy, jm, jd = g2j(d // 10000, d // 100 % 100, d % 100)
    return f"{jd} {MONTHS[jm - 1]}".translate(FA) if not full else f"{jy}/{jm:02d}/{jd:02d}".translate(FA)


def tm(rial):  # rial -> "میلیارد تومان" text
    t = rial / 1e10
    return (f"{t:,.1f}" if t < 10 else f"{t:,.0f}").translate(FA).replace(".", "٫") + " میلیارد تومان"


def pct(v):
    s = f'{"+" if v > 0 else "−" if v < 0 else ""}{abs(v):.1f}'.translate(FA).replace(".", "٫") + "٪"
    return f'<bdi dir="ltr" class="{"up" if v > 0 else "dn" if v < 0 else ""}">{s}</bdi>'


def line(r):
    days = "، ".join(jdate(x, False) for x in r.get("dayList", []))
    pe = f"؛ P/E {r['pe']}".translate(FA) if r.get("pe") not in (None, "", "0", "0.0") else ""
    return (f"{num(r['heavyDays'])} روز معامله عمده ({days})؛ بزرگ‌ترین: {jdate(r['bigD'], False)} با {tm(r['bigV'])} "
            f"در {num(r['bigN'])} معامله{pe}.")


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    rows = d.get("rows", [])
    body = ""
    for i, r in enumerate(rows, 1):
        body += (f'<tr class="m"><td class="n">{num(i)}</td><td class="s">{esc(r["sym"])}<small>{esc(r["name"])}</small></td>'
                 f'<td class="y">{tm(r["total"])}</td><td>{pct(r["r5"])}</td><td>{pct(r["r20"])}</td><td>{num(r["last"])}</td></tr>'
                 f'<tr class="l"><td></td><td colspan="5">{line(r)}</td></tr>')
    table = ('<table><tr><th></th><th>نماد</th><th>ارزش معاملات عمده</th><th>۵ روز</th><th>۲۰ روز</th><th>قیمت (ریال)</th></tr>'
             + body + "</table>") if rows else '<div class="box">این هفته نماد عددی در حال رشدی با معامله عمده نبود.</div>'
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:V;src:url({font}/Vazirmatn-Regular.ttf)}}
@font-face{{font-family:V;font-weight:700;src:url({font}/Vazirmatn-Bold.ttf)}}
body{{margin:0;width:800px;background:#0f1722;color:#e8eef6;font-family:V;padding:28px;box-sizing:border-box}}
h1{{margin:0;font-size:28px}}.sub{{color:#9fb0c4;font-size:15px;margin:4px 0 14px}}
table{{width:100%;border-collapse:collapse;font-size:16px;background:#1a2635;border-radius:14px;overflow:hidden}}
td,th{{padding:8px 10px;text-align:center}}th{{color:#9fb0c4;font-weight:400;font-size:13px;border-bottom:1px solid #263548}}
tr.m td{{border-top:1px solid #263548}}td.s{{text-align:right;font-weight:700;font-size:18px}}td.s small{{display:block;font-weight:400;color:#9fb0c4;font-size:12px}}
td.n{{color:#9fb0c4;width:26px}}td.y{{font-weight:700;color:#7fb8ff}}
tr.l td{{text-align:right;color:#b9c7d8;font-size:13px;padding:0 12px 10px 12px;line-height:1.8}}
.up{{color:#5fe09b}}.dn{{color:#ff6b6b}}.box{{background:#1a2635;border-radius:14px;padding:12px 16px;font-size:15px}}
.foot{{font-size:12.5px;color:#9fb0c4;margin-top:18px;line-height:1.9}}
</style><body><h1>🧱 معاملات عمده نمادهای عددی</h1>
<div class="sub">{jdate(d["date"])} — ۵ روز معاملاتی اخیر؛ فقط نمادهای در حال رشد (۵ و ۲۰ روزه مثبت)</div>
{table}
<div class="foot">روز عمده: ارزش معاملات روز حداقل ۵۰۰ میلیون تومان و میانگین هر معامله آن روز حداقل ۵۰۰ میلیون تومان (تفکیک تک‌تک معاملات در دسترس نبود).<br>
خلاصه‌ی هر سهم از قیمت و معاملات tsetmc ساخته شده، نه از گزارش‌های کدال. صرفاً اطلاع‌رسانی است و توصیه‌ی سرمایه‌گذاری نیست.</div></body></html>"""


def main():
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    data = json.loads(os.environ["BLOCK_DATA"])
    page_file = out.with_suffix(".html")
    page_file.write_text(build(data, font_dir), encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 800, "height": 900}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page_file.as_uri(), wait_until="load"); pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True); b.close()


if __name__ == "__main__":
    main()
