// غربال «کاورد کال ایران» — روی tsetmc.com با browser_evaluate اجرا شود. خروجی: رشته‌ی JSON فشرده.
// استراتژی: سهم پایه را بخر و کال همان سهم را بفروش (پریمیوم = بهترین قیمت خرید آپشن، یعنی واقع‌بینانه).
// برای هر کال نقدشونده: بازده اگر سهم تا سررسید ثابت بماند، سقف سود، میزان محافظت و مقایسه با نرخ بدون ریسک.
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
 const C=P.filter(p=>p.type==='call'&&p.trades>=30&&p.val>=5e9&&p.dte>=14&&p.S>0&&p.bid>0&&p.ask>0&&p.ask/p.bid-1<=0.08).map(p=>{
  const intr=Math.max(p.S-p.K,0), tv=p.bid-intr;
  const flat=tv/p.S, maxr=(p.K+p.bid-p.S)/p.S, rf=Math.exp(r*p.dte/365)-1;
  return {sym:p.sym,und:p.und,K:p.K,exp:p.exp,dte:p.dte,S:p.S,bid:p.bid,ask:p.ask,trades:p.trades,
   flat:r2(flat*100),maxr:r2(maxr*100),prot:r2(p.bid/p.S*100),rf:r2(rf*100),ann:r2(flat*365/p.dte*100),
   itm:r2((p.S/p.K-1)*100)};}).filter(x=>x.flat>0);
 C.sort((a,b)=>b.ann-a.ann);
 const beat=C.filter(x=>x.flat>x.rf);
 return JSON.stringify({date,cov,rate:Math.round(r*100),ratePairs:rs.length,eligible:C.length,nBeat:beat.length,
  beat:beat.slice(0,5),best:C.slice(0,3)});
}
