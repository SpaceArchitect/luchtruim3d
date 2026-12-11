// #12 verkenning stap 2 (11 dec): een EAUP/EUUP-regel openen; welke RPC levert de inhoud, staan EH-gebieden erin? Alleen lezen.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});const reqs=[];const log=s=>fs.appendFileSync('probe/nop.txt',s+'\n');
p.on('request',r=>{if(/eaup|aup/i.test(r.url()))reqs.push('REQ '+r.url()+' BODY '+(r.postData()||'').slice(0,900))});
p.on('response',async r=>{if(/eaup/i.test(r.url())){try{const t=await r.text();reqs.push('RESP '+t.length+' '+t.slice(0,1500));fs.writeFileSync('probe/resp_'+reqs.length+'.txt',t);}catch(e){}}});
try{await p.goto('https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html',{waitUntil:'networkidle',timeout:90000});}catch(e){log('GOTO '+e.message)}
await p.waitForTimeout(8000);
const ctx=p.context();const d=new Date(),day=String(d.getUTCDate()).padStart(2,'0')+'/'+String(d.getUTCMonth()+1).padStart(2,'0')+'/'+d.getUTCFullYear();
const lnk=p.getByText(day+' 06:00',{exact:true}).first();log('EAUP-link '+day+' '+await lnk.count());
try{const [q]=await Promise.all([ctx.waitForEvent('page',{timeout:30000}),lnk.click({timeout:8000})]);
 q.on('request',r=>reqs.push('POPREQ '+r.method()+' '+r.url()+' '+(r.postData()||'').slice(0,700)));
 q.on('response',async r=>{if(r.request().method()==='POST'){try{const t=await r.text();fs.writeFileSync('probe/pop_'+reqs.length+'.txt',t);reqs.push('POPRESP '+t.length);}catch(e){}}});
 await q.waitForLoadState('networkidle',{timeout:60000}).catch(()=>{});await q.waitForTimeout(20000);log('== POPUP '+q.url());const t=await q.evaluate(()=>document.body.innerText);fs.writeFileSync('probe/popup.txt',t);
 log(t.split('\n').filter(l=>/EH|Netherlands|RSA|Valid|TRA|TSA/.test(l)).slice(0,150).join('\n'));await q.screenshot({path:'probe/nop_popup.png',fullPage:true});}catch(e){log('popup '+e.message)}
log('== EAUP-VERKEER\n'+reqs.join('\n'));await b.close();})();
