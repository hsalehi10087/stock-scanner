// «تحول بنیادی» — گزارش هفتگی: قیمت ورود و قیمت امروز. روی https://www.tsetmc.com/ اجرا شود.
// __SIGS__ را با آرایه‌ی [{"sym":"نماد","d":20261222}, ...] جایگزین کن (d = تاریخ میلادی قیمت ورود، از data/tahavol/signals.json).
// خروجی: {نماد: {last, date, entry, entry_date, ret}}  — ret بازدهی تعدیل‌شده (سرمایه/سود نقدی) از قیمت ورود تا آخرین پایانی، به درصد.
async () => {
 const SIGS=__SIGS__;
 const nz=s=>(s||'').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/‌/g,' ').replace(/\s+/g,' ').trim();
 const out={};
 for(const {sym,d} of SIGS){
  try{
   const found=(await (await fetch('https://cdn.tsetmc.com/api/Instrument/GetInstrumentSearch/'+encodeURIComponent(sym))).json()).instrumentSearch||[];
   const cands=found.filter(x=>nz(x.lVal18AFC)===nz(sym));
   let best=null;
   for(const c of cands){
    const rows=(await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${c.insCode}/250`)).json()).closingPriceDaily||[];
    const a=rows.filter(x=>x.pClosing>0).reverse(); if(!a.length) continue;
    if(!best||a[a.length-1].dEven>best.a[best.a.length-1].dEven) best={a,code:c.insCode};
   }
   if(!best) continue;
   const a=best.a, n=a.length, raw=a.map(x=>x.pClosing), adj=raw.slice(); let f=1;
   for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)f*=py/pc;adj[i-1]=raw[i-1]*f;}
   let k=-1; for(let i=0;i<n;i++) if(a[i].dEven<=d) k=i;
   if(k<0) continue;
   out[sym]={last:raw[n-1],date:a[n-1].dEven,entry:raw[k],entry_date:a[k].dEven,ret:+((adj[n-1]/adj[k]-1)*100).toFixed(2),code:best.code};
  }catch(e){}
 }
 return JSON.stringify(out);
}
