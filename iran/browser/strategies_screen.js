// غربال «استراتژی‌های آپشن ایران» — روی tsetmc.com با browser_evaluate اجرا شود. خروجی: رشته‌ی JSON فشرده.
// پوت محافظ، کالر، اسپرد کال صعودی، اسپرد پوت نزولی، استرادل/استرنگل، اسپرد تقویمی، آربیتراژ برابری (کانورژن).
// خرید با قیمت فروشنده‌ی بهتر (ask)، فروش با قیمت خریدار بهتر (bid): واقع‌بینانه. کارمزد و مالیات حساب نشده.
async () => {
 const nz=t=>(t||'').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/‌/g,' ').replace(/\s+/g,' ').trim();
 const r0=await fetch('https://cdn.tsetmc.com/api/ClosingPrice/GetMarketWatch?market=0&paperTypes%5B0%5D=1&paperTypes%5B1%5D=2&paperTypes%5B2%5D=3&paperTypes%5B3%5D=4&paperTypes%5B4%5D=5&paperTypes%5B5%5D=6&paperTypes%5B6%5D=7&paperTypes%5B7%5D=8&paperTypes%5B8%5D=9&showTraded=false&withBestLimits=false');
 const mw=(await r0.json()).marketwatch;
 const op=mw.filter(x=>(x.lvc||'').includes('اختيار'));
 const byName={},byIsin={};
 for(const x of mw){ if(/اختيار/.test(x.lvc||''))continue; byName[nz(x.lva)]=x; const id=x.insID||'';
  if(/^IR[OT][1-7]/.test(id)&&!/ح$/.test(x.lva||'')){const k=id.slice(4,8); if(!byIsin[k]||/0001$/.test(id)) byIsin[k]=x;} }
 const fmt=new Intl.DateTimeFormat('en-u-ca-persian',{year:'numeric',month:'numeric',day:'numeric',timeZone:'UTC'});
 const now=new Date(Date.now()+3.5*3600e3); const today=Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate());
 const j2g={};for(let i=-10;i<700;i++){const d=new Date(today+i*864e5);const p=Object.fromEntries(fmt.formatToParts(d).map(q=>[q.type,q.value]));
  j2g[`${p.year}/${String(p.month).padStart(2,'0')}/${String(p.day).padStart(2,'0')}`]=+d;}
 const re=/^اختیار\s*([خف])\s*(.+)-(\d+)-(\d{8}|\d{2,4}\/\d{2}\/\d{2})$/;
 const cov={total:op.length,unparsed:0,noUnd:0,noDate:0,expired:0};const P=[];
 for(const x of op){const m=re.exec(nz(x.lvc)); if(!m){cov.unparsed++;continue;}
  let d=m[4]; if(/^\d{8}$/.test(d)) d=d.slice(0,4)+'/'+d.slice(4,6)+'/'+d.slice(6); else if(d.length===8) d='14'+d;
  const u=byName[m[2].trim()]||byIsin[(x.insID||'').slice(4,8)]; if(!u){cov.noUnd++;continue;}
  const ed=j2g[d]; if(!ed){cov.noDate++;continue;} const dte=Math.round((ed-today)/864e5); if(dte<1){cov.expired++;continue;}
  P.push({sym:nz(x.lva),type:m[1]==='خ'?'call':'put',und:nz(u.lva),K:+m[3],exp:d,dte,S:u.pcl,uCode:u.insCode,prem:x.pcl,ask:x.pmo,bid:x.pmd,trades:x.ztt||0,val:x.qtc||0});}
 cov.usable=P.length;
 // نرخ بدون ریسک‌ِ ضمنی: میانه‌ی برابری کال/پوت در جفت‌های پرمعامله (همان روش گزارش آپشن)
 const mp={};for(const x of P){const k=x.uCode+'|'+x.K+'|'+x.exp;(mp[k]=mp[k]||{})[x.type]=x;}
 const rs=[];for(const k in mp){const c=mp[k].call,p=mp[k].put;if(c&&p&&c.trades>=30&&p.trades>=30&&c.dte>=14&&c.prem>0&&p.prem>0){const pv=c.S-(c.prem-p.prem);if(pv>0&&pv<c.K)rs.push(Math.log(c.K/pv)/(c.dte/365));}}
 rs.sort((a,b)=>a-b);
 if(rs.length<5) return JSON.stringify({error:'rate_pairs_too_few',pairs:rs.length,cov});
 const r=rs[Math.floor(rs.length/2)];
 const ov=await (await fetch('https://cdn.tsetmc.com/api/MarketData/GetMarketOverview/1')).json();
 const date=ov.marketOverview.marketActivityDEven;
 const r2=v=>Math.round(v*100)/100;
 const L=P.filter(p=>p.trades>=30&&p.val>=5e9&&p.dte>=14&&p.S>0&&p.bid>0&&p.ask>0&&p.ask/p.bid-1<=0.08);
 const g={};for(const p of L){const k=p.uCode+'|'+p.exp;(g[k]=g[k]||{und:p.und,S:p.S,exp:p.exp,dte:p.dte,calls:[],puts:[]})[p.type==='call'?'calls':'puts'].push(p);}
 const out={married:[],collar:[],bullcall:[],bearput:[],straddle:[],calendar:[],parity:[]};
 const pc=(v,b)=>r2(v/b*100);
 for(const k in g){const G=g[k],S=G.S,rf=Math.exp(r*G.dte/365)-1;
  for(const p of G.puts){ // پوت محافظ
   if(p.K<0.85*S||p.K>1.05*S)continue; const cost=S+p.ask, ml=(cost-p.K)/cost;
   out.married.push({und:G.und,exp:G.exp,dte:G.dte,S,put:p.sym,K:p.K,pr:p.ask,ins:pc(p.ask,S),maxLoss:r2(ml*100),be:pc(p.ask,S)});}
  for(const p of G.puts)for(const c of G.calls){ // کالر
   if(p.K>=S||c.K<=S||p.K<0.85*S||c.K>1.2*S)continue; const net=p.ask-c.bid, cost=S+net;
   const ml=(cost-p.K)/cost, mg=(c.K-cost)/cost; if(mg<=0)continue;
   out.collar.push({und:G.und,exp:G.exp,dte:G.dte,S,put:p.sym,call:c.sym,Kp:p.K,Kc:c.K,net,maxLoss:r2(ml*100),maxGain:r2(mg*100),rr:r2(mg/Math.max(ml,0.005)),rf:r2(rf*100)});}
  for(const a of G.calls)for(const b of G.calls){ // اسپرد کال صعودی
   if(b.K<=a.K||a.K<0.9*S||b.K>1.3*S)continue; const d=a.ask-b.bid; if(d<=0.1*(b.K-a.K)||d>=b.K-a.K)continue;
   const mp=b.K-a.K-d; out.bullcall.push({und:G.und,exp:G.exp,dte:G.dte,S,buy:a.sym,sell:b.sym,K1:a.K,K2:b.K,debit:d,maxLoss:pc(d,S),maxGain:pc(mp,S),rr:r2(mp/d),be:r2((a.K+d)/S*100-100)});}
  for(const a of G.puts)for(const b of G.puts){ // اسپرد پوت نزولی: بخر K بالاتر، بفروش K پایین‌تر
   if(b.K>=a.K||a.K>1.1*S||b.K<0.7*S)continue; const d=a.ask-b.bid; if(d<=0.1*(a.K-b.K)||d>=a.K-b.K)continue;
   const mp=a.K-b.K-d; out.bearput.push({und:G.und,exp:G.exp,dte:G.dte,S,buy:a.sym,sell:b.sym,K1:a.K,K2:b.K,debit:d,maxLoss:pc(d,S),maxGain:pc(mp,S),rr:r2(mp/d),be:r2(100-(a.K-d)/S*100)});}
  for(const c of G.calls)for(const p of G.puts){ // استرادل/استرنگل (خرید)
   if(Math.abs(c.K/S-1)>0.1||Math.abs(p.K/S-1)>0.1||p.K>c.K)continue; const cost=c.ask+p.ask;
   const up=(c.K+cost)/S-1, dn=1-(p.K-cost)/S;
   out.straddle.push({und:G.und,exp:G.exp,dte:G.dte,S,call:c.sym,put:p.sym,Kc:c.K,Kp:p.K,kind:c.K===p.K?'استرادل':'استرنگل',cost:pc(cost,S),up:r2(up*100),dn:r2(dn*100)});}
  for(const p of G.calls){ // کانورژن (آربیتراژ برابری): سهم + پوت خرید + کال فروش
   const q=G.puts.find(x=>x.K===p.K); if(!q)continue; const cost=S+q.ask-p.bid; if(cost<=0)continue;
   const prof=(p.K-cost)/cost; out.parity.push({und:G.und,exp:G.exp,dte:G.dte,S,K:p.K,call:p.sym,put:q.sym,cost,profit:r2(prof*100),rf:r2(rf*100),edge:r2((prof-rf)*100),ann:r2(prof*365/G.dte*100)});}
 }
 // اسپرد تقویمی: کال هم‌قیمت اعمال، سررسید نزدیک‌تر فروخته و دورتر خریده شود
 const bu={};for(const p of L)if(p.type==='call'){const k=p.uCode+'|'+p.K;(bu[k]=bu[k]||[]).push(p);}
 for(const k in bu){const a=bu[k].sort((x,y)=>x.dte-y.dte);for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++){
  const n=a[i],f=a[j]; if(Math.abs(n.K/n.S-1)>0.1||f.dte-n.dte<14)continue; const d=f.ask-n.bid; if(d<=0)continue;
  out.calendar.push({und:n.und,S:n.S,K:n.K,near:n.sym,far:f.sym,dteN:n.dte,dteF:f.dte,debit:d,maxLoss:pc(d,n.S),carry:pc(n.bid,f.ask)});}}
 const top=(a,f,n=2)=>a.sort(f).slice(0,n);
 const res={date,cov,rate:Math.round(r*100),ratePairs:rs.length,eligible:L.length,
  married:top(out.married,(a,b)=>a.maxLoss-b.maxLoss),
  collar:top(out.collar.filter(x=>x.maxLoss<=10),(a,b)=>b.rr-a.rr),
  bullcall:top(out.bullcall.filter(x=>x.be<=10),(a,b)=>b.rr-a.rr),
  bearput:top(out.bearput.filter(x=>x.be<=10),(a,b)=>b.rr-a.rr),
  straddle:top(out.straddle,(a,b)=>(a.up+a.dn)-(b.up+b.dn)),
  calendar:top(out.calendar,(a,b)=>b.carry-a.carry),
  parity:top(out.parity.filter(x=>x.edge>0),(a,b)=>b.edge-a.edge),
  nParity:out.parity.length,nParityBeat:out.parity.filter(x=>x.edge>0).length};
 return JSON.stringify(res);
}
