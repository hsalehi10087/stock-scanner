() => {
// سه غربال قیمتی روی همان داده‌ی screen_stage1.js (IR.cache: قیمت تعدیل‌شده و حجم ۵۲۰ روز اخیر هر سهم). فقط محاسبه؛ داده‌ی تازه‌ای نمی‌سازد.
if(!window.IR||!IR.cache||IR.status!=='tech_done')return {error:'ابتدا screen_stage1.js را اجرا کن و صبر کن status=tech_done شود'};
const pct=(a,p)=>{const s=[...a].sort((x,y)=>x-y);return s[Math.min(s.length-1,Math.floor(p*(s.length-1)))];};
const avg=a=>a.reduce((x,y)=>x+y,0)/a.length;
const r1=x=>Math.round(x*1000)/10;
const out={flat1y:[],up1m:[],dormant:[]};let liquid=0;
const W1=245,W3=63,M=22;
for(const [code,o] of Object.entries(IR.cache)){
 const {c,vol,val,dates,raw}=o.A;const n=c.length-1;if(n<W1+5)continue;
 const tv=val.slice(-20).sort((a,b)=>a-b)[10];if(!(tv>=5e9))continue; // میانه‌ی ارزش معاملات ۲۰ روز ≥ ۵ میلیارد ریال
 liquid++;
 const base={code,sym:o.sym,name:o.name,last:raw[n],date:dates[n],tv:Math.round(tv)};
 // ۱) یک سال روی یک محدوده‌ی ثابت: ۸۰٪ میانی قیمت‌های ۲۴۵ روز اخیر در بازه‌ی ≤۴۰٪ و تغییر خالص یک‌ساله ≤۲۰٪
 const s1=c.slice(n-W1+1);const p10=pct(s1,0.1),p90=pct(s1,0.9),net1=c[n]/c[n-W1]-1;const mx=Math.max(...s1),mn=Math.min(...s1);
 if(p10>0&&p90/p10<=1.4&&Math.abs(net1)<=0.2&&mx/mn<=1.8)
  out.flat1y.push({...base,lo:Math.round(p10),hi:Math.round(p90),band:r1(p90/p10-1),net:r1(net1)});
 // ۲) رشد یک‌ماهه >۲۰٪ که تازه شروع شده: قبل از آن (۴ ماه پیشین به ماه اخیر) خنثی بوده و قیمت هنوز نزدیک بیشینه‌ی ماه است
 const r22=c[n]/c[n-M]-1,r5=c[n]/c[n-5]-1;const pre=c.slice(n-90,n-M+1);const pp10=pct(pre,0.1),pp90=pct(pre,0.9);
 const prior=c[n-M]/c[n-90]-1;const hi22=Math.max(...c.slice(n-M+1));
 if(r22>=0.2&&prior<=0.1&&pp10>0&&pp90/pp10<=1.3&&c[n]>=0.92*hi22)
  out.up1m.push({...base,r22:r1(r22),r5:r1(r5),prior:r1(prior),volx:+(avg(vol.slice(-M))/Math.max(1,avg(vol.slice(n-90,n-M+1)))).toFixed(1)});
 // ۳) ~۳ ماه رشد نکرده (تغییر ≤۱۰٪ و بازه‌ی ≤۲۵٪) ولی حجم ۵ روز اخیر ≥۲ برابر میانگین ۶۰ روز قبل از آن
 else{const s3=c.slice(n-W3+1);const q10=pct(s3,0.1),q90=pct(s3,0.9),net3=c[n]/c[n-W3]-1;
  const vb=avg(vol.slice(n-64,n-4)),vn=avg(vol.slice(-5));
  if(q10>0&&q90/q10<=1.25&&Math.abs(net3)<=0.1&&vb>0&&vn>=2*vb&&Math.abs(r5)<=0.15)
   out.dormant.push({...base,net3:r1(net3),band:r1(q90/q10-1),volx:+(vn/vb).toFixed(1),r5:r1(r5)});}
}
out.flat1y.sort((a,b)=>a.band-b.band);out.up1m.sort((a,b)=>b.r22-a.r22);out.dormant.sort((a,b)=>b.volx-a.volx);
out.meta={liquid,date:Object.values(IR.cache).map(o=>o.A.dates[o.A.dates.length-1]).sort().pop(),counts:{flat1y:out.flat1y.length,up1m:out.up1m.length,dormant:out.dormant.length}};
window.name=JSON.stringify({syms:out.flat1y.slice(0,30).map(x=>x.sym)}); // ورودی codal_growth.js (تنگ‌ترین ۳۰ تا)
return out;}
