// معاملات عمده‌ی هفته (۵ روز معاملاتی اخیر) برای سهام نمادهای «۲» و «۴» (بازار عمده) که سهم پایه‌شان در حال رشد است.
// روی https://www.tsetmc.com/ اجرا شود (~۱ دقیقه). خروجی JSON فشرده {d0,d1,n,rows:[...]}.
async () => {
 const MW='https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false';
 const mw=(await (await fetch(MW)).json()).marketwatch.filter(x=>/^IRO1/.test(x.insID||''));
 const norm=s=>(s||'').trim();
 const blocks=mw.filter(x=>/[24]$/.test(norm(x.lva)));
 const baseOf={};mw.filter(x=>!/[0-9]$/.test(norm(x.lva))&&!/ح$/.test(norm(x.lva))).forEach(x=>baseOf[norm(x.lva)]=x);
 const get=async(u)=>(await (await fetch(u)).json());
 const series=async(code,n)=>{const a=(await get(`https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceDailyList/${code}/${n}`)).closingPriceDaily||[];return a;};
 const rows=[];let idx=0;
 const worker=async()=>{while(idx<blocks.length){const s=blocks[idx++];try{
  const a=(await series(s.insCode,8)).slice(0,5);
  const days=a.filter(x=>x.zTotTran>0);if(!days.length)continue;
  const base=baseOf[norm(s.lva).replace(/[0-9]+$/,'')];if(!base)continue;
  const b=(await series(base.insCode,60)).filter(x=>x.zTotTran>0||x.pClosing>0).reverse();
  const n=b.length;if(n<30)continue;
  const raw=b.map(x=>x.pClosing),f=new Array(n).fill(1);let fac=1;
  for(let i=n-1;i>=1;i--){const py=b[i].priceYesterday,pc=raw[i-1];if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[i-1]=fac;}
  const c=raw.map((x,i)=>x*f[i]),L=n-1;let m20=0;for(let i=L-19;i<=L;i++)m20+=c[i];m20/=20;
  const wk=c[L]/c[L-5]-1,mo=c[L]/c[L-20]-1;
  if(!(wk>0&&mo>0&&c[L]>m20))continue; // پایه در حال رشد
  let tv=0,sh=0,nt=0,maxv=0,prices=[];
  for(const d of days){const t=(await get(`https://cdn.tsetmc.com/api/Trade/GetTradeHistory/${s.insCode}/${d.dEven}/false`)).tradeHistory||[];
   for(const x of t){if(x.canceled)continue;const v=x.qTitTran*x.pTran;tv+=v;sh+=x.qTitTran;nt++;if(v>maxv)maxv=v;}}
  if(!nt)continue;
  const avgP=tv/sh,mkt=raw[L];
  rows.push({sym:s.lva,name:s.lvc,base:base.lva,nt,days:days.length,valB:+(tv/1e10).toFixed(1),maxB:+(maxv/1e10).toFixed(1),
   prem:+((avgP/mkt-1)*100).toFixed(1),wk:+(wk*100).toFixed(1),mo:+(mo*100).toFixed(1),last:mkt,
   lastDay:days[0].dEven});
 }catch(e){}}};
 await Promise.all(Array.from({length:5},worker));
 rows.sort((p,q)=>q.valB-p.valB);
 const ds=blocks.length?[]:[];
 return JSON.stringify({n:rows.length,all:blocks.length,rows:rows.slice(0,12)});
}
