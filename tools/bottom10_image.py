"""Render the daily 'worst stocks since 1404' image from JSON in BOTTOM10_DATA.

Usage: python tools/bottom10_image.py <font_dir> <out.png>
JSON: {"date":"۱۴۰۵/۰۹/۱۹","n":537,
       "bottom":[{"sym","name","ytd","r5","r20","last","vol","volx"}],   # 10
       "turning":[same keys]}                                            # 0..5
"""
import html, json, os, pathlib, sys
from playwright.sync_api import sync_playwright

FA = str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫")
fix = lambda s: str(s).replace("ي", "ی").replace("ك", "ک").replace("‌", " ").strip()
esc = lambda s: html.escape(fix(s))
num = lambda v: f"{int(round(v)):,}".translate(FA)


def pct(v, color=True):
    s = f'{"+" if v > 0 else "−" if v < 0 else ""}{abs(v):.1f}'.translate(FA) + "٪"
    cls = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<bdi dir="ltr" class="{cls if color else ""}">{s.replace(".", "٫")}</bdi>'


def table(rows, ytd_cls, h=None, sort=False):
    h = h or {}
    if sort:
        rows = sorted(rows, key=lambda r: r["ytd"])
    out = ""
    for i, r in enumerate(rows, 1):
        out += (f'<tr><td class="n">{num(i)}</td><td class="s">{esc(r["sym"])}<small>{esc(r["name"])}</small></td>'
                f'<td class="y hl {ytd_cls}">{pct(r["ytd"], False)}</td><td>{pct(r["r20"])}</td><td>{pct(r["r5"])}</td>'
                f'<td>{num(r["last"])}</td></tr>')
    return (f'<table><tr><th></th><th>نماد</th><th class="hl">{h.get("ytd","از ۱۴۰۴")} ▲</th><th>{h.get("r20","۲۰ روز")}</th><th>{h.get("r5","۵ روز")}</th><th>قیمت (ریال)</th></tr>'
            + out + "</table>")


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    h = d.get("headers")
    turning = ""
    if "turning" in d:
        t = (table(d["turning"], "ok") if d["turning"] else
             '<div class="box">امروز سهم کم‌بازده‌ای که نشانه‌ی شروع رشد داشته باشد نبود.</div>')
        turning = ('<h2>🌱 کم‌بازده‌هایی که شروع به رشد کرده‌اند</h2><div class="hint">از ۳۰٪ پایین بازار از ۱۴۰۴؛ '
                   '۲۰ روز اخیر بیش از ۵٪ رشد، بالای میانگین ۲۰ و ۵۰ روزه، حجم در حال افزایش</div>' + t)
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:V;src:url({font}/Vazirmatn-Regular.ttf)}}
@font-face{{font-family:V;font-weight:700;src:url({font}/Vazirmatn-Bold.ttf)}}
body{{margin:0;width:760px;background:#0f1722;color:#e8eef6;font-family:V;padding:28px;box-sizing:border-box}}
h1{{margin:0;font-size:28px}}.sub{{color:#9fb0c4;font-size:15px;margin:4px 0 6px}}h2{{font-size:20px;margin:26px 0 4px}}
.hint{{color:#9fb0c4;font-size:13px;margin-bottom:10px}}
table{{width:100%;border-collapse:collapse;font-size:16px;background:#1a2635;border-radius:14px;overflow:hidden}}
td,th{{padding:8px 10px;border-bottom:1px solid #263548;text-align:center}}th{{color:#9fb0c4;font-weight:400;font-size:13px}}
td.s{{text-align:right;font-weight:700;font-size:18px}}td.s small{{display:block;font-weight:400;color:#9fb0c4;font-size:12px}}
td.n{{color:#9fb0c4;width:26px}}th.hl{{color:#ffd166;font-weight:700}}td.hl{{background:#223247}}td.y{{font-weight:700;font-size:18px}}td.y.bad bdi{{color:#ff6b6b}}td.y.ok bdi{{color:#e8eef6}}
.up{{color:#5fe09b}}.dn{{color:#ff6b6b}}.box{{background:#1a2635;border-radius:14px;padding:12px 16px;font-size:15px}}
.foot{{font-size:12.5px;color:#9fb0c4;margin-top:18px;line-height:1.9}}
</style><body><h1>{esc(d.get("title","📉 کم‌بازده‌ترین سهام بورس"))}</h1>
<div class="sub">{esc(d["date"])} — {esc(d.get("since","از ۱ فروردین ۱۴۰۴ تا امروز"))}، بین {num(d["n"])} نماد</div>
<h2>{num(len(d["bottom"]))} سهم با کمترین بازده</h2><div class="hint">مرتب‌شده بر اساس ستون «{esc((d.get("headers") or {}).get("ytd","از ۱۴۰۴"))}» از کمترین بازده به بالاتر. بازده با قیمت تعدیل‌شده (افزایش سرمایه و سود نقدی اثر داده شده)</div>
{table(d["bottom"], "bad", h, True)}
{turning}
<div class="foot">منبع: tsetmc. صرفاً اطلاع‌رسانی است و توصیه‌ی سرمایه‌گذاری نیست.<br>
نمادی که چند روز اخیر بدون معامله بوده (قیمت راکد) ممکن است عدد واقعی بازار را نشان ندهد.</div></body></html>"""


def build_blocks(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    cards = ""
    for i, r in enumerate(d["rows"], 1):
        prem = r["prem"]
        pr = ("هم‌قیمت بازار" if abs(prem) < 0.05 else
              f'قیمت بلوک {pct(abs(prem), False)} {"بالاتر" if prem > 0 else "پایین‌تر"} از بازار')
        line = (f'{num(r["nt"])} معامله عمده در {num(r["days"])} روز، مجموع {num(r["valB"])} میلیارد تومان '
                f'(بزرگ‌ترین {num(r["maxB"])}). {pr}. سهم پایه ({esc(r["base"])}): هفته {pct(r["wk"])}، ماه {pct(r["mo"])}، '
                f'بالای میانگین ۲۰ روزه؛ روند صعودی.')
        cards += (f'<div class="bc"><div class="top"><span class="n">{num(i)}</span><b>{esc(r["sym"])}</b>'
                  f'<small>{esc(r["name"])}</small><span class="v">{num(r["valB"])} <i>میلیارد تومان</i></span></div>'
                  f'<div class="ln">{line}</div></div>')
    if not cards:
        cards = '<div class="box">این هفته سهم در حال رشدی با معامله عمده نبود.</div>'
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:V;src:url({font}/Vazirmatn-Regular.ttf)}}
@font-face{{font-family:V;font-weight:700;src:url({font}/Vazirmatn-Bold.ttf)}}
body{{margin:0;width:760px;background:#0f1722;color:#e8eef6;font-family:V;padding:28px;box-sizing:border-box}}
h1{{margin:0;font-size:28px}}.sub{{color:#9fb0c4;font-size:15px;margin:4px 0 16px}}
.bc{{background:#1a2635;border-radius:14px;padding:12px 16px;margin-bottom:10px;border-right:4px solid #2fbf71}}
.top{{display:flex;align-items:baseline;gap:10px}}.top b{{font-size:21px}}.top small{{color:#9fb0c4;flex:1}}
.n{{color:#9fb0c4}}.v{{font-weight:700;font-size:19px;color:#5fe09b}}.v i{{font-size:12px;color:#9fb0c4;font-style:normal;font-weight:400}}
.ln{{margin-top:6px;font-size:14px;line-height:1.9;color:#cfd9e6}}.up{{color:#5fe09b}}.dn{{color:#ff6b6b}}
.box{{background:#1a2635;border-radius:14px;padding:12px 16px}}.foot{{font-size:12.5px;color:#9fb0c4;margin-top:14px;line-height:1.9}}
</style><body><h1>🏦 معاملات عمده‌ی سهام در حال رشد</h1>
<div class="sub">{esc(d["date"])} — ۵ روز معاملاتی اخیر، نمادهای بازار عمده (۲ و ۴)</div>
{cards}
<div class="foot">«در حال رشد»: سهم پایه در هفته و ماه اخیر مثبت و بالای میانگین ۲۰ روزه است. مبلغ‌ها با قیمت واقعی معاملات بلوک محاسبه شده.<br>
منبع: tsetmc. صرفاً اطلاع‌رسانی است و توصیه‌ی سرمایه‌گذاری نیست.</div></body></html>"""


def main():
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    data = json.loads(os.environ["BOTTOM10_DATA"])
    page_file = out.with_suffix(".html")
    page_file.write_text((build_blocks if "rows" in data else build)(data, font_dir), encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 760, "height": 900}, device_scale_factor=2, java_script_enabled=False)
        pg.goto(page_file.as_uri(), wait_until="load"); pg.wait_for_timeout(800)
        pg.screenshot(path=str(out), full_page=True); b.close()


if __name__ == "__main__":
    main()
