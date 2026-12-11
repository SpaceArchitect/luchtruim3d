// #12 verkenning stap 2 (11 dec): een EAUP/EUUP-regel openen; welke RPC levert de inhoud, staan EH-gebieden erin? Alleen lezen.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});const reqs=[];const log=s=>fs.appendFileSync('probe/nop.txt',s+'\n');
p.on('request',r=>{if(/eaup/i.test(r.url()))reqs.push('REQ '+r.url()+' BODY '+(r.postData()||'').slice(0,900))});
p.on('response',async r=>{if(/eaup/i.test(r.url())){try{const t=await r.text();reqs.push('RESP '+t.length+' '+t.slice(0,1500));fs.writeFileSync('probe/resp_'+reqs.length+'.txt',t);}catch(e){}}});
try{await p.goto('https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html',{waitUntil:'networkidle',timeout:90000});}catch(e){log('GOTO '+e.message)}
await p.waitForTimeout(8000);
const ctx=p.context();ctx.on('page',async q=>{log('NIEUW VENSTER '+q.url());});
const row=p.locator('tr:has(td:text-is("EAUP"))').first();log('EAUP-rijen '+await p.locator('tr:has(td:text-is("EAUP"))').count());
try{const a=row.locator('a, .gwt-Anchor, [class*=link], td >> nth=1').first();log('link: '+(await a.textContent()));await a.click({timeout:8000});}catch(e){log('klik '+e.message)}
await p.waitForTimeout(15000);await p.screenshot({path:'probe/nop_eaup_open.png',fullPage:false});
for(const q of ctx.pages()){log('== PAGINA '+q.url());const t=await q.evaluate(()=>document.body.innerText);log(t.split('\n').filter(l=>/EH|Netherlands|RSA|EAUP|Valid|TRA|TSA/.test(l)).slice(0,120).join('\n'));if(q!==p){await q.screenshot({path:'probe/nop_popup.png'});fs.writeFileSync('probe/popup.txt',t);}}
log('== EAUP-VERKEER\n'+reqs.join('\n'));await b.close();})();
