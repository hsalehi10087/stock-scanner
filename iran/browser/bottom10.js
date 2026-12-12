// کم‌بازده‌ترین سهام از ۱ فروردین ۱۴۰۴ (۲۰۲۵-۰۳-۲۱) + کم‌بازده‌هایی که تازه شروع به رشد کرده‌اند.
// قیمت تعدیل‌شده. روی صفحه‌ی https://www.tsetmc.com/ اجرا شود (~۱–۲ دقیقه). خروجی: JSON فشرده.
async () => {
 const START=20250321;
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch;
 const stocks=mw.filter(x=>/^IRO[1-9]/.test(x.insID||'')&&!/ح$/.test(x.lva||'')&&!/[0-9۰-۹]$/.test((x.lva||'').trim())&&!(x.lvc||'').includes('اختيار'));
 const R=[];let idx=0;
 const worker=async()=>{while(idx<stocks.length){const s=stocks[idx++];try{
  const j=await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${s.insCode}/520`)).json();
  const a=(j.closingPriceDaily||[]).filter(x=>x.zTotTran>0||x.pClosing>0).reverse();
  const n=a.length;if(n<40)continue;
  const raw=a.map(x=>x.pClosing),f=new Array(n).fill(1);let fac=1;
  for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[i-1]=fac;}
  const c=raw.map((x,i)=>x*f[i]);
  let st=-1;for(let i=0;i<n;i++)if(a[i].dEven>=START&&raw[i]>0){st=i;break;}
  if(st<0||st>=n-30)continue;
  const L=n-1,r=(k)=>c[L]/c[L-k]-1;
  const sma=(k)=>{let t=0;for(let i=L-k+1;i<=L;i++)t+=c[i];return t/k;};
  const tradeDays=a.slice(-20).filter(x=>x.zTotTran>0).length;
  const val=a.map(x=>x.pClosing*x.qTotTran5J);
  const v5=val.slice(-5).reduce((p,q)=>p+q,0)/5,v30=val.slice(-35,-5).reduce((p,q)=>p+q,0)/30;
  R.push({sym:s.lva,name:s.lvc||s.lva,ret:c[L]/c[st]-1,r5:r(5),r10:r(10),r20:r(20),above20:c[L]>sma(20),above50:c[L]>sma(50),
   volx:v30>0?v5/v30:0,td:tradeDays,last:raw[L],date:a[L].dEven,vol:a[L].qTotTran5J,tv:val.slice(-20).sort((p,q)=>p-q)[10]});
 }catch(e){}}};
 await Promise.all(Array.from({length:6},worker));
 const maxD=Math.max(...R.map(x=>x.date));
 const live=R.filter(x=>maxD-x.date<=7&&x.td>=10);
 live.sort((p,q)=>p.ret-q.ret);
 const p=(x)=>+(x*100).toFixed(1);
 const row=x=>({sym:x.sym,name:x.name,ytd:p(x.ret),r5:p(x.r5),r20:p(x.r20),last:x.last,vol:x.vol,volx:+x.volx.toFixed(1)});
 const bottom=live.slice(0,10).map(row);
 // کم‌بازده‌های ۳۰٪ پایین که تازه برگشته‌اند: ۲۰روزه ≥ +۵٪، ۵روزه > ۰، بالای میانگین ۲۰ و ۵۰ روزه، حجم رو به افزایش، نقدشونده
 const lag=live.slice(0,Math.floor(live.length*0.3)).map(x=>x);
 const turning=lag.filter(x=>x.r20>=0.05&&x.r5>0&&x.above20&&x.above50&&x.volx>=1&&x.tv>=1e9)
   .sort((u,v)=>v.r20-u.r20).slice(0,5).map(row);
 return JSON.stringify({date:maxD,n:live.length,bottom,turning});
}
