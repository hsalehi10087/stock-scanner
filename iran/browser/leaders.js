// لیدر گروه‌ها. روی تب https://www.tsetmc.com/ اجرا شود؛ کار در پس‌زمینه است (window.LD).
// وضعیت: () => ({s:LD.status,out:LD.out})  تا s برابر done شود.
// لیدر = سهمی از گروه که امروز در صف خرید است و چند روزِ پشت سرهم‌تر به سقف رسیده؛ در تساوی، زودترین ساعت امروز، بعد بزرگ‌ترین صف.
// سن حرکت گروه = تعداد روزهای پیاپی (با امروز) که میانه‌ی تغییر گروه ≥۱٪ و دست‌کم ۶۰٪ نمادها مثبت بوده‌اند.
() => {
 const LD=window.LD={status:'run',out:null};
 const j=async u=>{for(let k=0;k<3;k++){try{const r=await fetch('https://cdn.tsetmc.com/api/'+u,{signal:AbortSignal.timeout(20000)});if(r.ok)return await r.json();}catch(e){}await new Promise(s=>setTimeout(s,700));}return null;};
 const pool=async(a,fn)=>{let i=0;await Promise.all(Array.from({length:6},async()=>{while(i<a.length)await fn(a[i++]);}));};
 const med=a=>{if(!a.length)return 0;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2;};
 const r1=x=>+x.toFixed(1),hhmm=h=>{const t=String(h).padStart(6,'0');return t.slice(0,2)+':'+t.slice(2,4);};
 (async()=>{try{
  const q=[1,2,3,4,5,6,7,8,9].map((v,i)=>`paperTypes%5B${i}%5D=${v}`).join('&');
  const mw=(await j(`ClosingPrice/GetMarketWatch?market=0&${q}&showTraded=false&withBestLimits=true`)).marketwatch;
  const st=mw.filter(x=>/^IRO[13]/.test(x.insID||'')&&x.ztt>0&&!/ح$/.test(x.lva||'')&&!/[0-9۰-۹]$/.test((x.lva||'').trim())&&(x.csv||'').trim()!=='68'&&!(x.lvc||'').includes('اختيار'));
  const date=(await j('ClosingPrice/GetClosingPriceInfo/'+[...st].sort((a,b)=>b.qtc-a.qtc)[0].insCode)).closingPriceInfo.finalLastDate;
  const ct={};for(const c of (await j('ClientType/GetClientTypeAll')).clientTypeAllDto)ct[c.insCode]=c;
  const S=[];let err=0;
  await pool(st,async s=>{const h=await j(`ClosingPrice/GetClosingPriceDailyList/${s.insCode}/40`);if(!h){err++;return;}
   const a=(h.closingPriceDaily||[]).filter(x=>x.zTotTran>0&&x.dEven<date).sort((x,y)=>y.dEven-x.dEven);if(a.length<20||!s.py)return;
   const val=med(a.slice(0,20).map(x=>x.qTotCap));if(val<5e9)return;
   let streak=0;for(const x of a){const c=x.pDrCotVal/x.priceYesterday-1;if(c>=0.025&&c<0.12)streak++;else break;}
   const days={};for(const x of a.slice(0,12))days[x.dEven]=x.pClosing/x.priceYesterday-1;
   let f=1,py=s.py;for(let i=0;i<10;i++){if(Math.abs(py/a[i].pClosing-1)>0.005)f*=py/a[i].pClosing;py=a[i].priceYesterday;}
   const b=(s.blDs||[]).find(b=>b.n===1)||{};
   S.push({code:s.insCode,sym:s.lva,sec:(s.csv||'').trim(),chg:s.pcl/s.py-1,pmax:s.pMax,val:s.qtc,avg:val,days,streak,
    r10:a[0].pClosing/(a[9].pClosing*f)-1,queue:b.pmd===s.pMax&&b.qmd>0&&!b.qmo,qval:(b.qmd||0)*s.pMax,last:s.pdv,ct:ct[s.insCode]});
  });
  const dates=[...new Set(S.flatMap(s=>Object.keys(s.days)))].map(Number).sort((a,b)=>b-a).slice(0,10);
  const G={};for(const s of S)(G[s.sec]=G[s.sec]||[]).push(s);
  const groups=[];
  for(const m of Object.values(G)){if(m.length<4)continue;
   let bv=0,bc=0,sv=0,sc=0,flow=0;for(const s of m){const c=s.ct;if(!c)continue;bv+=c.buy_I_Volume;bc+=c.buy_CountI;sv+=c.sell_I_Volume;sc+=c.sell_CountI;flow+=(c.buy_I_Volume-c.sell_I_Volume)*s.last;}
   const hot=ch=>ch.length>=3&&med(ch)>=0.01&&ch.filter(x=>x>0).length/ch.length>=0.6;
   let past=0;for(const d of dates){if(hot(m.filter(s=>d in s.days).map(s=>s.days[d])))past++;else break;}
   const g={m,n:m.length,q:m.filter(s=>s.queue).length,chg:med(m.map(s=>s.chg)),r10:med(m.map(s=>s.r10)),past,
    vr:m.reduce((a,s)=>a+s.val,0)/m.reduce((a,s)=>a+s.avg,0),flow:flow/1e10,power:(bc&&sc&&sv)?(bv/bc)/(sv/sc):0};
   g.moving=g.q>=1&&hot(m.map(s=>s.chg));
   g.kind=g.moving?(past<=1?'new':'go'):(g.power>=1.2&&g.flow>0&&g.vr>=1.1&&past===0?'ready':(g.r10>=0.08&&g.chg<0?'rest':''));
   if(g.kind)groups.push(g);}
  const firstTime=async s=>{
   const b=await j(`BestLimits/${s.code}/${date}`);
   const r=((b&&b.bestLimitsHistory)||[]).filter(r=>r.number===1&&r.hEven>=90000&&r.hEven<=123000&&r.pMeDem===s.pmax&&r.qTitMeDem>0&&!r.qTitMeOf).sort((x,y)=>x.hEven-y.hEven)[0];
   if(r)return [r.hEven,'q'];
   const t=await j(`Trade/GetTrade/${s.code}`);const tr=((t&&t.trade)||[]).filter(x=>x.pTran===s.pmax&&!x.canceled&&x.hEven>=90000).sort((x,y)=>x.hEven-y.hEven)[0];
   return tr?[tr.hEven,'t']:[999999,'-'];};
  for(const g of groups){const i=await j('Instrument/GetInstrumentInfo/'+g.m[0].code);g.name=((i&&i.instrumentInfo.sector.lSecVal)||'?').trim();
   if(!g.moving)continue;
   const cand=g.m.filter(s=>s.queue);const top=Math.max(...cand.map(s=>s.streak));
   const lead=cand.filter(s=>s.streak===top);await pool(lead,async s=>{s.ft=await firstTime(s);});
   lead.sort((a,b)=>a.ft[0]-b.ft[0]||b.qval-a.qval);const L=lead[0];
   const next=[...lead.slice(1),...cand.filter(s=>s.streak<top).sort((a,b)=>b.streak-a.streak||b.qval-a.qval)].slice(0,3).map(s=>s.sym);
   g.L=[L.sym,top+1,L.ft[0]<999999?hhmm(L.ft[0]):'',L.ft[1],lead.filter(s=>Math.floor(s.ft[0]/100)===Math.floor(L.ft[0]/100)).length-1,next.join('، ')];}
  const mv=k=>groups.filter(g=>g.kind===k).sort((a,b)=>b.q/b.n-a.q/a.n||b.chg-a.chg)
    .map(g=>[g.name,g.n,g.q,r1(g.chg*100),g.past+1,r1(g.vr),Math.round(g.flow),...g.L]);
  const out={date,market:[S.length,S.filter(s=>s.chg>0).length,S.filter(s=>s.queue).length,err],
   new:mv('new'),go:mv('go'),
   ready:groups.filter(g=>g.kind==='ready').sort((a,b)=>b.power-a.power).slice(0,6).map(g=>[g.name,r1(g.chg*100),r1(g.power),Math.round(g.flow),r1(g.vr),
     [...g.m].sort((a,b)=>b.chg-a.chg||b.val/b.avg-a.val/a.avg).slice(0,3).map(s=>s.sym).join('، ')]),
   rest:groups.filter(g=>g.kind==='rest').sort((a,b)=>a.chg-b.chg).slice(0,8).map(g=>g.name)};
  let sum=0;const walk=v=>{if(typeof v==='number')sum+=v;else if(v&&typeof v==='object')Object.values(v).forEach(walk);};walk(out);
  out.check=r1(sum);LD.out=JSON.stringify(out);LD.status='done';
 }catch(e){LD.status='error:'+(e&&e.stack||e);}})();
 return 'started';
}
