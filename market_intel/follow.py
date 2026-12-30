"""کمک‌های مشترک «فهرست پیگیری»: رتبه‌بندی (سود مثبت + جریان نقدی مثبت اول)، سقف ۱۰ سهم، و برچسب رژیم بازار.

مبنا: آمار data/gainers_forward — فقط گروهی که هم سود خالص و هم جریان نقدی عملیاتی مثبت دارد میانه‌ی بازده مثبت داشت.
"""
import sys

TOP_N = 10
BENCH = {'us': ('SPY', 'S&P 500'), 'jp': ('^N225', 'نیکی ۲۲۵'), 'cn': ('000300.SS', 'CSI 300'),
         'tw': ('^TWII', 'تایوان (TAIEX)'), 'in': ('^NSEI', 'نیفتی ۵۰'), 'kr': ('^KS11', 'کوسپی')}
NOTE = 'ℹ️ این فهرست پیگیری است، نه توصیه‌ی خرید.'


def has_cp(r):
    f = r.get('qs_flags') or {}
    if isinstance(f, str):
        try:
            import ast
            f = ast.literal_eval(f)
        except Exception:
            f = {}
    return f.get('cash') is True and f.get('profit') is True


def prioritize(rows, n=TOP_N, key2='ni_growth'):
    """اول سهم‌های دارای سود+جریان نقدی مثبت، بعد امتیاز کیفیت، بعد رشد (سود یا قیمت)."""
    return sorted(rows, key=lambda r: (not has_cp(r), -(r.get('qs') or 0), -float(r.get(key2) or r.get('chg') or 0)))[:n]


def regime_line(market):
    """یک خط: شاخص بازار بالا/پایین میانگین ۵۰ روزه. در صورت خطای دریافت داده خط خالی برمی‌گردد."""
    try:
        import yfinance as yf
        sym, name = BENCH[market]
        c = yf.download(sym, period='6mo', interval='1d', progress=False, auto_adjust=False)['Close'].squeeze().dropna()
        if len(c) < 55:
            return ''
        last, sma = float(c.iloc[-1]), float(c.rolling(50).mean().iloc[-1])
        if last > sma:
            return f'🟢 شاخص {name} بالای میانگین ۵۰ روزه است.'
        return f'🔴 شاخص {name} زیر میانگین ۵۰ روزه است؛ در این شرایط احتیاط بیشتر.'
    except Exception as e:
        print(f'⚠️ regime_line[{market}]: {e}', file=sys.stderr)
        return ''
