# ایجنت «احتمال رشد تکنیکال و بنیادی — بورس ایران»

هر روز (پس از بسته‌شدن بازار) روی کامپیوتر ایران اجرا می‌شود، چون tsetmc و کدال از سرور ابری باز نمی‌شوند.
داده فقط واقعی است؛ هیچ عددی ساخته نمی‌شود. همه‌ی تاریخ‌های گزارش‌ها شمسی نوشته می‌شود (iran_agent.py خودش تبدیل می‌کند). کپچا را هرگز حل نکن. به چت 75439320 و فقط روزی یک گزارش بفرست.

## قاعده
1. **تکنیکال** (tsetmc، قیمت تعدیل‌شده): شکست با حجم / روند صعودی منظم / فشردگی نزدیک سقف / برگشت به میانگین ۵۰، و الگوهای نموداری بلندمدت
   (کف دوقلو، سرووشانه معکوس، فنجان‌ودسته، مثلث صعودی، شکست سقف ۵۲ هفته). نقدشوندگی: میانه‌ی ارزش معاملات ۲۰ روز ≥ ۵ میلیارد ریال.
2. **P/E** (tsetmc): P/E پیش‌بینی (قیمت ÷ EPS پیش‌بینی‌شده) ≤ P/E گروه.
3. **رشد کدال**: رشد فروش > ۱۰٪ و رشد سود خالص > ۱۵٪ نسبت به دوره‌ی مشابه سال قبل، از آخرین صورت مالی؛ سود باید با «درصد تغییر» خود کدال بخواند.
   اگر داده‌ی کدال نیامد → «ناقص»، سیگنال نمی‌شود.

## مراحل (ابزارهای Playwright کامپیوتر ایران؛ ریپو را clone کن)
1. `git pull`. مرورگر: `browser_navigate https://www.tsetmc.com/` (اگر باز نشد: v2rayN باید `domain:tsetmc.com` را مستقیم کند).
2. `browser_evaluate` با محتوای `iran/browser/screen_stage1.js` ← حدود ۱ دقیقه؛ با `browser_run_code_unsafe` ( `await new Promise(r=>setTimeout(r,40000)); return page.evaluate(()=>({s:IR.status,done:IR.done,total:IR.total}))` ) صبر کن تا `s == "tech_done"`.
3. `browser_evaluate` با `iran/browser/screen_stage2.js` را اجرا کن؛ بعدش این را بزن تا نتیجه‌ی فشرده بیاید و در `window.name` هم بماند:
   ```js
   () => { const ok = IR.final; const d = IR.tech.map(x=>x.date).sort();
     const res = {meta:{all:IR.all,total:IR.total,liquid:IR.liquid,tech:IR.tech.length,date:d[d.length-1]},
       final: ok.map(x=>({code:x.code,sym:x.sym,name:x.name,last:x.last,st:x.st,cp:x.cp,cps:x.cps,rank:x.rank,fpe:x.fpe,spe:x.spe,sector:x.sector,date:x.date}))};
     window.name = JSON.stringify({syms: ok.map(x=>x.sym), res}); return res; }
   ```
   نتیجه را در `/tmp/results.json` ذخیره کن.
4. `python3 iran/iran_agent.py plan /tmp/results.json` ← `{"syms":[...]}` نمادهایی که رشد کدالشان باید گرفته شود (کش ۳۰ روزه).
5. اگر `syms` خالی نیست: `browser_navigate https://www.codal.ir/` ، `window.name = JSON.stringify({syms})` ، سپس `browser_run_code_unsafe` با `iran/browser/codal_growth.js`.
   این اسکریپت آهسته است (حدود ۲۰ ثانیه برای هر نماد). با فراخوانی‌های کوتاه (حداکثر ۴۰ ثانیه) `window.__cdr` را بخوان تا `status` برابر `done` یا `blocked` شود.
   با اولین ۴۲۹ خودش متوقف می‌شود (`blocked`)؛ **حلقه نزن**، آنچه هست را نگه دار؛ فردا ادامه می‌دهد. نتیجه (`window.__cdr`) را در `/tmp/codal.json` ذخیره کن.
6. دوباره `browser_navigate https://www.tsetmc.com/` و `iran/browser/track.js` را اجرا کن، با `__ROWS__` = ردیف‌های `data/iran_growth/history.csv`
   به شکل `[{ticker,date,insCode}]` (insCode را به‌صورت رشته بگذار). خروجی را در `/tmp/track.json` ذخیره کن.
   track.js شاخص کل را هم می‌خواند و برای هر سیگنال «برتری از شاخص» و بازده ۵/۲۰/۶۰ جلسه را می‌دهد. سیگنال بعد از ۶۰ جلسه «بسته» حساب می‌شود.
   اگر ردیف `__bench__` با err آمد، یعنی شاخص خوانده نشد؛ گزارش بدون برتری از شاخص می‌رود و چیزی حدس زده نمی‌شود.
6b. **رژیم بازار** (همان صفحه‌ی tsetmc): `browser_evaluate` با `iran/browser/regime_today.js` (۱ تا ۲ دقیقه) ← JSON فشرده را عیناً در `/tmp/regime.json` ذخیره کن.
   روش برنده‌ی بک‌تست: اجماع K-Means و چینش میانگین‌ها (مستندات و نتایج: `iran/REGIME.md`). اگر خطا داد، مرحله ۷ را بدون `regime.json` اجرا کن (گزارش بدون بخش رژیم می‌رود).
7. `python3 iran/iran_agent.py merge /tmp/results.json /tmp/codal.json /tmp/track.json /tmp/regime.json`
   ← کش کدال، تاریخچه، `track.json` و `today_message.txt` را در `data/iran_growth/` می‌نویسد و پیام را چاپ می‌کند.
8. `git add -f data/iran_growth && git commit && git pull --rebase && git push`.
9. تلگرام (فقط 75439320): `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-telegram-test.yml/dispatches -f ref=main -f 'inputs[chat_id]=75439320' -f "inputs[text]=<متن>"`
   (اگر متن از ۳۸۰۰ نویسه بیشتر بود، در دو پیام، تقسیم در مرز خط). پیام را همان‌طور که `today_message.txt` ساخته بفرست و چیزی به آن اضافه نکن.
   اگر کامپیوتر/کدال/tsetmc در دسترس نبود، یک پیام یک‌خطی دلیل را بفرست و عدد نساز.

## موقعیت های آپشن ایران (پیام جدا، هر روز بعد از گزارش بالا)
10. روی همان صفحه‌ی `https://www.tsetmc.com/`، `browser_evaluate` با محتوای `iran/browser/options_screen.js` (حدود ۲۰ ثانیه). خروجی یک رشته‌ی JSON فشرده است؛
    آن را عیناً در `/tmp/options.json` ذخیره کن (فقط کپی؛ هیچ عددی را دستی عوض نکن و بعد از ذخیره با خروجی مرورگر تطبیق بده).
11. `python3 iran/iran_agent.py options /tmp/options.json <تاریخ جلسه YYYYMMDD از GetMarketOverview>` (آرگومان دوم اختیاری است؛ اگر بدهی خط تاریخ خودش درست می‌شود و جابه‌جایی دستی لازم نیست؛ پیشنهادها در `options_history.csv` ثبت می‌شوند) ← `data/iran_growth/options_message.txt` و `options_today.json` را می‌نویسد و پیام را چاپ می‌کند.
    `git add -f data/iran_growth && git commit && git pull --rebase && git push`.
12. `options_message.txt` را همان‌طور که هست، در یک پیام جدا (بعد از پیام‌های گزارش رشد) با همان گردش‌کار تلگرام به 75439320 بفرست؛ چیزی اضافه نکن.
    اگر خروجی مرورگر `error` داشت یا tsetmc باز نشد، پیام آپشن را نفرست و فقط در خلاصه‌ی پایانی بنویس چرا. قاعده: نقدشوندگی (≥۳۰ معامله، ≥۵ میلیارد ریال،
    فاصله‌ی خرید و فروش ≤۸٪، ≥۱۴ روز تا سررسید)، کال فقط روی پایه‌ی بالای میانگین ۵۰ روزه و پوت فقط روی پایه‌ی زیر آن، مرتب بر اساس نوسان ضمنی ÷ نوسان واقعی ۳۰ روزه (حداکثر ۲ برابر).


## کاورد کال ایران (تصویر جدا، هر روز بعد از تصویر آپشن)
13. روی `https://www.tsetmc.com/`، `browser_evaluate` با محتوای `iran/browser/covered_call_screen.js` (حدود ۱۰ ثانیه). خروجی یک رشته‌ی JSON است؛
    آن را عیناً در `data/iran_growth/covered_today.json` ذخیره کن (فقط کپی، بدون تغییر عدد). اگر `error` داشت، تصویر نفرست و دلیل را بنویس.
14. `git add -f data/iran_growth/covered_today.json && git commit && git pull --rebase && git push`، سپس:
    `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-covered-call-image.yml/dispatches -f ref=main -f 'inputs[send]=yes'`
    (تصویر را `tools/covered_call_image.py` با B Titr و B Nazanin می‌سازد؛ روزی فقط یک تصویر به 75439320.)
    قاعده: کال نقدشونده (≥۳۰ معامله، ≥۵ میلیارد ریال، فاصله‌ی خرید و فروش ≤۸٪، ≥۱۴ روز تا سررسید)؛ پریمیوم = بهترین قیمت خرید کال؛
    بازده «اگر سهم ثابت بماند» = (پریمیوم − ارزش ذاتی) ÷ قیمت سهم؛ فقط مواردی که از نرخ بدون ریسک ضمنی بازار بیشترند.

## استراتژی‌های آپشن ایران (تصویر جدا، هر روز بعد از تصویر کاورد کال)
15. روی `https://www.tsetmc.com/`، `browser_evaluate` با محتوای `iran/browser/strategies_screen.js` (حدود ۱۰ ثانیه). خروجی JSON را عیناً (بدون تغییر عدد)
    در `data/iran_growth/strategies_today.json` ذخیره کن. اگر `error` داشت، تصویر نفرست و دلیل را بنویس.
16. `git add -f data/iran_growth/strategies_today.json && git commit && git pull --rebase && git push`، سپس:
    `gh api -X POST repos/hsalehi10087/stock-scanner/actions/workflows/send-strategies-image.yml/dispatches -f ref=main -f 'inputs[send]=yes'`
    (تصویر را `tools/strategies_image.py` می‌سازد؛ روزی فقط یک تصویر به 75439320.)
    شامل: پوت محافظ، کالر، اسپرد کال صعودی، اسپرد پوت نزولی، استرادل/استرنگل (خرید)، اسپرد تقویمی، آربیتراژ برابری (کانورژن).
    خرید با قیمت فروشنده، فروش با قیمت خریدار؛ کارمزد و مالیات حساب نمی‌شود؛ آربیتراژ فقط اگر از نرخ بدون ریسک ضمنی بیشتر باشد.
