// بدترین ۱۰ سهم از ۱ فروردین ۱۴۰۴ (۲۰۲۵-۰۳-۲۱) با قیمت تعدیل‌شده. روی صفحه‌ی https://www.tsetmc.com/ اجرا شود (~۱–۲ دقیقه).
// خروجی: JSON فشرده {date,n,bottom:[{sym,name,ret,last,vol}]}
async () => {
 const START=20250321;
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch;
 const stocks=mw.filter(x=>/^IRO1/.test(x.insID||'')&&!/ح$/.test(x.lva||'')&&!(x.lvc||'').includes('اختيار'));
 const R=[];let idx=0;
 const worker=async()=>{while(idx<stocks.length){const s=stocks[idx++];try{
  const j=await (await fetch(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${s.insCode}/520`)).json();
  const a=(j.closingPriceDaily||[]).filter(x=>x.zTotTran>0||x.pClosing>0).reverse();
  const n=a.length;if(n<2)continue;
  const raw=a.map(x=>x.pClosing),f=new Array(n).fill(1);let fac=1;
  for(let i=n-1;i>=1;i--){const py=a[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[i-1]=fac;}
  let st=-1;for(let i=0;i<n;i++)if(a[i].dEven>=START&&raw[i]>0){st=i;break;}
  if(st<0||st>=n-1)continue;
  const p0=raw[st]*f[st],p1=raw[n-1]*f[n-1];if(!(p0>0&&p1>0))continue;
  R.push({sym:s.lva,name:s.lvc||s.lva,ret:+((p1/p0-1)*100).toFixed(1),last:raw[n-1],vol:a[n-1].qTotTran5J,date:a[n-1].dEven});
 }catch(e){}}};
 await Promise.all(Array.from({length:6},worker));
 const maxD=Math.max(...R.map(x=>x.date));
 const live=R.filter(x=>maxD-x.date<=7); // نمادهای متوقف حذف
 live.sort((p,q)=>p.ret-q.ret);
 return JSON.stringify({date:maxD,n:live.length,all:R.length,bottom:live.slice(0,10)});
}
