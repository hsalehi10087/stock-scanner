// نمادهای عددی‌دار (شیران2، شیران3، ...) که در ۵ روز معاملاتی اخیر در حال رشد بوده‌اند و معاملات سنگین (عمده) داشته‌اند.
// روز عمده = ارزش معاملات روز ≥ ۵ میلیارد ریال و میانگین هر معامله آن روز ≥ ۵ میلیارد ریال (معاملات پرتعدادِ ریز حذف می‌شوند). بدون تفکیک تک‌تک معاملات (API ریز معاملات در دسترس نبود).
// روی https://www.tsetmc.com/ اجرا شود (~۱ دقیقه). خروجی JSON فشرده.
async () => {
 const HEAVY=5e9,AVG=5e9; // روز عمده: ارزش روز ≥ ۵ میلیارد ریال و میانگین هر معامله ≥ ۵ میلیارد ریال (۵۰۰ میلیون تومان)
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch;
 const stocks=mw.filter(x=>/^IRO[1-9]/.test(x.insID||'')&&/[0-9]$/.test((x.lva||'').trim())&&!/ح$/.test(x.lva||''));
 const R=[];let idx=0;
 const worker=async()=>{while(idx<stocks.length){const s=stocks[idx++];try{
  const j=await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${s.insCode}/60`)).json();
  const a=(j.closingPriceDaily||[]).filter(x=>x.zTotTran>0||x.pClosing>0).reverse();
  const n=a.length;if(n<30)continue;
  const raw=a.map(x=>x.pClosing),f=new Array(n).fill(1);let fac=1;
  for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[i-1]=fac;}
  const c=raw.map((x,i)=>x*f[i]);const L=n-1;
  const wk=a.slice(-5);const maxD=wk[wk.length-1].dEven;
  const days=wk.map(x=>({d:x.dEven,n:x.zTotTran,v:x.pClosing*x.qTotTran5J,q:x.qTotTran5J})).filter(x=>x.n>0);
  const total=days.reduce((p,q)=>p+q.v,0);
  const heavy=days.filter(x=>x.v>=HEAVY&&x.v/x.n>=AVG);
  if(!heavy.length)continue;
  const big=heavy.reduce((p,q)=>q.v>p.v?q:p);
  const p=(x)=>+(x*100).toFixed(1);
  R.push({sym:s.lva,name:s.lvc||s.lva,date:maxD,r5:p(c[L]/c[L-5]-1),r20:p(c[L]/c[L-20]-1),last:raw[L],pe:s.pe,eps:s.eps,
   total,heavyDays:heavy.length,bigV:big.v,bigD:big.d,bigN:big.n,bigAvg:big.v/Math.max(1,big.n),tradesWeek:days.reduce((p,q)=>p+q.n,0)});
 }catch(e){}}};
 await Promise.all(Array.from({length:6},worker));
 const maxD=Math.max(...R.map(x=>x.date));
 const rising=R.filter(x=>maxD-x.date<=7&&x.r5>0&&x.r20>0).sort((u,v)=>v.total-u.total).slice(0,10);
 return JSON.stringify({date:maxD,n:R.length,rows:rising});
}
