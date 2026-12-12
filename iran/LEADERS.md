# ایجنت «لیدر گروه‌ها»

هر روز معاملاتی (شنبه تا چهارشنبه) ساعت ۱۹:۳۰ تهران، روی کامپیوتر ایران. داده فقط از tsetmc واقعی؛ هیچ عددی ساخته یا دستی عوض نمی‌شود.
روزی فقط یک تصویر، فقط به چت 75439320. تاریخ شمسی، فونت B Titr و B Nazanin.

## مراحل
1. `git pull --rebase`. ابزارهای Playwright کامپیوتر ایران (`mcp__remote-devices__plugin_…_playwright__*`).
   مرورگر با ایجنت‌های دیگر مشترک است؛ **تب جدا** باز کن: `browser_run_code_unsafe` با
   `async (page) => { const p = await page.context().newPage(); await p.goto('https://www.tsetmc.com/#leaders', {waitUntil:'commit'}); }`
2. محتوای `iran/browser/leaders.js` را داخل همان تب اجرا کن: `p.evaluate(<تابع فایل>)` (p = تبی که URL آن `#leaders` دارد). بلافاصله `started` برمی‌گردد.
3. با فراخوانی‌های حداکثر ۱۰۰ ثانیه `window.LD` را بخوان تا `status` برابر `done` شود (معمولاً ۱ تا ۲ دقیقه).
4. `LD.out` را **عیناً** در `data/leaders/today.json` بنویس.
5. `python3 -c "import json,sys;sys.path.insert(0,'tools');from leaders_image import total;d=json.load(open('data/leaders/today.json'));assert abs(total(d)-d['check'])<=0.2,(total(d),d['check'])"`
   اگر خطا داد، رونویسی اشتباه است؛ دوباره بنویس.
6. اگر `date` در JSON تاریخ امروز نیست (تعطیلی) → چیزی نفرست. اگر `data/leaders/last_sent.txt` برابر همین date است → دوباره نفرست.
   اگر `market[3]` (نمادهای خوانده‌نشده) بیشتر از ۳۰ بود، یک بار دیگر اسکن کن.
7. date را در `data/leaders/last_sent.txt` بنویس، `git add -f data/leaders && git commit && git pull --rebase && git push`.
8. `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-leaders-image.yml/dispatches -f ref=main -f 'inputs[send]=yes'`
   و وضعیت run را تا پایان چک کن؛ اگر شکست خورد لاگ را بخوان و دوباره تلاش کن.
9. تبت را ببند. اگر کامپیوتر خاموش بود یا tsetmc باز نشد، فقط یک پیام یک‌خطی دلیل به همان چت بفرست (send-telegram-test.yml با inputs[chat_id]=75439320) و عدد ننویس.

## قاعده‌ها
- گروه = کد صنعت tsetmc؛ نمادها: بورس و فرابورس، بدون حق تقدم، صندوق و نمادهای عددی‌دار؛ میانه‌ی ارزش معاملات روزانه ≥ ۵۰۰ میلیون تومان؛ گروه دست‌کم ۴ نماد.
- در حرکت: دست‌کم یک صف خرید، ۶۰٪ نمادها مثبت، میانه‌ی تغییر ≥ ۱٪. «تازه»: روز اول یا دوم؛ «ادامه»: روز سوم به بعد.
- لیدر: سهم در صف با بیشترین روز پیاپی در سقف؛ تساوی → زودترین ساعت امروز → بزرگ‌ترین صف.
- آماده‌ی حرکت: دیروز حرکت نداشته، قدرت خریدار حقیقی ≥ ۱٫۲، پول حقیقی مثبت، ارزش معاملات ≥ ۱٫۱ برابر معمول.
