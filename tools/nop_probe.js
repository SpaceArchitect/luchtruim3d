// #12 verkenning (11 dec): wat laadt de publieke NOP (GWT-app) en waar staat het EAUP? Alleen lezen, één bezoek, niets tonen in de app.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});const reqs=[];
p.on('request',r=>{if(!/\.(png|gif|jpg|css|woff2?)(\?|$)/.test(r.url()))reqs.push(r.method()+' '+r.url()+(r.postData()?' BODY '+r.postData().slice(0,600):''))});
const log=s=>fs.appendFileSync('probe/nop.txt',s+'\n');
for(const u of ['https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html']){
 try{await p.goto(u,{waitUntil:'networkidle',timeout:90000});}catch(e){log('GOTO '+e.message)}
 await p.waitForTimeout(8000);await p.screenshot({path:'probe/nop_home.png'});
 log('== TEXT\n'+(await p.evaluate(()=>document.body.innerText)).slice(0,6000));
 const links=await p.evaluate(()=>[...document.querySelectorAll('a,[role=button],button,div.gwt-Label,span')].map(e=>e.textContent.trim()).filter(t=>/AUP|UUP|airspace|Airspace/.test(t)).slice(0,60));log('== AUP-elementen\n'+links.join('\n'));
 for(const t of ['EAUP','AUP/UUP','Airspace Use Plans','Airspace']){const el=p.getByText(t,{exact:false}).first();if(await el.count()){log('KLIK '+t);try{await el.click({timeout:5000});await p.waitForTimeout(8000);await p.screenshot({path:'probe/nop_'+t.replace(/\W/g,'')+'.png'});log((await p.evaluate(()=>document.body.innerText)).slice(0,4000));}catch(e){log('klik mislukt '+e.message)}break;}}
}
log('== VERZOEKEN\n'+reqs.slice(0,200).join('\n'));await b.close();})();
