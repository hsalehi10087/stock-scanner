// پیگیری سیگنال‌های قبلی از روز سیگنال تا آخرین جلسه (قیمت تعدیل‌شده‌ی tsetmc)، و مقایسه با شاخص کل در همان بازه.
// استفاده: متن __ROWS__ را با آرایه‌ی JSON سطرهای history.csv (فیلدهای ticker, date, insCode) عوض کن و با browser_evaluate اجرا کن.
// خروجی هر سیگنال: ret_pct (تا امروز)، max/min، sessions (جلسه‌ها از روز سیگنال)،
//   r5/r20/r60 (بازده بعد از ۵، ۲۰ و ۶۰ جلسه؛ اگر هنوز نرسیده null)، همین‌ها برای شاخص کل (b_ret, b5…) و برتری از شاخص (x_ret, x5… = سهم − شاخص).
// اگر داده‌ی شاخص نیامد، فیلدهای شاخص null می‌مانند و یک ردیف '__bench__' با err اضافه می‌شود (هیچ عددی ساخته نمی‌شود).
async () => {
  const rows = __ROWS__;
  const HORIZ = [5, 20, 60];
  const adjust = (rowsIn) => {
    const a = rowsIn.filter(x => x.zTotTran > 0 || x.pClosing > 0).slice().reverse();
    const raw = a.map(x => x.pClosing), dates = a.map(x => String(x.dEven));
    const adj = raw.slice(); let factor = 1;
    for (let i = a.length - 1; i >= 1; i--) {
      const py = a[i].priceYesterday, pc = raw[i - 1];
      if (pc > 0 && py > 0 && Math.abs(py / pc - 1) > 0.005) factor *= py / pc;
      adj[i - 1] = raw[i - 1] * factor;
    }
    return {adj, dates};
  };
  // شاخص کل (TEDPIX)
  let bench = null, benchErr = null;
  try {
    const j = await (await fetch('https://cdn.tsetmc.com/api/Index/GetIndexB2History/32097828799138957')).json();
    const list = (j.indexB2 || j.indexHistory || []).map(x => [String(x.dEven), +(x.xNivInuClMresIbs ?? x.xNivInuCl ?? NaN)])
      .filter(x => x[0].length === 8 && x[1] > 0).sort((a, b) => a[0].localeCompare(b[0]));
    if (list.length > 20) bench = list; else benchErr = 'empty';
  } catch (e) { benchErr = String(e).slice(0, 80); }
  const bAt = (d) => { // آخرین مقدار شاخص در روز d یا پیش از آن
    if (!bench) return null; let v = null;
    for (const [k, x] of bench) { if (k <= d) v = x; else break; }
    return v;
  };
  const pctOf = (a, b) => (a > 0 && b > 0) ? +((b / a - 1) * 100).toFixed(1) : null;
  const diff = (a, b) => (a != null && b != null) ? +(a - b).toFixed(1) : null;
  const out = [];
  for (const r of rows) {
    try {
      const j = await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${r.insCode}/520`)).json();
      const {adj, dates} = adjust(j.closingPriceDaily || []);
      const d0 = r.date.replace(/-/g, '');
      const i0 = dates.findIndex(d => d >= d0);
      if (i0 < 0 || i0 >= adj.length - 1) { out.push({ticker: r.ticker, date: r.date, ret_pct: null}); continue; }
      const base = adj[i0], last = adj.length - 1;
      const seg = adj.slice(i0);
      const o = {ticker: r.ticker, date: r.date, ret_pct: pctOf(base, adj[last]),
                 max_pct: pctOf(base, Math.max(...seg)), min_pct: pctOf(base, Math.min(...seg)),
                 last_date: dates[last], sessions: last - i0};
      const b0 = bAt(dates[i0]);
      o.b_ret = pctOf(b0, bAt(dates[last]));
      o.x_ret = diff(o.ret_pct, o.b_ret);
      for (const h of HORIZ) {
        const k = i0 + h;
        o['r' + h] = k <= last ? pctOf(base, adj[k]) : null;
        o['b' + h] = k <= last ? pctOf(b0, bAt(dates[k])) : null;
        o['x' + h] = diff(o['r' + h], o['b' + h]);
      }
      out.push(o);
    } catch (e) { out.push({ticker: r.ticker, date: r.date, ret_pct: null, err: String(e).slice(0, 80)}); }
  }
  if (benchErr) out.push({ticker: '__bench__', date: '', ret_pct: null, err: 'شاخص: ' + benchErr});
  return out;
}
