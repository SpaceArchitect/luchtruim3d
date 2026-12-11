// #12 (Christian 9 dec: ophalen mag nu, tonen vanaf 23 dec): EAUP/EUUP uit de publieke NOP van EUROCONTROL, alleen EH-regels.
// Opent het portaal headless (GWT, geen API), klikt het EAUP van vandaag/morgen en de nieuwste EUUP aan en leest de tabel 'RSA Allocations' uit de DOM.
// Uitvoer: aup/<WEF-datum>_<type>_<released>.json + aup/latest.json. Bron, geldig, uitgegeven en opgehaald staan erin (CLAUDE.md grens 1).
// Breekt het portaal (geen tabel, geen kolomkoppen, nul regels), dan exit 2: de Action wordt rood (vangnet tegen stil breken).
const {chromium}=require('playwright');const fs=require('fs');
const URL0='https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html';
const pad=n=>String(n).padStart(2,'0'),dmy=d=>pad(d.getUTCDate())+'/'+pad(d.getUTCMonth()+1)+'/'+d.getUTCFullYear();
(async()=>{fs.mkdirSync('aup',{recursive:true});const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});
 await p.goto(URL0,{waitUntil:'networkidle',timeout:120000}).catch(e=>console.log('goto',e.message));await p.waitForTimeout(8000);
 // de tabel European AUP/UUP: rijen [type, WEF, TIL]
 const list=await p.evaluate(()=>[...document.querySelectorAll('tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim())).filter(c=>c.length===3&&/^E?[AU]UP$/.test(c[0])&&/^\d\d\/\d\d\/\d{4} \d\d:\d\d$/.test(c[1])));
 console.log('AUP/UUP-lijst',list.length);if(!list.length){console.log('FOUT: geen AUP/UUP-lijst');process.exit(2);}
 const now=new Date(),tom=new Date(now.getTime()+864e5),want=[];
 for(const day of [dmy(now),dmy(tom)]){const ea=list.find(r=>r[0]==='EAUP'&&r[1].startsWith(day));if(ea)want.push(ea);}
 const eu=list.find(r=>r[0]==='EUUP'&&r[1].startsWith(dmy(now)));if(eu)want.push(eu);/* de lijst staat nieuwste eerst */
 const out=[];
 for(const [type,wef] of want){const lnk=p.getByText(wef,{exact:true}).first();
  try{const [q]=await Promise.all([p.context().waitForEvent('page',{timeout:30000}),lnk.click({timeout:10000})]);
   await q.waitForLoadState('networkidle',{timeout:60000}).catch(()=>{});
   let r=null;for(let k=0;k<20&&!(r&&r.rows.length);k++){await q.waitForTimeout(2000);r=await q.evaluate(()=>{const T=[...document.querySelectorAll('tr')].map(tr=>[...tr.children].map(td=>td.innerText.replace(/\s+/g,' ').trim()));
     const kv=k=>{const row=T.find(c=>c[0]===k);return row?row[1]:null};const h=T.find(c=>c.includes('MNM FL')&&c.includes('UNT')&&c.includes('WEF'));if(!h)return {err:'geen kolomkoppen',rows:[]};
     const ix=n=>h.indexOf(n),rows=T.filter(c=>c.length>=h.length-1&&/^EH[A-Z0-9]{2,}$/.test(c[ix('RSA')]||'')).map(c=>({rsa:c[ix('RSA')],notam:c[ix('NOTAM')]||'',remark:c[ix('REMARK')]||'',loFL:c[ix('MNM FL')]||'',hiFL:c[ix('MAX FL')]||'',loFT:c[ix('MNM FT')]||'',hiFT:c[ix('MAX FT')]||'',wef:c[ix('WEF')]||'',til:c[ix('UNT')]||''}));
     return {type:kv('Type'),validWEF:kv('Valid WEF'),validTIL:kv('Valid TIL'),released:kv('Released On'),rows};});}
   await q.close();if(!r||r.err||!r.rows.length){console.log('FOUT',type,wef,r&&r.err);continue;}
   const rec={bron:'EUROCONTROL NOP publiek portaal ('+URL0+')',type:r.type||type,geldigVan:r.validWEF,geldigTot:r.validTIL,uitgegeven:r.released,opgehaald:new Date().toISOString(),tijdzone:'UTC',
     let_op:'Alleen voor educatie. Niet gepland ≠ vrij: een gebied kan alsnog actief worden via EUUP/NOTAM. LVNL/AIP is leidend.',rsa:r.rows};
   const f='aup/'+r.validWEF.slice(0,10).split('/').reverse().join('-')+'_'+rec.type+'_'+(r.released||'').replace(/\D/g,'')+'.json';
   fs.writeFileSync(f,JSON.stringify(rec,null,1));out.push(f);console.log(f,rec.rsa.length,'EH-regels');}catch(e){console.log('FOUT',type,wef,e.message);}}
 await b.close();if(!out.length){console.log('FOUT: niets opgehaald');process.exit(2);}
 fs.writeFileSync('aup/latest.json',JSON.stringify({opgehaald:new Date().toISOString(),bestanden:out},null,1));})();
