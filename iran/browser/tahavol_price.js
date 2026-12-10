// «تحول بنیادی» — مرحله‌ی قیمت. روی https://www.tsetmc.com/ اجرا شود؛ __SYMS__ را با آرایه‌ی نمادها جایگزین کن.
async () => {
 const SYMS=__SYMS__;
 const nz=s=>(s||'').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/‌/g,' ').trim();
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch;
 const out={};
 for(const sym of SYMS){
  const s=mw.find(x=>nz(x.lva)===nz(sym)); if(!s) continue;
  try{
   const ii=(await (await fetch(`https://cdn.tsetmc.com/api/Instrument/GetInstrumentInfo/${s.insCode}`)).json()).instrumentInfo;
   const rows=(await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${s.insCode}/60`)).json()).closingPriceDaily||[];
   const a=rows.filter(x=>x.pClosing>0).reverse(); const n=a.length; if(!n) continue;
   const raw=a.map(x=>x.pClosing), adj=raw.slice(); let f=1;
   for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)f*=py/pc;adj[i-1]=raw[i-1]*f;}
   const eps=parseFloat(ii.eps&&ii.eps.estimatedEPS), spe=parseFloat(ii.eps&&ii.eps.sectorPE);
   out[sym]={last:raw[n-1],date:a[n-1].dEven,m1:n>22?+((adj[n-1]/adj[n-23]-1)*100).toFixed(1):null,
     pe:eps>0?+(raw[n-1]/eps).toFixed(1):null, spe:isNaN(spe)?null:spe, sector:ii.sector&&ii.sector.lSecVal};
  }catch(e){}
 }
 return JSON.stringify(out);
}
