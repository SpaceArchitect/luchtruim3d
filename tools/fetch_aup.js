// #12 (Christian 9 dec: ophalen mag nu, tonen vanaf 23 dec): EAUP/EUUP uit de publieke NOP van EUROCONTROL, alleen EH-regels.
// Opent het portaal headless (GWT, geen API), klikt het EAUP van vandaag/morgen en de nieuwste EUUP aan en leest de tabel 'RSA Allocations' uit de DOM.
// Uitvoer: aup/<WEF-datum>_<type>_<released>.json + aup/latest.json. Bron, geldig, uitgegeven en opgehaald staan erin (CLAUDE.md grens 1).
// Breekt het portaal (geen tabel, geen kolomkoppen, nul regels), dan exit 2: de Action wordt rood (vangnet tegen stil breken).
const {chromium}=process.argv[2]==='--test'?{}:require('playwright');const fs=require('fs');
const URL0='https://www.public.nm.eurocontrol.int/PUBPORTAL/gateway/spec/index.html';
const pad=n=>String(n).padStart(2,'0'),dmy=d=>pad(d.getUTCDate())+'/'+pad(d.getUTCMonth()+1)+'/'+d.getUTCFullYear();
/* #12 (23 dec): welke plannen? Een plan loopt van 06:00 tot 06:00 UTC. Vroeger: 'vandaag' en 'morgen' op datum, dus tussen 00:00 en 06:00 UTC ontbrak het plan dat dan geldt (dat van gisteren).
   Nu: het EAUP dat nu geldt, het EAUP dat daarna komt (staat er 's middags al: dan is het de volgende ochtend om 06:00 UTC meteen geldig, ook als GitHub de ochtendronde overslaat) en van allebei de nieuwste EUUP. */
const ts=w=>{const m=/^(\d\d)\/(\d\d)\/(\d{4}) (\d\d):(\d\d)$/.exec(w);return m?Date.UTC(+m[3],+m[2]-1,+m[1],+m[4],+m[5]):NaN;};
const dagVan=t=>Math.floor((t-6*36e5)/864e5);/* plandag: begint om 06:00 UTC */
function kies(list,nu){const D=dagVan(nu),w=[];for(const d of [D,D+1])for(const type of ['EAUP','EUUP']){const r=list.filter(r=>r[0]===type&&dagVan(ts(r[1]))===d).sort((a,b)=>ts(b[1])-ts(a[1]))[0];if(r)w.push(r);}return w;}
if(process.argv[2]==='--test'){const ok=(n,a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b)){console.log('FOUT',n,JSON.stringify(a));process.exit(1);}},T=(d,h,m=0)=>Date.UTC(2026,11,d,h,m);
 const L=[['EUUP','23/12/2026 12:00','24/12/2026 06:00'],['EUUP','23/12/2026 09:00','24/12/2026 06:00'],['EAUP','24/12/2026 06:00','25/12/2026 06:00'],['EAUP','23/12/2026 06:00','24/12/2026 06:00'],['EAUP','22/12/2026 06:00','23/12/2026 06:00']],k=t=>kies(L,t).map(r=>r[0]+' '+r[1].slice(0,2)+' '+r[1].slice(11,13));
 ok('middag',k(T(23,14)),['EAUP 23 06','EUUP 23 12','EAUP 24 06']);ok('na middernacht',k(T(24,2)),['EAUP 23 06','EUUP 23 12','EAUP 24 06']);ok('vlak na de wissel',k(T(24,6,1)),['EAUP 24 06']);ok('vlak ervoor',k(T(23,5,59)),['EAUP 22 06','EAUP 23 06','EUUP 23 12']);console.log('test ok');process.exit(0);}
(async()=>{fs.mkdirSync('aup',{recursive:true});const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});
 await p.goto(URL0,{waitUntil:'networkidle',timeout:120000}).catch(e=>console.log('goto',e.message));await p.waitForTimeout(8000);
 // de tabel European AUP/UUP: rijen [type, WEF, TIL]
 const list=await p.evaluate(()=>[...document.querySelectorAll('tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim())).filter(c=>c.length===3&&/^E?[AU]UP$/.test(c[0])&&/^\d\d\/\d\d\/\d{4} \d\d:\d\d$/.test(c[1])));
 console.log('AUP/UUP-lijst',list.length);if(!list.length){console.log('FOUT: geen AUP/UUP-lijst');process.exit(2);}
 console.log('lijst',JSON.stringify(list.map(r=>r.join(' '))));
 const want=kies(list,Date.now());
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
