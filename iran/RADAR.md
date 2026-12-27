# ایجنت «رادار خریداران» (شنبه تا چهارشنبه، کامپیوتر داخل ایران)

دو اجرا: **گزارش پایان روز** (۱۹:۳۷ تهران، دو تصویر) و **هشدار حین بازار** (۱۰:۳۷، آزمایشی، یک تصویر).
فقط تلگرام خصوصی `75439320`، هر کدام یک بار در روز. بدون معامله؛ کپچا حل نشود؛ عددی ساخته نشود؛ فایل‌های دیگر ریپو تغییر نکند.

## قواعد
- جامعه: سهم‌های بورس و فرابورس، بدون حق‌تقدم و صندوق؛ میانه‌ی ارزش معاملات ۲۰ روز ≥ ۱ میلیارد تومان.
- قدرت = سرانه‌ی خرید حقیقی ÷ سرانه‌ی فروش حقیقی. حجم = امروز ÷ میانگین ۳۰ روز.
- ⭐ قدرت ≥۱٫۵، حجم ≥۲، قیمت مثبت، خریدار ≥۵۰. 💪 قدرت ≥۲، خریدار ≥۵۰، ورود پول. 🔥 حجم ≥۲ و افزایش تعداد یا درصد مالکان عمده.
- 🚨 کاهش ≥۱ واحد درصد سهم مالکان عمده‌ی غیرصندوق در ~۲۰ روز؛ تغییر صندوق‌ها و بازارگردان‌ها ستون جداست. 🔻 قدرت ≤۰٫۵.
- بنیاد ✓: رشد فروش >۱۰٪ و رشد سود خالص >۱۵٪ در آخرین صورت مالی کدال (نامشخص = نامشخص).
- روند: قیمت تعدیل‌شده با میانگین ۵۰ و ۲۰۰ روز. «گروه قوی»: میانه‌ی تغییر گروه ≥۱٪ و ≥۶۰٪ نمادها مثبت.
- کارنامه: `data/buyer_radar/history.csv`؛ بازده ۵ و ۲۰ روز نسبت به سهم میانه.

## اجرای پایان روز
1. `git pull --rebase`. تاریخ جلسه‌ی آخر را از `https://cdn.tsetmc.com/api/MarketData/GetMarketOverview/1` (marketActivityDEven) بگیر؛ اگر امروز (میلادی، تهران) نیست، بازار تعطیل بوده → تمام. اگر `data/buyer_radar/last_sent_today.txt` همین تاریخ است → تمام.
2. `python3 tools/radar_agent.py rows` → آرایه‌ی ردیف‌ها.
3. در مرورگر مشترک یک **تب جدا** روی `https://www.tsetmc.com/#radar` باز کن (`browser_run_code_unsafe` → `page.context().newPage()`)، کد `iran/browser/radar_eod.js` را با `p.evaluate` و همان ردیف‌ها اجرا کن، حدود ۳ دقیقه بعد `BP.status` و `BP.out` را بخوان.
4. `BP.out` را عیناً در `data/buyer_radar/today.json` بنویس و `python3 tools/radar_agent.py check data/buyer_radar/today.json`. اگر نخواند دوباره رونویسی کن. اگر `err` (عدد آخر market) بیش از ۳۰ بود، ارسال نکن.
5. کدال: `python3 tools/radar_agent.py plan data/buyer_radar/today.json`. اگر `syms` خالی نبود: تب جدا روی `https://www.codal.ir/`، `window.name` = همان JSON، کد `iran/browser/codal_growth.js` را روی همان تب اجرا کن (هر نماد ~۲۰ ثانیه)، `window.__cdr` را در `/tmp/cdr.json` بنویس و `python3 tools/radar_agent.py codal /tmp/cdr.json`. اگر blocked شد تکرار نکن؛ همان «نامشخص» بماند.
6. `python3 tools/radar_agent.py record data/buyer_radar/today.json`
7. `git add -f data/buyer_radar && git commit && git push`
8. `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-radar-image.yml/dispatches -f ref=main -f 'inputs[kind]=today' -f 'inputs[send]=yes'`؛ نتیجه‌ی run را بررسی کن. اگر موفق بود تاریخ را در `last_sent_today.txt` بنویس و commit/push کن. اگر ناموفق بود دوباره send=yes نزن مگر مطمئن باشی هیچ تصویری نرفته.
9. کارنامه: اگر در `history.csv` سیگنال‌هایی هست که ۲۰ جلسه‌شان گذشته، در خلاصه‌ی پایانی بنویس چند تا از سهم میانه بهتر بودند و میانگین برتری چقدر بود. اگر بعد از دست‌کم ۲۰ جلسه و ۳۰ سیگنال، میانگین برتری ۲۰ روزه منفی یا نزدیک صفر بود، صریح بنویس «رادار هنوز از بازار بهتر نبوده».

## اجرای حین بازار (آزمایشی)
1. مثل بالا؛ اگر جلسه‌ی امروز باز نیست یا `last_sent_intraday.txt` امروز است → تمام.
   اگر اجرا بعد از ۱۲:۳۰ تهران شروع شده (معمولاً یعنی کامپیوتر ایران صبح در دسترس نبوده و اجرا عقب افتاده)، داده نگیر و فقط یک خط با `send-telegram-test.yml` (`inputs[chat_id]=75439320`) بفرست:
   «⚡ هشدار حین بازار امروز اجرا نشد: اجرا ساعت <ساعت شروع> شروع شد که بازار بسته بود. کامپیوتر ایران از حدود ۱۰:۳۰ روشن و برنامه‌ی Claude باز باشد.» روزی یک بار (`last_sent_intraday.txt` را با `late:<تاریخ>` پر کن).
2. `iran/browser/radar_intraday.js` روی تب tsetmc؛ `RI.out` → `data/buyer_radar/intraday.json`؛ `check`.
3. اگر `open` صفر یا `n` صفر بود چیزی نفرست. وگرنه `record data/buyer_radar/intraday.json`، commit/push، و dispatch با `inputs[kind]=intraday`؛ سپس `last_sent_intraday.txt`.

## خطا
اگر کامپیوتر خاموش یا tsetmc در دسترس نبود، یک خط دلیل با `send-telegram-test.yml` (`inputs[chat_id]=75439320`) بفرست. بک‌تست و محدودیت‌ها: این فهرست بررسی است، نه توصیه‌ی خرید.
