// کم‌بازده‌ترین سهام از ۱ تیر ۱۳۹۹ (۲۰۲۰-۰۶-۲۱) تا امروز، قیمت تعدیل‌شده. روی https://www.tsetmc.com/ اجرا شود (~۲–۴ دقیقه).
// فقط نمادهایی که از همان زمان معامله می‌شدند. خروجی: JSON فشرده {date,n,bottom:[{sym,name,ytd,r5(۳ماهه),r20(۱ساله),last,vol}]}
async () => {
 const START=20200621;
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch;
 const stocks=mw.filter(x=>/^IRO[1-9]/.test(x.insID||'')&&!/ح$/.test(x.lva||'')&&!/[0-9۰-۹]$/.test((x.lva||'').trim())&&!(x.lvc||'').includes('اختيار'));
 const R=[];let idx=0;
 const worker=async()=>{while(idx<stocks.length){const s=stocks[idx++];try{
  const j=await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${s.insCode}/2000`)).json();
  const a=(j.closingPriceDaily||[]).filter(x=>x.zTotTran>0||x.pClosing>0).reverse();
  const n=a.length;if(n<300)continue;
  const raw=a.map(x=>x.pClosing),f=new Array(n).fill(1);let fac=1;
  for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[i-1]=fac;}
  const c=raw.map((x,i)=>x*f[i]);
  let st=-1;for(let i=0;i<n;i++)if(a[i].dEven>=START&&raw[i]>0){st=i;break;}
  if(st<0||a[st].dEven>20200801)continue; // باید از ۱۳۹۹ در بازار بوده باشد
  const L=n-1,tradeDays=a.slice(-20).filter(x=>x.zTotTran>0).length;
  const p=(x)=>+(x*100).toFixed(1);
  R.push({sym:s.lva,name:s.lvc||s.lva,ytd:p(c[L]/c[st]-1),r5:L>=60?p(c[L]/c[L-60]-1):0,r20:L>=245?p(c[L]/c[L-245]-1):0,last:raw[L],vol:a[L].qTotTran5J,date:a[L].dEven,td:tradeDays});
 }catch(e){}}};
 await Promise.all(Array.from({length:6},worker));
 const maxD=Math.max(...R.map(x=>x.date));
 const live=R.filter(x=>maxD-x.date<=7&&x.td>=10).sort((p,q)=>p.ytd-q.ytd);
 return JSON.stringify({date:maxD,n:live.length,bottom:live.slice(0,20).map(({sym,name,ytd,r5,r20,last,vol})=>({sym,name,ytd,r5,r20,last,vol}))});
}
