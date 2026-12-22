// «رادار خریداران» — گزارش پایان روز. روی تب https://www.tsetmc.com/#radar اجرا شود: p.evaluate(<این تابع>, rows)
// rows = خروجی `python3 tools/radar_agent.py rows` (سیگنال‌های قبلی برای کارنامه). کار در پس‌زمینه (~۳ دقیقه):
// وضعیت: () => ({s:BP.status,done:BP.done,total:BP.total,out:BP.out})  تا s برابر done شود. قواعد: iran/RADAR.md
(rows) => {
 const BP=window.BP={status:'run',done:0,out:null};
 (async()=>{try{
 const J=async u=>{for(let k=0;k<3;k++){try{const r=await fetch('https://cdn.tsetmc.com/api/'+u,{signal:AbortSignal.timeout(20000)});if(r.ok)return await r.json();}catch(e){}await new Promise(s=>setTimeout(s,600));}return null;};
 const pool=async(a,fn)=>{let i=0;await Promise.all(Array.from({length:6},async()=>{while(i<a.length)await fn(a[i++]);}));};
 const med=a=>{const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length?(s.length%2?s[m]:(s[m-1]+s[m])/2):0;};
 const r=(x,d=1)=>+x.toFixed(d), day=d=>new Date(String(d).replace(/(....)(..)(..)/,'$1-$2-$3'));
 const q=[1,2,3,4,5,6,7,8,9].map((v,i)=>`paperTypes%5B${i}%5D=${v}`).join('&');
 const mw=(await J(`ClosingPrice/GetMarketWatch?market=0&${q}&showTraded=false&withBestLimits=false`)).marketwatch;
 const U=mw.filter(x=>/^IRO[13]/.test(x.insID||'')&&!/ح$/.test(x.lva||'')&&!/[0-9۰-۹]$/.test((x.lva||'').trim())&&(x.csv||'').trim()!=='68');
 BP.total=U.length;
 const all={};for(const c of ((await J('ClientType/GetClientTypeAll'))||{}).clientTypeAllDto||[])all[c.insCode]=c;
 const S=[];let err=0;
 await pool(U,async s=>{BP.done++;
  const h=await J(`ClosingPrice/GetClosingPriceDailyList/${s.insCode}/300`);if(!h){err++;return;}
  const a=h.closingPriceDaily.filter(x=>x.zTotTran>0).sort((x,y)=>x.dEven-y.dEven),n=a.length;if(n<31)return;
  const f=new Array(n).fill(1);let fac=1;for(let k=n-1;k>=1;k--){const py=a[k].priceYesterday,pc=a[k-1].pClosing;if(pc>0&&py>0&&Math.abs(py/pc-1)>0.005)fac*=py/pc;f[k-1]=fac;}
  S.push({s,a,n,f,p:a.map((x,k)=>x.pClosing*f[k])});});
 const date=Math.max(...S.map(x=>x.a[x.n-1].dEven));
 // روند هر سهم (میانگین ۵۰ و ۲۰۰) و قدرت گروه
 const trend=({p,n})=>{if(n<210)return 0;const sma=(i,k)=>{let t=0;for(let j=i-k+1;j<=i;j++)t+=p[j];return t/k;};const L=n-1,m5=sma(L,50),m2=sma(L,200),up=m5>sma(L-10,50);return p[L]>m5&&m5>m2&&up?1:(p[L]<m5&&m5<m2&&!up?-1:0);};
 const live=S.filter(x=>x.a[x.n-1].dEven===date);
 const G0={};for(const x of live){const d=x.a[x.n-1];(G0[(x.s.csv||'').trim()]=G0[(x.s.csv||'').trim()]||[]).push(d.pClosing/d.priceYesterday-1);}
 const hot={};for(const [k,v] of Object.entries(G0))hot[k]=v.length>=4&&med(v)>=0.01&&v.filter(c=>c>0).length/v.length>=0.6?1:0;
 const fundRe=/صندوق|بازارگردان|^BFM/;
 const R=[];
 await pool(live,async X=>{const {s,a,n}=X,d=a[n-1];if((day(d.dEven)-day(a[n-2].dEven))/864e5>7)return;
  const prev=a.slice(n-31,n-1);if(med(prev.slice(-20).map(x=>x.qTotCap))<1e10)return;
  const hist=await J('ClientType/GetClientTypeHistory/'+s.insCode);
  let c=hist&&hist.clientType.find(x=>x.recDate===date);
  if(!c&&all[s.insCode]){const t=all[s.insCode];c={...t,buy_I_Count:t.buy_CountI,sell_I_Count:t.sell_CountI,buy_I_Value:t.buy_I_Volume*d.pClosing,sell_I_Value:t.sell_I_Volume*d.pClosing};}
  if(!c||!c.buy_I_Count||!c.sell_I_Count||!c.sell_I_Value)return;
  const holders=async dt=>{const x=await J(`Shareholder/${s.insCode}/${dt}`);const m={};for(const y of (x&&x.shareShareholder)||[])if(y.dEven===dt){const k=y.shareHolderName.trim();m[k]=(m[k]||0)+y.perOfShares;}return Object.keys(m).length?m:null;};
  const H=await holders(date),H0=await holders(a[n-21].dEven);let h=null;
  if(H&&H0){let own=0,fund=0,top=['',0];for(const k of new Set([...Object.keys(H),...Object.keys(H0)])){const df=(H[k]||0)-(H0[k]||0),isF=fundRe.test(k);if(Math.abs(df)>0.009){if(isF)fund+=df;else own+=df;}if(!isF&&df<top[1])top=[k,df];}
   const sum=m=>r(Object.values(m).reduce((p,v)=>p+v,0),2);h={n0:Object.keys(H0).length,n:Object.keys(H).length,p0:sum(H0),p:sum(H),own,fund,top};}
  const bpc=c.buy_I_Value/c.buy_I_Count,spc=c.sell_I_Value/c.sell_I_Count;
  R.push({sym:s.lva.trim(),code:s.insCode,close:d.pClosing,power:bpc/spc,bpc,spc,bc:c.buy_I_Count,sc:c.sell_I_Count,flow:c.buy_I_Value-c.sell_I_Value,
   volx:d.qTotTran5J/(prev.reduce((p,x)=>p+x.qTotTran5J,0)/30),chg:d.pClosing/d.priceYesterday-1,h,tr:trend(X),grp:hot[(s.csv||'').trim()]||0});});
 const clean=t=>t.replace(/-?سهامي (خاص|عام) -/g,'').replace(/\s+/g,' ').trim().slice(0,38);
 const row=x=>[x.sym,r(x.power),r(x.bpc/1e7,0),r(x.spc/1e7,0),x.bc,x.sc,r(x.flow/1e10,0),r(100*x.chg),r(x.volx),r(x.h?x.h.own:0),r(x.h?x.h.fund:0),x.tr,x.grp];
 const A=R.filter(x=>x.power>=2&&x.bc>=50&&x.flow>0).sort((a,b)=>b.flow-a.flow);
 const G=R.filter(x=>x.power>=1.5&&x.volx>=2&&x.chg>0&&x.bc>=50).sort((a,b)=>b.power-a.power);
 const B=R.filter(x=>x.volx>=2&&x.h&&(x.h.n>x.h.n0||x.h.own>=0.5)&&x.h.own>-0.05).sort((a,b)=>b.volx-a.volx);
 const C=R.filter(x=>x.h&&x.h.own<=-1).sort((a,b)=>a.h.own-b.h.own);
 const D=R.filter(x=>x.power<=0.5&&x.sc>=50).sort((a,b)=>a.power-b.power);
 // کارنامه: خرید در پایان روز بعد از سیگنال (هشدار حین بازار: قیمت لحظه‌ی هشدار)؛ برتری نسبت به سهم میانه‌ی همان بازه
 const byCode={};for(const x of S)byCode[x.s.insCode]=x;
 const cache={};const mkt=(d,h)=>{const key=d+'_'+h;if(!(key in cache)){const v=[];for(const x of S){const i=x.a.findIndex(y=>y.dEven===d);if(i>=0&&i+h<x.n)v.push(x.p[i+h]/x.p[i]-1);}cache[key]=med(v);}return cache[key];};
 const track={};for(const l of ['G','A','I']){const o=[];for(const h of [5,20]){const ex=[];for(const [list,code,dt,price] of rows){if(list!==l)continue;const x=byCode[code];if(!x)continue;let k=x.a.findIndex(y=>y.dEven===dt);if(k<0)continue;let e,base;if(l==='I'){e=k;base=price*x.f[k];}else{e=k+1;base=x.p[e];}if(e+h>=x.n)continue;ex.push(x.p[e+h]/base-1-mkt(x.a[e].dEven,h));}
   o.push(ex.length,ex.length?r(100*ex.reduce((p,v)=>p+v,0)/ex.length):0,ex.length?r(100*ex.filter(v=>v>0).length/ex.length,0):0);}track[l]=o;}
 const out={date,market:[R.length,R.filter(x=>x.chg>0).length,R.filter(x=>x.power>=2&&x.bc>=50).length,R.filter(x=>x.volx>=2).length,r(R.reduce((p,x)=>p+x.flow,0)/1e10,0),live.filter(x=>trend(x)===1).length,live.filter(x=>trend(x)===0).length,live.filter(x=>trend(x)===-1).length,err],
  n:[A.length,G.length,B.length,C.length,D.length],A:A.slice(0,10).map(row),G:G.slice(0,8).map(row),D:D.slice(0,8).map(row),
  B:B.slice(0,10).map(x=>[x.sym,r(x.volx),x.h.n0,x.h.n,x.h.p0,x.h.p,r(x.power),r(100*x.chg),x.tr,x.grp]),
  C:C.slice(0,10).map(x=>[x.sym,r(x.h.own),r(x.h.fund),x.h.p0,x.h.p,r(100*x.chg),r(x.power),clean(x.h.top[0]),r(x.h.top[1],2)]),
  track,rec:[...G.slice(0,8).map(x=>['G',x.code,x.sym,x.close]),...A.slice(0,10).map(x=>['A',x.code,x.sym,x.close])]};
 let sum=0;const walk=v=>{if(typeof v==='number')sum+=v;else if(typeof v==='string'){if(/^\d{10,}$/.test(v))sum+=Number(v.slice(-6));}else if(v&&typeof v==='object')Object.values(v).forEach(walk);};walk(out);
 out.check=r(sum,2);BP.out=JSON.stringify(out);BP.status='done';
 }catch(e){BP.status='error:'+(e&&e.stack||e);}})();
 return 'started';
}
