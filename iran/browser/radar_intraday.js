// «رادار خریداران» — هشدار آزمایشی حین بازار (حدود ۱۰:۳۷). روی تب https://www.tsetmc.com/#radar : p.evaluate(<این تابع>)
// وضعیت: () => ({s:RI.status,out:RI.out}) تا s برابر done شود (~۱ دقیقه).
// قاعده: قدرت خریدار ≥۲، خریدار حقیقی ≥۵۰، حجمِ برآوردی تا پایان روز ≥۲ برابر میانگین ۳۰ روز، قیمت مثبت و هنوز به سقف نرسیده (قابل خرید).
() => {
 const RI=window.RI={status:'run',out:null};
 (async()=>{try{
 const J=async u=>{for(let k=0;k<3;k++){try{const r=await fetch('https://cdn.tsetmc.com/api/'+u,{signal:AbortSignal.timeout(20000)});if(r.ok)return await r.json();}catch(e){}await new Promise(s=>setTimeout(s,600));}return null;};
 const r=(x,d=1)=>+x.toFixed(d),med=a=>{const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length?(s.length%2?s[m]:(s[m-1]+s[m])/2):0;};
 const t=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Tehran',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date());
 const mins=(+t.slice(0,2))*60+(+t.slice(3))-540;
 const date=(await J('MarketData/GetMarketOverview/1')).marketOverview.marketActivityDEven;
 const q=[1,2,3,4,5,6,7,8,9].map((v,i)=>`paperTypes%5B${i}%5D=${v}`).join('&');
 const mw=(await J(`ClosingPrice/GetMarketWatch?market=0&${q}&showTraded=false&withBestLimits=false`)).marketwatch;
 const all={};for(const c of (await J('ClientType/GetClientTypeAll')).clientTypeAllDto)all[c.insCode]=c;
 const C=mw.filter(s=>{const c=all[s.insCode];return /^IRO[13]/.test(s.insID||'')&&!/ح$/.test(s.lva||'')&&!/[0-9۰-۹]$/.test((s.lva||'').trim())&&(s.csv||'').trim()!=='68'&&s.ztt>0&&c&&c.buy_CountI>=50&&c.sell_CountI>0&&c.sell_I_Volume>0&&(c.buy_I_Volume/c.buy_CountI)/(c.sell_I_Volume/c.sell_CountI)>=2&&s.pdv>s.py&&s.pdv<s.pMax;});
 const rows=[];let i=0;
 await Promise.all(Array.from({length:5},async()=>{while(i<C.length){const s=C[i++];const h=await J(`ClosingPrice/GetClosingPriceDailyList/${s.insCode}/45`);if(!h)continue;
  const a=h.closingPriceDaily.filter(x=>x.zTotTran>0&&x.dEven<date).sort((x,y)=>y.dEven-x.dEven).slice(0,30);if(a.length<30||med(a.slice(0,20).map(x=>x.qTotCap))<1e10)continue;
  const pace=s.qtj/(a.reduce((p,x)=>p+x.qTotTran5J,0)/30)/Math.min(1,Math.max(mins,30)/210);if(pace<2)continue;
  const c=all[s.insCode];rows.push([s.lva.trim(),r((c.buy_I_Volume/c.buy_CountI)/(c.sell_I_Volume/c.sell_CountI)),c.buy_CountI,c.sell_CountI,r((c.buy_I_Volume-c.sell_I_Volume)*s.pdv/1e10,0),r(100*(s.pdv/s.py-1)),r(pace),s.insCode,s.pdv]);}}));
 rows.sort((x,y)=>y[4]-x[4]);
 const out={date,time:t,open:mins>=15&&mins<=210?1:0,n:rows.length,rows:rows.slice(0,8)};
 let sum=0;const walk=v=>{if(typeof v==='number')sum+=v;else if(typeof v==='string'){if(/^\d{10,}$/.test(v))sum+=Number(v.slice(-6));}else if(v&&typeof v==='object')Object.values(v).forEach(walk);};walk(out);
 out.check=r(sum,2);RI.out=JSON.stringify(out);RI.status='done';
 }catch(e){RI.status='error:'+(e&&e.stack||e);}})();
 return 'started';
}
