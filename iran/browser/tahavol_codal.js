// «تحول بنیادی» — مرحله‌ی کدال. با browser_run_code_unsafe روی https://www.codal.ir/ اجرا شود.
// قبلش: window.name = محتوای data/tahavol/request.json  ← {since:"1405/09/01", done:[...], max:60}
// خروجی در window.__th (status: running | done | blocked). با اولین ۴۲۹ متوقف می‌شود؛ خطای ۵xx یک گزارش را تا ۲ بار رد می‌کند و ادامه می‌دهد. حلقه نزن.
async (page) => {
  const req = JSON.parse(await page.evaluate(() => window.name));
  await page.evaluate(() => { window.__th = {status:'listing', done:0, total:0, res:[], pending:[], err:[], newest:null}; });
  const parseFn = (h) => {
    const FA='۰۱۲۳۴۵۶۷۸۹';
    const norm=s=>(s==null?'':String(s)).replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/‌/g,' ').replace(/\s+/g,' ').trim();
    const ns=s=>norm(s).replace(/ /g,'');
    const num=s=>{if(s==null)return null;let x=norm(s).replace(/[۰-۹]/g,c=>FA.indexOf(c)).replace(/[,٬ ]/g,'');let neg=false;
      if(x.startsWith('(')&&x.endsWith(')')){neg=true;x=x.slice(1,-1);}if(x.startsWith('-')&&x.length>1){neg=true;x=x.slice(1);}
      if(!/^\d+(\.\d+)?$/.test(x))return null;const v=parseFloat(x);return neg?-v:v;};
    const doc=new DOMParser().parseFromString(h,'text/html');
    for(const tb of doc.querySelectorAll('table')){const t=ns(tb.textContent);if(!t.startsWith('شرح')||!t.includes('درصدتغییر'))continue;
      const rows=[...tb.querySelectorAll('tr')].map(tr=>[...tr.children].filter(c=>/^(TD|TH)$/.test(c.tagName)).map(c=>norm(c.textContent)));
      const find=re=>rows.find(r=>r.length>=3&&re.test(ns(r[0]))&&num(r[1])!=null);
      const np=find(/^سود\(زیان\)خالص$/); if(!np)continue;
      const rev=find(/^(درآمدهایعملیاتی|فروشخالص|درآمدعملیاتی|جمعدرآمدهایعملیاتی)/);
      const op=find(/^سود\(زیان\)عملیاتی$/);
      const o={np_cur:num(np[1]),np_prev:num(np[2]),np_pct:num(np[np.length-1])};
      if(rev){o.rev_cur=num(rev[1]);o.rev_prev=num(rev[2]);}
      if(op){o.op_cur=num(op[1]);o.op_prev=num(op[2]);}
      return o;}
    return null;
  };
  (async () => {
    const FAd='۰۱۲۳۴۵۶۷۸۹';
    const en=s=>(s||'').replace(/[۰-۹]/g,c=>FAd.indexOf(c));
    const fix=s=>(s||'').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/\s+/g,' ').trim();
    const sleep=ms=>new Promise(r=>setTimeout(r,ms));
    let blocked=false, serverErr=0; const letters=[];
    try {
      for (const state of [0,1]) {            // 0 = بورس تهران، 1 = فرابورس
        for (let pg=1; pg<=25 && !blocked; pg++) {
          const out = await page.evaluate(async ([state,pg]) => {
            const u='https://search.codal.ir/api/search/v2/q?Audited=true&AuditorRef=-1&Category=1&Childs=false&CompanyState='+state+'&CompanyType=-1&Consolidatable=true&IsNotAudited=false&Length=-1&LetterType=6&Mains=true&NotAudited=true&NotConsolidatable=true&Publisher=false&TracingNo=-1&search=true&PageNumber='+pg;
            const r=await fetch(u); if(r.status!==200) return {status:r.status};
            try { return {status:200, L:(await r.json()).Letters}; } catch(e) { return {status:'nonjson'}; }
          }, [state,pg]);
          if (out.status!==200) { blocked=true; await page.evaluate(e=>window.__th.err.push(e), 'list:'+out.status); break; }
          let older=false;
          for (const l of out.L) {
            const pub=en(l.PublishDateTime);
            if (pub.slice(0,10) < req.since) { older=true; continue; }
            letters.push({id:String(l.TracingNo), sym:fix(l.Symbol), name:fix(l.CompanyName), title:fix(l.Title), pub, excel:l.ExcelUrl,
              url:l.Url?('https://www.codal.ir'+l.Url):'', market:state===0?'بورس':'فرابورس'});
          }
          if (older || !out.L.length) break;
          await sleep(3000);
        }
      }
      // هر نماد: جدیدترین دوره؛ تلفیقی و اصلاحیه مقدم
      const best={};
      for (const l of letters) {
        const per=en((l.title.match(/منتهی به\s*([۰-۹0-9]{4}\/[۰-۹0-9]{2}\/[۰-۹0-9]{2})/)||[])[1]);
        if (!l.excel || !per || per < '1405/01/01' || /[?&]ct=5(&|$)/.test(l.url) /* صندوق‌ها */ || /\(\s*شرکت[^)]*\)\s*$/.test(l.title)) continue;
        l.period=per; l.consolidated=/تلفیقی/.test(l.title); l.audited=!/حسابرسی نشده/.test(l.title);
        const k=l.sym, b=best[k];
        const key=x=>x.period+(x.consolidated?'1':'0')+x.pub;
        if (!b || key(l)>key(b)) best[k]=l;
      }
      const done=new Set(req.done||[]);
      const todo=Object.values(best).filter(l=>!done.has(l.id)).sort((a,b)=>b.pub.localeCompare(a.pub));
      const batch=todo.slice(0, req.max||60), rest=todo.slice(req.max||60);
      const newest=letters.map(l=>l.pub).sort().pop()||null;
      await page.evaluate(([n,nw,rest])=>{Object.assign(window.__th,{status:'running',total:n,newest:nw});window.__th.pending.push(...rest);},
        [batch.length,newest,rest.map(l=>({id:l.id,pub:l.pub}))]);
      for (const l of batch) {
        let rec=null;
        if (!blocked) try {
          let r=await page.context().request.get(l.excel,{timeout:90000});
          // خطای سرور (۵xx) یعنی محدودیت نیست: یک دقیقه صبر، یک بار دیگر؛ اگر باز ۵xx بود این گزارش می‌ماند برای بعد و بقیه ادامه می‌یابد.
          // بعد از ۳ خطای سرور یا هر ۴۲۹/۴۰۳ مثل قبل متوقف می‌شود.
          if (r.status()>=500) { await sleep(60000); r=await page.context().request.get(l.excel,{timeout:90000}); }
          if (r.status()>=500 && ++serverErr<3) { await page.evaluate(e=>window.__th.err.push(e), l.sym+':excel'+r.status()+':skip'); }
          else if (r.status()!==200) { blocked=true; await page.evaluate(e=>window.__th.err.push(e), l.sym+':excel'+r.status()); }
          else { const p=await page.evaluate(parseFn, await r.text()); const {excel,...meta}=l; rec={...meta,...(p||{none:'no_table'})}; }
        } catch(e) { await page.evaluate(x=>window.__th.err.push(x), l.sym+':'+String(e).slice(0,80)); }
        await page.evaluate(([rec,p])=>{const t=window.__th; if(rec){t.res.push(rec);}else{t.pending.push(p);} t.done++;},[rec,{id:l.id,pub:l.pub}]);
        if (!blocked) await sleep(12000);
      }
    } catch(e) { await page.evaluate(x=>window.__th.err.push(x), String(e).slice(0,150)); }
    await page.evaluate(b=>{window.__th.status=b?'blocked':'done';}, blocked);
  })();
  return 'started';
}
