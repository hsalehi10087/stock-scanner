#!/usr/bin/env python3
"""
Iran Bottom 10 — شناسه بد کمترین بازده از ابتدای سال ۱۴۰۴
Fetches YTD return (since Farvardin 1, 1404 = March 21, 2025) for all
listed stocks on tsetmc.com and sends a Telegram report of the worst 10.
Run daily at 20:00 Tehran time (16:30 UTC).
"""

import os
import time
import requests
from datetime import datetime, date
import pytz

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID", "")

TEHRAN_TZ = pytz.timezone("Asia/Tehran")

# Farvardin 1, 1404 = March 21, 2025
YEAR_START = date(2025, 3, 21)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://tsetmc.com/",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}

SKIP_KEYWORDS = ["صندوق", "اوراق", "اختیار", "آتی", "وارانت"]


def tse_date(d: date) -> str:
    return d.strftime("%Y%m%d")


def format_number(n: float) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(int(n))


def fetch_all_instruments() -> list:
    url = "https://cdn.tsetmc.com/api/Instrument/GetInstrumentList"
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()
        instruments = []
        for item in data.get("instrumentList", []):
            if item.get("type") not in (300, 304):
                continue
            name = item.get("lVal30", "").strip()
            symbol = item.get("lVal18AFC", "").strip()
            ins_code = str(item.get("insCode", ""))
            if any(kw in name for kw in SKIP_KEYWORDS):
                continue
            if not ins_code:
                continue
            instruments.append({"insCode": ins_code, "name": name, "symbol": symbol})
        return instruments
    except Exception as e:
        print(f"fetch_all_instruments failed: {e}")
        return []


def fetch_ytd_return(ins_code: str):
    url = (
        f"https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceHistory"
        f"/{ins_code}/0"
    )
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        data = r.json()
        rows = data.get("closingPriceHistory", [])
        if not rows:
            return None

        year_start_int = int(tse_date(YEAR_START))
        rows_sorted = sorted(rows, key=lambda x: x.get("dEven", 0))

        start_price = None
        for row in rows_sorted:
            if row.get("dEven", 0) >= year_start_int and row.get("pClosing", 0) > 0:
                start_price = float(row["pClosing"])
                break

        if start_price is None:
            return None

        latest_row = rows_sorted[-1]
        latest_price = float(latest_row.get("pClosing", 0))
        if latest_price <= 0:
            return None

        return round((latest_price - start_price) / start_price * 100, 2)

    except Exception:
        return None


def fetch_market_watch() -> dict:
    url = "https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch"
    result = {}
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        for item in r.json().get("marketWatch", []):
            sym = item.get("lVal18AFC", "")
            result[sym] = {
                "volume": int(item.get("qtotTran5J", 0)),
                "last_price": float(item.get("pdv", 0)),
            }
    except Exception as e:
        print(f"market watch fetch failed: {e}")
    return result


def build_ytd_data() -> list:
    instruments = fetch_all_instruments()
    if not instruments:
        return []

    print(f"Found {len(instruments)} equity instruments. Fetching YTD returns...")

    watch = fetch_market_watch()

    results = []
    for i, inst in enumerate(instruments):
        if i % 50 == 0:
            print(f"  Progress: {i}/{len(instruments)}")
        ytd = fetch_ytd_return(inst["insCode"])
        if ytd is None:
            continue

        sym = inst["symbol"]
        w = watch.get(sym, {})
        results.append({
            "name":        inst["name"],
            "symbol":      sym,
            "ytd_pct":     ytd,
            "last_price":  w.get("last_price", 0),
            "volume":      w.get("volume", 0),
        })

        time.sleep(0.07)

    results.sort(key=lambda x: x["ytd_pct"])
    return results


def build_message(bottom10: list, total_count: int) -> str:
    now = datetime.now(TEHRAN_TZ)
    date_str = now.strftime("%Y/%m/%d")
    time_str = now.strftime("%H:%M")

    lines = [
        "📉 *بدترین ۱۰ سهام بورس ایران از ابتدای ۱۴۰۴*",
        f"🗓 {date_str}  ⏰ {time_str} (تهران)",
        f"📊 بازه: ۱ فروردین ۱۴۰۴ تا امروز",
        f"🔎 بررسی {total_count:,} نماد",
        "─" * 32,
        "",
    ]

    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]

    for i, s in enumerate(bottom10):
        rank    = medals[i] if i < len(medals) else f"{i+1}."
        pct     = s["ytd_pct"]
        pct_str = f"{pct:+.2f}%"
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
    lines.append("📆 _تهیه‌شده توسط ایجنت هوش‌مند بورسی_")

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


def main():
    print("🚀 Iran Bottom-10 YTD Agent starting...")
    data = build_ytd_data()

    if not data:
        err = (
            "⚡️ گزارش بورس ایران — خطا\n\n"
            "دریافت داده از tsetmc.com امروز ممکن نشد.\n"
            "لطفاً بعداً دوباره تلاش کنید."
        )
        send_telegram(err)
        return

    bottom10 = data[:10]
    msg = build_message(bottom10, len(data))

    print("\n--- PREVIEW ---")
    print(msg)
    print("--- END ---\n")

    send_telegram(msg)
    print("Done.")


if __name__ == "__main__":
    main()
