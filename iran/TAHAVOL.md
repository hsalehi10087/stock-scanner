# ایجنت «تحول بنیادی» (روزانه)

سهم‌های بورس و فرابورس که در تازه‌ترین صورت مالی کدال «تحول بنیادی» داشته‌اند، به صورت **یک تصویر** در تلگرام (فقط چت 75439320، روزی یک بار).
فقط داده‌ی واقعی؛ هیچ عددی را دستی نساز یا عوض نکن. تاریخ‌ها شمسی. فونت تصویر: B Titr و B Nazanin. کپچا را هرگز حل نکن.

## قاعده (مقایسه با دوره‌ی مشابه سال قبل؛ در `iran/tahavol.py`)
سود خالص و سود عملیاتی مثبت، دست‌کم ۶۰٪ سود از عملیات، و یکی از این‌ها:
- از زیان به سود، با رشد فروش ≥ ۳۰٪
- رشد سود خالص ≥ ۱۰۰٪، فروش ≥ ۶۰٪ و سود عملیاتی ≥ ۱۰۰٪
- بهتر شدن حاشیه‌ی سود عملیاتی ≥ ۱۰ واحد، با رشد فروش ≥ ۴۰٪ و سود ≥ ۸۰٪

## مراحل (ابزارهای Playwright کامپیوتر ایران)
1. `git pull`. `python3 iran/tahavol.py request` ← محتوای `data/tahavol/request.json`.
2. `browser_navigate https://www.codal.ir/` ، با `browser_evaluate` مقدار `window.name` را برابر متن JSON همان فایل بگذار،
   سپس محتوای `iran/browser/tahavol_codal.js` را عیناً با `browser_run_code_unsafe` اجرا کن (فوراً `started` برمی‌گرداند).
3. با فراخوانی‌های حداکثر ۱۱۰ ثانیه‌ای `window.__th` را بخوان تا `status` برابر `done` یا `blocked` شود (۶۰ گزارش حدود ۱۵ دقیقه).
   با اولین ۴۲۹ خودش می‌ایستد؛ **دوباره اجرا نکن**، فردا ادامه می‌دهد.
   خطای سرور کدال (۵۰۰) دیگر کل کار را نمی‌ایستاند: آن گزارش یک بار دیگر خوانده می‌شود و اگر باز خطا داد برای فردا می‌ماند (بعد از ۳ خطای سرور می‌ایستد).
   پنجشنبه و جمعه سهمیه ۱۵۰ گزارش است (به‌جای ۶۰) تا گزارش‌های عقب‌مانده جبران شود.
4. کل `window.__th` را عیناً در `/tmp/codal.json` ذخیره کن. بعد از ذخیره، تعداد ردیف‌ها و جمع `rev_cur, rev_prev, op_cur, op_prev, np_cur, np_prev`
   را در مرورگر و در فایل حساب کن؛ باید دقیقاً یکی باشند.
5. `python3 iran/tahavol.py eval /tmp/codal.json` ← فهرست نمادهای منتخب.
6. `browser_navigate https://www.tsetmc.com/` و `iran/browser/tahavol_price.js` را (با گذاشتن فهرست به جای `__SYMS__`) اجرا کن ← `/tmp/price.json`.
7. `python3 iran/tahavol.py report /tmp/price.json` ← `data/tahavol/today.json` و `caption.txt`.
8. `git add -f data/tahavol && git commit && git pull --rebase && git push`.
9. ارسال تصویر: `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-tahavol-image.yml/dispatches -f ref=main -f 'inputs[send]=yes'`
   و بررسی کن اجرا موفق شده باشد.

اگر کامپیوتر/کدال در دسترس نبود: یک پیام یک‌خطی دلیل با `send-telegram-test.yml` (inputs[chat_id]=75439320) بفرست و عدد ننویس.

## گزارش هفتگی عملکرد (جمعه‌ها)
دفتر سیگنال‌ها `data/tahavol/signals.json` است (هر نماد فقط یک بار، با تاریخ اولین سیگنال؛ `python3 iran/tahavol.py report` خودش سیگنال تازه را می‌افزاید).
1. `git pull`. `iran/browser/tahavol_weekly_price.js` را با `browser_navigate https://www.tsetmc.com/` و `browser_evaluate` اجرا کن؛ `__SIGS__` = `[{"sym":نماد,"d":d}, ...]` از `signals.json`. خروجی ← `/tmp/wprice.json` (عیناً؛ نماد جاافتاده را حدس نزن).
2. `python3 iran/tahavol.py weekly /tmp/wprice.json` ← `data/tahavol/weekly.json` و `weekly_caption.txt`.
3. `git add -f data/tahavol && git commit && git pull --rebase && git push`.
4. ارسال: `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-tahavol-weekly.yml/dispatches -f ref=main -f 'inputs[send]=yes'` و بررسی موفق بودن اجرا. فقط به چت 75439320.
قیمت ورود = آخرین پایانی پیش از سیگنال؛ بازده تعدیل‌شده؛ بدون کارمزد. اگر هنوز بازار بازنشده بازده صفر است و تصویر همین را می‌نویسد.
