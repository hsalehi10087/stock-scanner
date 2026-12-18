"""Render the daily Codal summary image from JSON in the CODAL_DATA env var.

Usage: python tools/codal_image.py <font_dir> <out.png>

JSON schema (numbers are integer percents; use null when a value was not read):
{
  "date": "۱۴۰۵/۰۹/۱۴",
  "summary": "۷۶ صورت مالی، ۲۳ سهم با رشد سود خالص بالای ۴۰٪",
  "top":  [{"symbol","name","profit","sales","margin_prev","margin_cur","caution"}],  // 0..3
  "rows": [{"symbol","profit","sales","flag"}],   // flag: g | w | y | q
  "subs": ["line", ...],
  "notes": ["line", ...]                          // optional
}
"""
import html
import json
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))
import report_fonts  # noqa: E402

FA = str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫")
FLAGS = {"g", "w", "y", "q"}


def esc(s):
    return html.escape(str(s))


def num(v):
    return f"{int(round(v)):,}".translate(FA)


def pct(v):
    if v is None:
        return "؟"
    return f'<bdi dir="ltr">{"+" if v >= 0 else "−"}{num(abs(v))}٪</bdi>'


def margin(a, b):
    if a is None or b is None:
        return "؟"
    f = lambda v: ("−" if v < 0 else "") + num(abs(v))
    return f"{f(a)} ← {f(b)}٪"


def build(d, font_dir):
    font = pathlib.Path(font_dir).resolve().as_uri()
    fonts = report_fonts.ensure()
    faces = "" if fonts is None else (
        f"@font-face{{font-family:BN;src:url({(fonts / 'Nazanin.regular.ttf').as_uri()})}}"
        f"@font-face{{font-family:BT;font-weight:700;src:url({(fonts / 'Titr.bold.ttf').as_uri()})}}"
        "body,.box,table{font-family:BN,V}h1,h2,h3,th,.rk{font-family:BT,V;font-weight:700}"
        "body{zoom:1}.sub,.kv,table,.box{font-size:18px}.card small,.warn,.leg,.foot{font-size:15px}"
    )
    cards = "".join(
        f'<div class="card"><div class="rk">{num(i)}</div><h3>{esc(t["symbol"])}</h3>'
        f'<small>{esc(t.get("name", ""))}</small>'
        f'<div class="kv"><span>سود</span><b>{pct(t.get("profit"))}</b></div>'
        f'<div class="kv"><span>فروش</span><b>{pct(t.get("sales"))}</b></div>'
        f'<div class="kv"><span>حاشیه</span><b>{margin(t.get("margin_prev"), t.get("margin_cur"))}</b></div>'
        f'<div class="warn">احتیاط: {esc(t.get("caution", ""))}</div></div>'
        for i, t in enumerate(d.get("top", [])[:3], 1)
    )
    top = f'<div class="cards">{cards}</div>' if cards else '<div class="box">امروز سهم قابل‌توصیه‌ای نبود.</div>'
    rows = "".join(
        f'<tr><td><i class="{r["flag"] if r.get("flag") in FLAGS else "q"}"></i>{esc(r["symbol"])}</td>'
        f'<td class="p">{pct(r.get("profit"))}</td><td>{pct(r.get("sales"))}</td></tr>'
        for r in d.get("rows", [])
    )
    table = (
        f'<table><tr><th>نماد</th><th>رشد سود</th><th>رشد فروش/درآمد</th></tr>{rows}</table>'
        '<div class="leg"><i class="g"></i>سود و فروش و حاشیه بهتر<br>'
        '<i class="w"></i>با احتیاط: سود غیرعملیاتی یا غیرتکراری، پایه‌ی کوچک یا افت فروش/حاشیه<br>'
        '<i class="y"></i>رشد سود و فروش، بدون بهبود حاشیه &nbsp;&nbsp; <i class="q"></i>فروش خوانده نشد</div>'
        if rows else '<div class="box">امروز سهمی با رشد سود بیش از ۴۰٪ پیدا نشد.</div>'
    )

    def box(title, lines):
        if not lines:
            return ""
        return f'<h2>{title}</h2><div class="box">{"<br>".join(esc(x) for x in lines)}</div>'

    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><style>
@font-face{{font-family:V;src:url({font}/Vazirmatn-Regular.ttf)}}
@font-face{{font-family:V;font-weight:700;src:url({font}/Vazirmatn-Bold.ttf)}}
body{{margin:0;width:720px;background:#0f1722;color:#e8eef6;font-family:V;padding:28px;box-sizing:border-box}}
h1{{margin:0;font-size:28px}} .sub{{color:#9fb0c4;font-size:15px;margin:2px 0 18px}} h2{{font-size:19px;margin:22px 0 10px}}
.cards{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}}.card{{background:#1a2635;border-radius:14px;padding:12px;border-top:4px solid #2fbf71}}
.card h3{{margin:0;font-size:22px}}.card small{{color:#9fb0c4}}.rk{{float:left;color:#2fbf71;font-weight:700;font-size:22px}}
.kv{{display:flex;justify-content:space-between;font-size:15px;margin-top:4px}}.kv span{{color:#9fb0c4}}.warn{{font-size:12px;color:#f0c35a;margin-top:8px}}
table{{width:100%;border-collapse:collapse;font-size:15px;background:#1a2635;border-radius:14px;overflow:hidden}}td,th{{padding:5px 14px;border-bottom:1px solid #263548;text-align:right}}th{{color:#9fb0c4;font-weight:400}}.p{{font-weight:700;color:#5fe09b}}
i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-left:8px}}.g{{background:#2fbf71}}.w{{background:#f0a93a}}.y{{background:#5aa9f0}}.q{{background:#8795a8}}
.leg{{font-size:12.5px;color:#9fb0c4;margin-top:8px;line-height:2}}.box{{background:#1a2635;border-radius:14px;padding:10px 16px;font-size:14.5px;line-height:2}}.foot{{font-size:12.5px;color:#9fb0c4;margin-top:16px;line-height:1.9}}
{faces}
</style><body><h1>📑 خلاصه‌ی گزارش کدال</h1><div class="sub">{esc(d["date"])} — {esc(d.get("summary", ""))}</div>
<h2>سه سهم برتر امروز</h2>{top}
<h2>سهم‌های رشد سود بالای ۴۰٪</h2>{table}
{box("اثر مهم زیرمجموعه‌ها (سود تابعه ÷ سود مادر؛ حد بالا)", d.get("subs"))}
{box("نکته‌ها", d.get("notes"))}
<div class="foot">P/E، روند قیمت و بدهی بررسی نشده است.<br>منبع: کدال. صرفاً اطلاع‌رسانی است و توصیه‌ی سرمایه‌گذاری نیست.</div></body></html>"""


def main():
    font_dir, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
    data = json.loads(os.environ["CODAL_DATA"])
    page_file = out.with_suffix(".html")
    page_file.write_text(build(data, font_dir), encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 720, "height": 900}, device_scale_factor=2,
                                java_script_enabled=False)
        page.goto(page_file.as_uri(), wait_until="load")
        page.wait_for_timeout(800)
        page.screenshot(path=str(out), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
