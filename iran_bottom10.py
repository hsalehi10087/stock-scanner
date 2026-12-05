#!/usr/bin/env python3
"""
Iran Bottom 10 — بدترین ۱۰ سهام از ابتدای ۱۴۰۴
YTD return since Farvardin 1, 1404 (March 21, 2025).

Data sources (tried in order):
  1. service.tsetmc.com  — TseClient2 protocol (CSV-based, works from outside IR)
  2. cdn.tsetmc.com      — JSON REST API (may be geo-blocked)

Sends a Telegram Markdown report of the worst 10 performers.
Scheduled daily at 20:00 Tehran = 16:30 UTC.
"""

import os
import io
import time
import struct
import zlib
import requests
from datetime import datetime, date
import pytz

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID", "")

TEHRAN_TZ  = pytz.timezone("Asia/Tehran")
YEAR_START = date(2025, 3, 21)          # Farvardin 1, 1404

# ── TSE Client2 endpoint (works from outside Iran) ──────────────────────────
TSE_SVC = "http://service.tsetmc.com/tsev2/data/TseClient2.aspx"

HEADERS_SVC = {
    "User-Agent": "Mozilla/4.0 (compatible; MSIE 6.0; Windows NT 5.1; .NET CLR 2.0.50727)",
    "Referer":    "http://tsetmc.com/",
}

HEADERS_CDN = {
    "User-Agent":      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer":         "https://tsetmc.com/",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}

SKIP_KEYWORDS = ["صندوق", "اوراق", "اختیار", "آتی", "وارانت", "مشارکت"]


# ══════════════════════════════════════════════════════════════════════════════
#  SOURCE 1: TseClient2 (service.tsetmc.com) — CSV-based, no geo-block
# ══════════════════════════════════════════════════════════════════════════════

def _svc_get(t: str, **params) -> bytes:
    """Raw GET to TseClient2 endpoint."""
    p = {"t": t, **params}
    r = requests.get(TSE_SVC, params=p, headers=HEADERS_SVC, timeout=30)
    r.raise_for_status()
    return r.content


def _inflate(data: bytes) -> str:
    """Decompress deflate-compressed response (zlib without header)."""
    try:
        return zlib.decompress(data, -15).decode("utf-8")
    except Exception:
        return data.decode("utf-8", errors="replace")


def fetch_instruments_svc() -> list:
    """
    t=Instrument: returns pipe-delimited instrument list.
    Fields (0-indexed): 0=insCode,1=lVal30,2=lVal18AFC,3=flow,4=lastDate,
                        5=type, ...
    type 300=سهام, 304=حق‌تقدم
    """
    try:
        raw   = _svc_get("Instrument")
        text  = _inflate(raw) if raw[:2] in (b'\x78\x9c', b'\x78\x01', b'\x78\xda') else raw.decode("utf-8")
        insts = []
        for line in text.strip().splitlines():
            parts = line.split(",")
            if len(parts) < 6:
                parts = line.split(";")
            if len(parts) < 6:
                continue
            ins_code = parts[0].strip()
            name     = parts[1].strip() if len(parts) > 1 else ""
            symbol   = parts[2].strip() if len(parts) > 2 else ""
            itype    = int(parts[5].strip()) if len(parts) > 5 and parts[5].strip().isdigit() else 0
            if itype not in (300, 304):
                continue
            if any(kw in name for kw in SKIP_KEYWORDS):
                continue
            if not ins_code:
                continue
            insts.append({"insCode": ins_code, "name": name, "symbol": symbol})
        return insts
    except Exception as e:
        print(f"fetch_instruments_svc failed: {e}")
        return []


def fetch_closing_prices_svc(ins_code: str) -> list:
    """
    t=ClosingPrices&i=<insCode>&dEven=0 returns CSV of closing prices.
    Fields: 0=insCode,1=dEven,2=pClosing,...
    """
    try:
        raw  = _svc_get("ClosingPrices", i=ins_code, dEven=0)
        text = raw.decode("utf-8", errors="replace")
        rows = []
        for line in text.strip().splitlines():
            parts = line.split(",")
            if len(parts) < 3:
                continue
            try:
                rows.append({"dEven": int(parts[1]), "pClosing": float(parts[2])})
            except ValueError:
                continue
        return rows
    except Exception:
        return []


def ytd_from_rows(rows: list):
    """Compute YTD return from a list of {dEven, pClosing} dicts."""
    if not rows:
        return None
    year_start_int = int(YEAR_START.strftime("%Y%m%d"))
    rows_sorted    = sorted(rows, key=lambda x: x["dEven"])
    start_price    = None
    for r in rows_sorted:
        if r["dEven"] >= year_start_int and r["pClosing"] > 0:
            start_price = r["pClosing"]
            break
    if start_price is None:
        return None
    latest = rows_sorted[-1]["pClosing"]
    if latest <= 0:
        return None
    return round((latest - start_price) / start_price * 100, 2)


# ══════════════════════════════════════════════════════════════════════════════
#  SOURCE 2: cdn.tsetmc.com JSON API (fallback — may be geo-blocked)
# ══════════════════════════════════════════════════════════════════════════════

def fetch_instruments_cdn() -> list:
    url = "https://cdn.tsetmc.com/api/Instrument/GetInstrumentList"
    try:
        r    = requests.get(url, headers=HEADERS_CDN, timeout=30)
        r.raise_for_status()
        data = r.json()
        insts = []
        for item in data.get("instrumentList", []):
            if item.get("type") not in (300, 304):
                continue
            name   = item.get("lVal30", "").strip()
            symbol = item.get("lVal18AFC", "").strip()
            code   = str(item.get("insCode", ""))
            if any(kw in name for kw in SKIP_KEYWORDS):
                continue
            if not code:
                continue
            insts.append({"insCode": code, "name": name, "symbol": symbol})
        return insts
    except Exception as e:
        print(f"fetch_instruments_cdn failed: {e}")
        return []


def fetch_closing_cdn(ins_code: str) -> list:
    url = f"https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceHistory/{ins_code}/0"
    try:
        r    = requests.get(url, headers=HEADERS_CDN, timeout=15)
        r.raise_for_status()
        return r.json().get("closingPriceHistory", [])
    except Exception:
        return []


# ══════════════════════════════════════════════════════════════════════════════
#  Market watch (last price + volume)
# ══════════════════════════════════════════════════════════════════════════════

def fetch_market_watch() -> dict:
    url = "https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch"
    result = {}
    try:
        r = requests.get(url, headers=HEADERS_CDN, timeout=20)
        r.raise_for_status()
        for item in r.json().get("marketWatch", []):
            sym = item.get("lVal18AFC", "")
            result[sym] = {
                "volume":     int(item.get("qtotTran5J", 0)),
                "last_price": float(item.get("pdv", 0)),
            }
    except Exception as e:
        print(f"market_watch failed: {e}")
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  Main data-build logic
# ══════════════════════════════════════════════════════════════════════════════

def build_ytd_data() -> list:
    # Try TseClient2 first (no geo-block)
    print("Trying TseClient2 (service.tsetmc.com)...")
    instruments = fetch_instruments_svc()
    use_svc     = len(instruments) > 0

    if not use_svc:
        print("Falling back to cdn.tsetmc.com JSON API...")
        instruments = fetch_instruments_cdn()

    if not instruments:
        print("ERROR: Both data sources failed.")
        return []

    print(f"Found {len(instruments)} equity instruments. Fetching YTD returns...")
    watch = fetch_market_watch()

    results = []
    for i, inst in enumerate(instruments):
        if i % 100 == 0:
            print(f"  Progress: {i}/{len(instruments)}")

        if use_svc:
            rows = fetch_closing_prices_svc(inst["insCode"])
        else:
            rows = fetch_closing_cdn(inst["insCode"])

        ytd = ytd_from_rows(rows)
        if ytd is None:
            continue

        sym = inst["symbol"]
        w   = watch.get(sym, {})
        results.append({
            "name":       inst["name"],
            "symbol":     sym,
            "ytd_pct":    ytd,
            "last_price": w.get("last_price", 0),
            "volume":     w.get("volume", 0),
        })

        time.sleep(0.05)

    results.sort(key=lambda x: x["ytd_pct"])
    return results


# ══════════════════════════════════════════════════════════════════════════════
#  Telegram
# ══════════════════════════════════════════════════════════════════════════════

def format_number(n: float) -> str:
    if n >= 1_000_000_000:
        return f"{n/1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(int(n))


def build_message(bottom10: list, total_count: int) -> str:
    now      = datetime.now(TEHRAN_TZ)
    date_str = now.strftime("%Y/%m/%d")
    time_str = now.strftime("%H:%M")

    lines = [
        "📉 *بدترین ۱۰ سهام بورس ایران از ابتدای ۱۴۰۴*",
        f"🗓 {date_str}  ⏰ {time_str} (تهران)",
        "📊 بازه: ۱ فروردین ۱۴۰۴ تا امروز",
        f"🔎 بررسی {total_count:,} نماد",
        "─" * 32,
        "",
    ]
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]

    for i, s in enumerate(bottom10):
        rank    = medals[i] if i < len(medals) else f"{i+1}."
        pct_str = f"{s['ytd_pct']:+.2f}%"
        last    = f"{s['last_price']:,.0f}" if s["last_price"] else "—"
        vol     = format_number(s["volume"]) if s["volume"] else "—"
        lines.append(
            f"{rank} *{s['name']}* `({s['symbol']})`\n"
            f"   🔻 بازده ۱۴۰۴: `{pct_str}`\n"
            f"   💰 آخرین قیمت: `{last}` ریال  |  📦 حجم: `{vol}`"
        )
        lines.append("")

    lines.append("─" * 32)
    lines.append("⚡ _این گزارش توسط ایجنت هوشمند بورسی تولید و توسط ربات ارسال می‌شود._")
    return "\n".join(lines)


def send_telegram(message: str) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("ERROR: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set.")
        return False
    url     = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id":                  TELEGRAM_CHAT_ID,
        "text":                     message,
        "parse_mode":               "Markdown",
        "disable_web_page_preview": True,
    }
    try:
        r = requests.post(url, json=payload, timeout=15)
        r.raise_for_status()
        if r.json().get("ok"):
            print("✅ Telegram message sent.")
            return True
        print(f"❌ Telegram error: {r.json()}")
        return False
    except Exception as e:
        print(f"❌ Telegram send failed: {e}")
        return False


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("🚀 Iran Bottom-10 YTD Agent starting...")
    data = build_ytd_data()

    if not data:
        send_telegram(
            "⚡️ گزارش بورس ایران — خطا\n\n"
            "دریافت داده از tsetmc.com امروز ممکن نشد.\n"
            "لطفاً بعداً دوباره تلاش کنید."
        )
        return

    bottom10 = data[:10]
    msg = build_message(bottom10, len(data))
    print("\n--- PREVIEW ---\n" + msg + "\n--- END ---\n")
    send_telegram(msg)
    print("Done.")


if __name__ == "__main__":
    main()
