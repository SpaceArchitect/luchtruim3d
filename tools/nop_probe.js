// #12 verkenning stap 2 (11 dec): een EAUP/EUUP-regel openen; welke RPC levert de inhoud, staan EH-gebieden erin? Alleen lezen.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});const reqs=[];const log=s=>fs.appendFileSync('probe/nop.txt',s+'\n');
p.on('request',r=>{if(/eaup/i.test(r.url()))reqs.push('REQ '+r.url()+' BODY '+(r.postData()||'').slice(0,900))});
p.on('response',async r=>{if(/eaup/i.test(r.url())){try{const t=await r.text();reqs.push('RESP '+t.length+' '+t.slice(0,1500));fs.writeFileSync('probe/resp_'+reqs.length+'.txt',t);}catch(e){}}});
try{await p.goto('https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html',{waitUntil:'networkidle',timeout:90000});}catch(e){log('GOTO '+e.message)}
await p.waitForTimeout(8000);
const cands=p.locator('text=/^E?UUP$|^EAUP$/');log('kandidaten '+await cands.count());
for(let i=0;i<Math.min(2,await cands.count());i++){try{await cands.nth(i).dblclick({timeout:5000});await p.waitForTimeout(10000);await p.screenshot({path:'probe/nop_row'+i+'.png'});
 const t=await p.evaluate(()=>document.body.innerText);log('== NA KLIK '+i+'\n'+t.split('\n').filter(l=>/EH|Netherlands|RSA|TRA|TSA|Valid/.test(l)).slice(0,80).join('\n'));
 const pages=b.contexts()[0].pages();log('tabs '+pages.length);for(const q of pages.slice(1)){await q.waitForTimeout(5000);log('TAB '+q.url());log((await q.evaluate(()=>document.body.innerText)).slice(0,3000));await q.screenshot({path:'probe/nop_tab'+i+'.png'});}}catch(e){log('klik '+i+' '+e.message)}}
log('== EAUP-VERKEER\n'+reqs.join('\n'));await b.close();})();
