/* EAUP en NOTAMs (#54): ophalen, tekst bij een gebied, NOTAM-cirkels in 3D en inloggen met EasyVFR. Rekenen met geldigheid staat in js/notam.js.
   maakMeldingen(app) haalt de gegevens op, hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {zetNotam} from 'app/gebied';
import {FT,proj,insideRing} from 'app/geo';
import {AIPINFO,milNight} from 'app/aip';
import {ntKleur,ntVerboden,ntVal,ntNow,ntSched,ntLang,ntUitz,ntVorm,ntVeld,ntNu,ntKern,ntDienst,ntTma,ntBuiten,ntWeg} from 'app/notam';
import {ntPlaats,ntRand,ntOb,ntObst} from 'app/notamvorm';
import {MEM,AUP_ID,R_AIP,needsClr} from 'app/regels';
import {hm,localTime} from 'app/tijd';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

export function maakMeldingen(app){
const {LAYERS,E2E,scene,vis,update,$,PROBE}=app;
/* #13 (go Christian 9 dec, tonen vanaf 23 dec): EAUP/EUUP uit de publieke EUROCONTROL-NOP (Action data-aup → branch data/aup, latest.json = de plannen van vandaag).
   CLAUDE.md grens 1: nooit 'inactief' of groen. Wel: 'niet gepland volgens … (opgehaald …), lijkt vrij, maar kan alsnog actief worden via EUUP/NOTAM'. Ontbreekt/oud (> 24 u) = ga uit van actief.
   Alle plannen van vandaag samen (EAUP + elke EUUP): staat een gebied in één ervan, dan 'gepland' (veilige kant). Z-namen (buffer, bv. EHTRA12Z) tellen voor het basisgebied. De planner blijft TRA's als actief rekenen. */
const AUP_BASE='https://raw.githubusercontent.com/SpaceArchitect/luchtruim3d/data/aup/';
const AUP={on:/[?&]aup=1\b/.test(location.search)||(!E2E&&!/[?&]aup=0\b/.test(location.search)&&Date.now()>=Date.UTC(2026,11,22,23,0)),st:'laden',by:{},plans:[],opg:null};
const aupHm=iso=>{const d=new Date(iso);return isNaN(d)?'?':String(d.getUTCDate())+' '+['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'][d.getUTCMonth()]+' '+hm(d.getUTCHours()*60+d.getUTCMinutes())+' UTC';};
const aupUit=s=>{const m=/^(\d\d)\/(\d\d)\/(\d{4}) (\d\d):(\d\d)$/.exec(s||'');return m?new Date(Date.UTC(+m[3],+m[2]-1,+m[1],+m[4],+m[5])).toISOString():'';};
function aupLoad(){if(!AUP.on)return;const J=u=>fetch(AUP_BASE+u,{cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject(r.status));
  J('aup/latest.json').then(L=>Promise.all((L.bestanden||[]).filter(b=>/^aup\/[\w.-]+\.json$/.test(b)).map(J)).then(D=>{const T=s=>+new Date(aupUit(s)),nu=Date.now(),ds=D.filter(d=>T(d.geldigVan)<=nu&&T(d.geldigTot)>nu);/* alleen plannen die nu gelden (tot 06:00 UTC); het ophalen loopt soms uren achter */const by={},ids=new Set(LAYERS.map(f=>f.ident));
    for(const d of ds)for(const r of d.rsa||[]){let id=String(r.rsa||'');if(!ids.has(id)&&/Z$/.test(id)&&ids.has(id.slice(0,-1)))id=id.slice(0,-1);if(!ids.has(id))continue;
      (by[id]=by[id]||[]).push({wef:r.wef,til:r.til,lo:r.loFL?'FL'+r.loFL:r.loFT+' ft',hi:r.hiFL?'FL'+r.hiFL:r.hiFT+' ft',type:d.type,uit:aupUit(d.uitgegeven)});}
    AUP.by=by;AUP.plans=ds.map(d=>({type:d.type,uit:aupUit(d.uitgegeven)})).sort((a,b)=>a.uit<b.uit?-1:1);AUP.opg=L.opgehaald;
    AUP.tot=Math.min(...ds.map(d=>T(d.geldigTot)));AUP.st=!ds.length?'oud':(Date.now()-new Date(L.opgehaald)>864e5||isNaN(new Date(L.opgehaald)))?'oud':'ok';aupMark();}))
   .catch(()=>{AUP.st='fout';aupMark();});}
const ntAct=f=>{const N=window.__NT;return !!(N&&N.on&&N.st==='ok'&&(N.by[f.ident]||[]).some(n=>new Date(n.van)<=Date.now()&&(n.tot==='PERM'||new Date(n.tot)>Date.now())));};/* NOTAM geldt nu voor dit gebied → nooit 'lijkt vrij' */
/* plan loopt af terwijl de pagina open staat → meteen 'ga uit van actief' */
function aupVal(){if(AUP.st==='ok'&&!(AUP.tot>Date.now())){AUP.st='oud';aupMark();aupLoad();/* #12: het plan van morgen staat er vaak al */}return AUP.st;}setInterval(aupVal,60e3);
function aupMark(){for(const f of LAYERS)f.aupNo=AUP.st==='ok'&&AUP_ID.test(f.ident)&&!AUP.by[f.ident]&&!ntAct(f);try{update();}catch(_){}}/* niet gepland = gedimd (mag, Christian 8 dec), nooit weg of groen */
/* #13: één korte regel voor de melding vliegend (de sonde heeft de lange tekst) */
/* 24 dec: gebieden die alleen via NOTAM actief worden, staan niet in het EAUP; 'niet gepland, lijkt vrij' zegt daar niets. Staat er toch een in het plan, dan tonen we dat wel */
const aupN=f=>f.layer==='TRA'||f.layer==='TSA'?!MEM[f.ident]&&(AUP_ID.test(f.ident)||(AUP.st==='ok'&&!!AUP.by[f.ident])):true;
function aupShort(f){if(!AUP.on||!aupN(f)||!(f.layer==='TRA'||f.layer==='TSA'))return '';if(aupVal()!=='ok')return 'geen actueel dagplan (AUP): ga uit van actief';const P=AUP.by[f.ident];
  if(P)return 'AUP: gepland '+[...new Set(P.map(p=>`${p.wef}–${p.til} UTC, ${p.lo}–${p.hi}`))].join('; ');return ntAct(f)?'er geldt een NOTAM: ga uit van actief':'AUP: niet gepland ('+aupHm(AUP.opg)+'), kan alsnog';}
function aupTxt(f){if(!AUP.on||!aupN(f)||!['TRA','TSA','R','D'].includes(f.layer))return '';aupVal();const mil=f.layer==='TRA'||f.layer==='TSA',P=AUP.by[f.ident],src=`Bron: EUROCONTROL NOP (EAUP/EUUP)${AUP.opg?', opgehaald '+aupHm(AUP.opg):''}. LVNL/AIP en NOTAMs zijn leidend.`;
  const dag=app.TIMEMODE!=='now'?' Dit plan geldt voor vandaag, niet voor de gekozen tijd.':'';
  if(AUP.st==='laden')return mil?'EAUP/EUUP wordt opgehaald…':'';
  if(AUP.st!=='ok')return mil?`Geen actuele EAUP/EUUP (${AUP.st==='oud'?'laatst opgehaald '+aupHm(AUP.opg):'niet op te halen'}): ga uit van actief. Check zelf vóór vertrek (NOP, NOTAMs).`:'';
  if(P){/* 24 dec: een EUUP herhaalt het hele plan vanaf zijn begintijd (gemeten over 12 dagen); hetzelfde blok stond er dan twee keer, met een andere begintijd */const uniek=P.filter(p=>!P.some(q=>q!==p&&q.til===p.til&&q.lo===p.lo&&q.hi===p.hi&&q.wef!==p.wef&&q.uit<p.uit));
   const last=P.reduce((a,b)=>a.uit>b.uit?a:b);return `Gepland actief volgens ${last.type} van ${aupHm(last.uit)}: ${uniek.map(p=>`${p.wef}–${p.til} UTC, ${p.lo}–${p.hi}`).filter((x,i,a)=>a.indexOf(x)===i).join('; ')}.${dag} ${src}`;}
  if(!mil)return '';const last=AUP.plans[AUP.plans.length-1];
  if(ntAct(f))return `Niet gepland volgens ${AUP.plans.map(p=>p.type).filter((x,i,a)=>a.indexOf(x)===i).join('/')} van ${aupHm(last.uit)}, maar er geldt nu een NOTAM voor dit gebied (zie hieronder): ga uit van actief.${dag} ${src}`;
  return `Niet gepland volgens ${AUP.plans.map(p=>p.type).filter((x,i,a)=>a.indexOf(x)===i).join('/')} van ${aupHm(last.uit)}: lijkt vrij, maar kan alsnog actief worden via EUUP/NOTAM. Check zelf vóór vertrek.${dag} ${src}`;}
aupLoad();setInterval(()=>{if(AUP.on&&!document.hidden)aupLoad();},30*60e3);
/* #46 deel 1 (go 16 dec na #105): NOTAMs (luchtruim QR* en waarschuwingen QW*, FIR EHAA) uit data/nms/notam/app.json (Action data-nms, 4×/dag; tools/build_notam_app.py).
   Bron niet 'FAA' noemen (ToS, KENNIS). Altijd: nummer, tekst (regel E), wanneer het geldt (B/C + schema D), wanneer opgehaald. Nooit 'inactief'. Van de obstakels alleen de hoge (ntObst) en de FAA mist er soms een (#105) → dat zeggen.
   Standaard aan sinds 22 dec (productietoegang, Christian 20/21 dec); ?notam=0 = uit; de volumes kunnen uit in ⚙. Een NOTAM die een volume noemt (EHTRA83 …) staat bij dat volume; de rest (UAS, vuurwerk, laser, PJE …) als cirkel op de plek. */
const NOTAM_URL='https://raw.githubusercontent.com/SpaceArchitect/luchtruim3d/data/nms/notam/app.json';
const NOTAM_DEF=!/[?&]notam=0\b/.test(location.search),NOTAM={on:NOTAM_DEF,st:'laden',list:[],by:{},opg:null};
const ntEsc=t=>esc(t);/* rbBriefingHtml heeft een eigen esc */
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

function notamIngest(d){const by={},L=[],C=LAYERS.filter(f=>f.layer==='CTR'),had=C.some(f=>f.ntN&&f.ntN.length);for(const f of C)f.ntN=[];
  for(const n of d.notams||[]){if(!n||!n.nr)continue;
    if(ntVeld(n.q)){/* #188: hoort bij de CTR van dat veld; geen CTR = niets te melden over het luchtruim */if(/^EH[A-Z]{2}$/.test(n.ad||''))for(const f of C)if(f.ident.replace(/\d+$/,'')===n.ad){f.ntN.push(n);(by[f.ident]=by[f.ident]||[]).push(n);}continue;}
    if(ntDienst(n.q)){/* #188: hoort bij de TMA's die de tekst noemt; onder de genoemde hoogte */const t=/BELOW FL(\d{3})/.exec(n.e||'');for(const f of LAYERS)if(f.layer==='TMA'&&/^EH/.test(f.ident)&&ntTma(n.e,f.name)&&(!t||f.lo<t[1]*100))(by[f.ident]=by[f.ident]||[]).push(n);continue;}
    if(ntOb(n.q)){const o=ntObst(n);if(!o)continue;Object.assign(n,o);}
    const uit=ntUitz(n.e),ids=(n.ids||[]).filter(i=>!uit.has(i)&&LAYERS.some(f=>f.ident===i));ntPlaats(n);
    if(ids.length)for(const i of ids)(by[i]=by[i]||[]).push(n);if(!ids.length||ntVorm(n.e))L.push(n);}
  NOTAM.by=by;NOTAM.list=L;NOTAM.opg=d.opgehaald;NOTAM.st=Date.now()-new Date(d.opgehaald)>864e5||isNaN(new Date(d.opgehaald))?'oud':'ok';notamBuild();if(had||C.some(f=>f.ntN.length))app.applyTime();if(typeof aupMark==='function'&&AUP.st==='ok')aupMark();}
/* #225 (Christian 1 jan: gratis EasyVFR dekt hooguit 2 landen): een account zonder Nederland gaf een lege lijst, en die verving de onze: stilte waar NOTAMs gelden. Nu vullen ze elkaar aan. Staat een NOTAM in allebei, dan die van EasyVFR.
   De tijd achter 'geen NOTAM bekend' is die van de lijst die zeker over Nederland gaat: de onze, of die van EasyVFR als daar Nederlandse NOTAMs in staan. */
let OWN=null,EV=null;
const ntFris=d=>d&&Date.now()-new Date(d.opgehaald)<6*36e5;
function ntSamen(){const ev=EV?EV.notams:[],al=new Set(ev.map(n=>n.nr)),t=ntFris(OWN)||!ev.length?OWN:EV;if(!t){NOTAM.st='fout';NOTAM.opg=null;NOTAM.by={};NOTAM.list=[];notamBuild();return;}
  notamIngest({opgehaald:t.opgehaald,notams:structuredClone([...ev.map(n=>({...n,evfr:true})),...(OWN&&OWN.notams||[]).filter(n=>n&&!al.has(n.nr))])});}
function notamLoad(){if(!NOTAM.on)return;fetch(NOTAM_URL,{cache:'no-store'}).then(r=>r.ok?r.json():Promise.reject(r.status)).then(d=>{OWN=d;ntSamen();}).catch(()=>{if(!(EV&&EV.notams.length)&&!(NOTAM.st==='ok'&&Date.now()-new Date(NOTAM.opg)<864e5))NOTAM.st='fout';/* #215: valt het net onderweg weg, dan blijven de NOTAMs staan die er al waren, met hun ophaaltijd (ntStale zegt na 6 uur dat ze oud zijn) */}).then(ntRedraw);}
/* 22 dec: een sonde die al open stond bleef 'NOTAMs worden opgehaald…' zeggen */
function ntRedraw(){const I=$('info');if(app.MODE==='map'&&I.style.display==='block'&&(I.querySelector('.ntnote,.ntm')||I.textContent.includes('worden opgehaald')))app.showProbe();}/* alleen een sonde die nog open staat: anders sloot dit de rondleiding of quiz die er intussen overheen kwam (22 dec, d_notam_late) */
const ntT=iso=>iso==='PERM'?'tot nader order':aupHm(iso);

const ntSchedTxt=n=>{if(!n.sched||!(new Date(n.van)<=Date.now()))return '';const s=ntSched(n);const e=app.TIMEMODE==='now'?'':' (echte tijd, niet de tijd in de app)';return s===true?` · <b>nu binnen het schema</b>${e}`:s===false?` · nu buiten het schema${e} (kan wijzigen: check zelf)`:'';};
function ntLine(n){return `<b>NOTAM ${esc(n.nr)}</b> ${ntVeld(n.q)||ntDienst(n.q)?'':`· ${esc(n.lo||'?')}–${esc(n.hi||'?')} `}· geldig ${ntT(n.van)} – ${ntT(n.tot)}${n.sched?(ntLang(n)?'':' · alleen '+esc(n.sched)+' (UTC)')+ntSchedTxt(n):''}: ${n.e.length>160?`<q>${esc(n.e.slice(0,140))}…</q> <details class="ntfull"><summary>hele tekst</summary><q>${esc(n.e)}</q></details>`:`<q>${esc(n.e)}</q>`}${ntLang(n)?` <details class="ntfull nttijd"><summary>alle tijden van het schema (UTC)</summary>alleen ${esc(n.sched)}</details>`:''}${n.twee?' <b>De tekst en de code van deze NOTAM noemen een andere plek; allebei getekend.</b>':''}`;}/* lange tekst (coördinatenlijsten) ingeklapt: de sonde blijft kort */
function ntSrc(N=NOTAM.list.concat(...Object.values(NOTAM.by))){const E=N.filter(n=>n.evfr).length,ons=()=>`Bron: internationale NOTAM-uitwisseling${OWN&&OWN.opgehaald||NOTAM.opg?', opgehaald '+aupHm(OWN&&OWN.opgehaald||NOTAM.opg):''}. Niet volledig (o.a. lage kranen en boorplatforms ontbreken): de officiële briefing en LVNL/AIP zijn leidend.`;if(E){const a=NOTAM.attr||{};return `<a href="${esc(/^https:\/\//.test(a.url||'')?a.url:'https://notambriefing.com')}" target="_blank" rel="noopener">${esc(a.text||'© EasyVFR · NOTAMbriefing.com')}</a>, voor jou opgehaald ${aupHm(EV?EV.opgehaald:NOTAM.opg)}${NOTAM.scope==='static'?' (Essential: alleen vandaag)':''}. Geen officiële briefing: de pilot in command blijft verantwoordelijk; LVNL/AIP is leidend.${E<N.length?' De rest: '+ons():''}`;}
  return ons();}
/* 28 dec (Christian): 'geen NOTAM gevonden' op een lijst van 20 uur oud mag niet. Ouder dan 6 uur: niet meer zeggen dat er niets is; NOTAM's die er wél in staan blijven we tonen */
const ntVers=()=>Date.now()-new Date(NOTAM.opg)<6*36e5;
function ntStale(){return NOTAM.st==='ok'&&ntVers()?'':NOTAM.st==='laden'?'NOTAMs worden opgehaald…':`Geen actuele NOTAMs (${NOTAM.st==='oud'||NOTAM.st==='ok'?'laatst opgehaald '+aupHm(NOTAM.opg):'niet op te halen'}): check zelf de NOTAMs vóór vertrek.`;}
function notamFor(f){if(!NOTAM.on)return '';if(NOTAM.st!=='ok')return ['TRA','TSA','R','D','P'].includes(f.layer)?' '+ntStale():'';const N=(NOTAM.by[f.ident]||[]).filter(n=>ntNow(n)&&(!ntDienst(n.q)||!n.sched||milNight(localTime())||ntNu(n))/* 's nachts geen verkeersleiding: overdag staat die lange tekst alleen in de weg */).sort((a,b)=>a.van<b.van?-1:1);
  return N.length?`<span class="ntm">${N.slice(0,3).map(ntLine).join('<br>')}${N.length>3?`<br>+ ${N.length-3} NOTAM(s) meer`:''}<br><small>${ntSrc(N.slice(0,3))}</small></span>`:'';}
/* #180: status achter 'Let op' (briefing, sonde, vliegmelding). Volgorde: een NOTAM die geldt of binnen 7 dagen gaat gelden → het EAUP (gebieden die daarin horen) → 'geen NOTAM bekend'. Onze lijst is niet volledig, dus altijd met ophaaltijd en 'check zelf'. Alleen op echte tijd kan iets 'nu' gelden. */
const ntDag=iso=>iso==='PERM'?'nader order':aupHm(iso).replace(/ \d\d:\d\d UTC$/,''),ntKort=iso=>iso==='PERM'?'nader order':aupHm(iso).replace(' UTC','');
/* #188: een CTR met een NOTAM die geldt of binnen 7 dagen ingaat. De CTR blijft altijd staan (nooit weghalen op basis van vrije tekst); wel erbij wie je roept als de toren niet antwoordt (de eenheid van de RMZ na sluitingstijd, ENR 2.1/2.2). */
function ntCtr(f){if(!NOTAM.on||NOTAM.st!=='ok'||app.TIMEMODE!=='now')return null;const r=n=>(ntNu(n)?0:3)+(n.q[1]==='A'?0:n.q==='QFALC'?1:2),N=(f.ntN||[]).filter(ntNow).sort((a,b)=>r(a)-r(b)||new Date(a.van)-new Date(b.van));if(!N.length)return null;
  const n=N[0],nu=ntNu(n),z=AIPINFO[f.ident.replace(/\d+$/,'')+'RMZ'],w=f.opg?'CTR opgeschort: tot 1500 ft klasse G, daarboven C':n.q[1]==='A'?'deze CTR is gewijzigd':n.q==='QFALC'?'veld gesloten':'andere openingstijden';
  return {nu,t:`NOTAM ${esc(n.nr)} ${ntVal(n)?n.tot==='PERM'?'':'t/m '+ntDag(n.tot):'vanaf '+ntDag(n.van)}: ${w}${N.length>1?` (+${N.length-1})`:''}`.replace(' :',':'),u:nu&&z&&z.freq?` · geen antwoord van de toren? ${z.unit} ${z.freq}`:''};}
/* #188: geldt er nu een NOTAM die zegt dat de verkeersleiding of vluchtinformatie in deze TMA er niet is? Dan roep je vergeefs. Alleen op echte tijd; buiten het schema zwijgt de app. Hoe je toch een klaring krijgt (PPR) staat in de tekst bij het gebied */
function ntTmaNu(f){if(!NOTAM.on||NOTAM.st!=='ok'||app.TIMEMODE!=='now'||Date.now()-new Date(NOTAM.opg)>864e5)return null;const N=(NOTAM.by[f.ident]||[]).filter(n=>ntDienst(n.q)&&ntNu(n)),n=N.find(q=>ntWeg(q.e)==='verkeersleiding')||N.find(q=>ntWeg(q.e))||N[0];if(!n)return null;
  const w=ntWeg(n.e),e=/-(\d\d)(\d\d)$/.exec(n.sched||'');return {nu:true,t:`NOTAM ${esc(n.nr)}: ${w?`${ntBuiten(n.e,f.name)?'buiten de openingstijden':'nu'} geen ${w}${e?` tot ${e[1]}:${e[2]} UTC`:''}`:'deze TMA is gewijzigd'}`,u:w==='verkeersleiding'&&needsClr(f)?' · zonder toestemming vooraf (PPR) blijf je hier uit':''};}
/* #197 (issue 262): een NOTAM kan de hoogte van een gebied tijdelijk wijzigen. Het volume houdt de hoogte uit de AIP (tot nu toe altijd de ruimste, dus de veilige kant); de regel noemt die uit de NOTAM. */
const ntOpg=()=>aupHm(NOTAM.opg).replace(/^\d+ \S+ /,'');/* alleen de tijd: ouder dan 6 uur zegt de app dit niet meer (ntVers), dus een datum is nooit nodig (Christian 30 dec) */
const ntHg=s=>esc(String(s).replace(/(\d)\s*FT\b/i,'$1 ft'));
function ntStatus(f){if(f.opg&&f.layer==='RMZ'){/* #188 */const n=(f.ntN||[])[0];return n?{nu:true,t:`NOTAM ${esc(n.nr)} t/m ${ntDag(n.tot)}: CTR opgeschort, hier klasse G`,u:' · of de RMZ geldt staat er niet in: roep voor de zekerheid op'}:null;}if(f.layer==='CTR')return ntCtr(f);if(f.layer==='TMA')return ntTmaNu(f);if(!/^EH/.test(f.ident)/* onze lijst is FIR EHAA: over een Belgisch gebied weten we niets */||!NOTAM.on||NOTAM.st!=='ok'||Date.now()-new Date(NOTAM.opg)>864e5)return null;
  const N=(NOTAM.by[f.ident]||[]).filter(ntNow).sort((a,b)=>new Date(a.van)-new Date(b.van)),echt=app.TIMEMODE==='now',nu=echt&&N.find(n=>ntVal(n)&&ntSched(n)!==false);
  if(N.length){const n=nu||N[0];return {nu:!!nu,t:`${nu?`nu actief tot ${n.sched?'uiterlijk ':''}${ntKort(n.tot)}${n.tot==='PERM'?'':' UTC'}, NOTAM ${esc(n.nr)}`:`NOTAM ${esc(n.nr)}: ${n.sched?[...new Set([n.van,n.tot].map(ntDag))].join(' – ')+', niet de hele tijd':`${ntKort(n.van)} – ${ntKort(n.tot)} UTC`}`}${/VERTICAL LIMITS CHANGED/i.test(n.e)&&n.lo&&n.hi?`, hoogte dan ${ntHg(n.lo)}–${ntHg(n.hi)}`:''}${N.length>1?` (+${N.length-1})`:''}`/* kort, anders schuift 'Wat doe je?' onder Verder (testpoort 26 dec); alle tijden staan in die uitleg */};}
  if(f.layer==='TRA'||f.layer==='TSA'){if(aupN(f)){if(!AUP.on||aupVal()!=='ok')return null;const P=AUP.by[f.ident];return {nu:false,t:P?`gepland (EAUP) ${[...new Set(P.map(p=>p.wef+'–'+p.til))].join(', ')} UTC`:`niet in het EAUP (${aupHm(AUP.opg)}), check zelf`};}}
  else if(f.layer==='R'&&/[A-Z]/.test(R_AIP[f.ident]||''))return null;/* kan ook via AUP/UUP actief zijn: dan zegt 'geen NOTAM' te weinig */
  if(!ntVers())return null;
  return {nu:false,t:`Geen NOTAM bekend (laatst gecheckt ${ntOpg()})`/* tekst van Christian, 30 dec: 'bekend', want onze lijst is niet volledig. 'Controleer altijd de AIP en NOTAMs' staat onder de sonde en in de briefing */};}
zetNotam(ntStatus);
function notamHere(x,n){if(!NOTAM.on)return '';if(NOTAM.st!=='ok')return `<div class="ntnote">${ntStale()}</div>`;
  const dicht=Object.keys(NOTAM.by).flatMap(id=>LAYERS.some(f=>f.ident===id&&f.active===false&&f.rings.some(r=>insideRing([x,n],r)))?NOTAM.by[id].filter(ntNow):[]);/* gebied dat volgens de AIP-tijden nu dicht is, staat niet in de lijst eronder; zijn NOTAMs dus hier */
  const N=[...new Set(dicht)].concat(NOTAM.list.filter(m=>m.vorm&&ntNow(m)&&!m.land&&/* landelijk (Z0037: 140 NM, drones) niet als plek (KENNIS) */ntRand(m,x,n)<=Math.max(0,.5-m.rKm)));
  return N.length?`<div class="ntnote" role="note"><span aria-hidden="true">⚠️</span> ${N.length} NOTAM${N.length>1?'s':''} op deze plek:<br>${N.slice(0,4).map(ntLine).join('<br>')}${N.length>4?`<br>+ ${N.length-4} meer`:''}<br><small>${ntSrc(N.slice(0,4))}</small></div>${EVFR.on&&EVFR.sonde&&NOTAM.src!=='easyvfr'?`${EVFR.err?`<p class="note" role="status"><b>${esc(EVFR.err)}</b></p>`:''}<button class="xsbtn evin" data-evfr="login">Inloggen op EasyVFR (optioneel)</button>`:''}`:ntStale()?`<div class="ntnote">${ntStale()}</div>`:'';}/* testpanel 23 dec: buiten het waarschuwingsvak, niet breder dan de andere knoppen, en zeggen dat het niet hoeft */
/* #46 deel 2: NOTAMs die nu gelden als 3D-volume, sinds #188 in de vorm uit de tekst (js/notamvorm.js) (vermiljoen, Okabe-Ito; tekst 'NOTAM' in de sonde als tweede kanaal). Twee draw calls voor allemaal samen
   (samengevoegde cilinders + randen). Bouwen alleen buiten het vliegen (nooit nieuw GPU-werk tijdens de vlucht): komt de data binnen tijdens het vliegen, dan bij de volgende modewissel.
   Buiten het schema (regel D, ntSched) is het volume gedimd. Landelijk (> 25 NM) niet. */
const ntVliegt=()=>NOTAM.list.filter(m=>m.vorm&&!m.land&&m.loFt!=null&&m.hiFt!=null&&ntVal(m)),ntSig=()=>ntVliegt().map(m=>m.nr+(ntSched(m)===false?'-':'')).join();/* review 22 dec: een NOTAM die ingaat terwijl de pagina open staat, ontbrak tot de volgende ophaalronde */
const ntGroup=new THREE.Group();scene.add(ntGroup);if(NOTAM.on){const row=document.createElement('div');row.className='row';row.innerHTML='<input type="checkbox" id="g_notam" checked><label for="g_notam"><span class="sw" style="background:#ff9800;border-color:#ff9800"></span>NOTAMs</label>';$('toggles').appendChild(row);row.querySelector('input').onchange=e=>{vis.notam=e.target.checked;update();};}
window.__ntG=ntGroup;window.__NT=NOTAM;const NT_M={cyl:new THREE.MeshBasicMaterial({color:0xff9800,transparent:true,opacity:.22,depthWrite:false,side:THREE.DoubleSide}),edge:new THREE.LineBasicMaterial({color:0xff9800,transparent:true,opacity:.9}),cylU:new THREE.MeshBasicMaterial({color:0xff9800,transparent:true,opacity:.05,depthWrite:false,side:THREE.DoubleSide}),edgeU:new THREE.LineBasicMaterial({color:0xff9800,transparent:true,opacity:.35}),
  /* verboden en nu van kracht: rood, net als elk ander verboden gebied (Christian 30 dec: 'waarom is de kleur van Volkel veranderd?'; Z0154/26, scherpe munitie, stond als 'let op') */cylR:new THREE.MeshBasicMaterial({color:0xb3261e,transparent:true,opacity:.26,depthWrite:false,side:THREE.DoubleSide}),edgeR:new THREE.LineBasicMaterial({color:0xb3261e,transparent:true,opacity:.95})};
/* 22 dec: hangt de camera zelf in een NOTAM-cilinder, dan kleurde het hele beeld oranje; dan alleen de rand (zoals camInside bij het luchtruim). Per cilinder in de vertex shader: middelpunt en straal. Een andere vorm heeft een nummer (aC.z negatief); ntBinnen zet in uIn in welke (hooguit vier) de camera hangt */
const uIn={value:new THREE.Vector4()};let ntHoek=[];
function ntBinnen(x,n){let k=0;const w=[0,0,0,0];for(const h of ntHoek){if(k>3)break;if(Math.hypot(h.m.xy[0]-x,h.m.xy[1]-n)<=h.m.rKm&&ntRand({vorm:[h.v]},x,n)<=0)w[k++]=h.id;}uIn.value.set(...w);return k;}
for(const k in NT_M)app.verWeg(NT_M[k]);/* ver weg lost ook een NOTAM op (Christian 2 jan) */for(const m of [NT_M.cyl,NT_M.cylU,NT_M.cylR]){const ob=m.onBeforeCompile;m.onBeforeCompile=(sh,q)=>{ob.call(m,sh,q);sh.uniforms.uIn=uIn;sh.vertexShader='attribute vec3 aC;uniform vec4 uIn;\n'+sh.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nif(aC.z<0.0?any(lessThan(abs(uIn-vec4(aC.z)),vec4(0.5))):distance(cameraPosition.xz,aC.xy)<aC.z)gl_Position=vec4(2.0,2.0,2.0,1.0);');};m.customProgramCacheKey=()=>'ntcyl';}
function notamBuild(){if(app.MODE==='fly'){NOTAM.pend=true;return;}NOTAM.pend=false;for(const o of [...ntGroup.children]){ntGroup.remove(o);o.geometry.dispose();for(const q of o.userData.nts||[])if(q.geo)q.geo.dispose();}
  const now=Date.now(),G2=[[],[],[]],P2=[[],[],[]],N2=[[],[],[]];ntHoek=[];NOTAM.drawn=[];NOTAM.vol=[];NOTAM.uit=[];NOTAM.sig=ntSig();
  for(const m of NOTAM.list){if(!m.vorm||m.land||m.loFt==null||m.hiFt==null||!ntVal(m,now))continue;
    const lo=m.loFt*FT,hi=Math.max(lo+.01,Math.min(m.hiFt,app.CAP)*FT),uit=ntSched(m,now)===false?1:0,ki=uit||(ntVerboden(m)?2:0),P=P2[ki],[cx,cn]=m.xy,pos=[],aC=[],ix=[],sel=[];
    for(const v of m.vorm){const om=v.om,k=om.length;let c;if(v.s==='c')c=[v.p[0][0],-v.p[0][1],v.w];else{c=[0,0,-(ntHoek.length+1)];ntHoek.push({id:c[2],v,m});}
      for(let i=0;i<k;i++){const [ax,an]=om[i],[bx,bn]=om[(i+1)%k],o=pos.length/3;pos.push(ax,lo,-an,bx,lo,-bn,bx,hi,-bn,ax,hi,-an);sel.push(ax-cx,-.5,cn-an,bx-cx,-.5,cn-bn,bx-cx,.5,cn-bn,ax-cx,.5,cn-an);for(let j=0;j<4;j++)aC.push(...c);ix.push(o,o+1,o+2,o,o+2,o+3);
        P.push(ax,lo,-an,bx,lo,-bn,ax,hi,-an,bx,hi,-bn);}}
    const g=new THREE.BufferGeometry(),F=(q,k)=>new THREE.Float32BufferAttribute(q,k);g.setAttribute('position',F(pos,3));g.setAttribute('aC',F(aC,3));g.setIndex(ix);G2[ki].push(g);
    /* aantikbaar: tot = tot welke driehoek van de samengevoegde wanden deze NOTAM loopt (pickHits). geo = zijn eigen vorm om op te lichten (update in index.html); één cirkel gebruikt daar de gewone ring */
    let geo=null;if(m.vorm.length>1||m.vorm[0].s!=='c'){geo=new THREE.BufferGeometry();geo.setAttribute('position',F(sel,3));geo.setIndex(ix);}
    N2[ki].push({nt:m,c:ki===2?0xb3261e:0xff9800,nm:'NOTAM '+m.nr,ident:'NT'+m.nr,x:cx,n:cn,r:Math.max(m.rKm,.15),geo,tot:ix.length/3+(N2[ki].length?N2[ki][N2[ki].length-1].tot:0),gft:m.loFt,topA:Math.min(m.hiFt,app.CAP)});if(uit)NOTAM.uit.push(m.nr);/* buiten het schema: gedimd, nooit weg (Christian 8 dec) */
    NOTAM.drawn.push(m.nr);NOTAM.vol.push(m);}
  G2.forEach((geos,k)=>{if(!geos.length)return;const c=new THREE.Mesh(mergeGeometries(geos),[NT_M.cyl,NT_M.cylU,NT_M.cylR][k]);c.renderOrder=3;c.userData.nts=N2[k];ntGroup.add(c);for(const g of geos)g.dispose();
    const e=new THREE.BufferGeometry();e.setAttribute('position',new THREE.Float32BufferAttribute(P2[k],3));ntGroup.add(new THREE.LineSegments(e,[NT_M.edge,NT_M.edgeU,NT_M.edgeR][k]));});
  ntGroup.scale.y=app.EXAG;}
/* #146 (Christian 20 dec): dezelfde vormen als in 3D (NOTAM.vol: geldt nu, niet landelijk) ook in de kolom 'Boven de sonde' en in de doorsnede. Vermiljoen met arcering + het woord NOTAM. */
const ntAt=(x,n)=>NOTAM.on&&NOTAM.st==='ok'?(NOTAM.vol||[]).filter(m=>ntRand(m,x,n)<=0):[];
/* #203, #210: één waarheid voor 'welke NOTAM geldt hier nu': kop van de sonde, balk tijdens het vliegen, routelijn, vrije hoogtes en omweg. Tijdens een missie leeg: die loopt op dinsdag 10:00, daar horen de NOTAMs van vandaag niet bij. Hoogte in ft AGL telt vanaf de grond (#19, ntPlaats) */
const ntHier=(x,n)=>app.MIS_T0||!NOTAM.on||NOTAM.st!=='ok'?[]:(NOTAM.vol||[]).filter(m=>Math.hypot(m.xy[0]-x,m.xy[1]-n)<=m.rKm+.01&&ntRand(m,x,n)<=0&&ntNu(m)),ntOp=(L,alt,rood=false)=>(L||[]).filter(m=>alt>=m.loFt&&alt<m.hiFt&&(!rood||ntVerboden(m)));
/* 'NOTAM Z0224/26: drones, grond – 400 ft AGL' */
const ntLim=s=>/^(?:GND|SFC)$/i.test(String(s||'').trim())?'grond':ntHg(s||'?'),ntKop=m=>{const w=ntKern(m).wat;return `NOTAM ${esc(m.nr)}${w?': '+w:''}, ${ntLim(m.lo)} – ${ntLim(m.hi)}`;};
function ntBlock(g,x,y,w,h,m){const c=m?ntKleur(m):'#ff9800';g.save();g.beginPath();g.rect(x,y,w,h);g.clip();g.globalAlpha=.3;g.fillStyle=c;g.fillRect(x,y,w,h);g.globalAlpha=.8;g.strokeStyle=c;g.lineWidth=1;for(let k=-h;k<w;k+=6){g.beginPath();g.moveTo(x+k,y+h);g.lineTo(x+k+h,y);g.stroke();}g.restore();g.strokeStyle=c;g.lineWidth=1.6;g.strokeRect(x,y,w,h);}
notamLoad();setInterval(()=>{if(NOTAM.on&&!document.hidden)notamLoad();},60*60e3);setInterval(()=>{/* schema's lopen door: opnieuw indelen, alleen in de kaart en alleen als er iets wisselt */if(!NOTAM.on||NOTAM.st!=='ok'||app.MODE==='fly'||document.hidden)return;if(ntSig()!==NOTAM.sig)notamBuild();},5*60e3);
/* #139 Inloggen met EasyVFR (docs/EASYVFR-API.md; besluit Christian 19 dec: FAA voor iedereen, EasyVFR na eigen login). Alleen met ?easyvfr=1 tot de redirect geregistreerd is.
   Public client + PKCE. Privacy (CLAUDE.md): de gebruiker kiest zelf; wachtwoord alleen bij EasyVFR; access- en refresh-token alleen in het geheugen (EVFR.tok), nooit in storage.
   sessionStorage bevat alleen tijdens de omleiding de PKCE-verifier, state en de terugweg (functioneel, geen ID) en wordt meteen gewist. Data alleen voor deze gebruiker, met de attributie uit het antwoord. */
/* #139 (Christian 21 dec: 'iedereen ziet standaard de NOTAMs, EasyVFR is optioneel extra'): inloggen staat op één plek, onder NOTAMs in ⚙; niet meer in elke sonde. Op luchtruim3d.nl aan (daar is de redirect geregistreerd), elders met ?easyvfr=1; ?easyvfr=0 = uit. */
const EVFR={on:/[?&]easyvfr=1\b/.test(location.search)||(location.hostname==='luchtruim3d.nl'&&!/[?&]easyvfr=0\b/.test(location.search)),client:'oauth_client_556deb3b861242868eaf94ed59772dd4',auth:'https://auth.easyvfr.app/oauth',api:'https://dynam.easyvfr.stream/api/public/v1',tok:null,err:'',T:null,sonde:true};/* #160 (Christian 23 dec: ja): inlogknop ook in de sonde, alleen bij een NOTAM op die plek (docs/ONTWERP-160.md) */
EVFR.redirect=location.hostname==='luchtruim3d.nl'?'https://luchtruim3d.nl/easyvfr/callback':new URL('easyvfr/callback.html',location.href).href;
const b64u=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
async function evfrLogin(){const v=b64u(crypto.getRandomValues(new Uint8Array(32))),st=b64u(crypto.getRandomValues(new Uint8Array(16)));
  const ch=b64u(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v)));
  try{sessionStorage.setItem('l3d_evfr',JSON.stringify({v,st,back:location.href.split('#')[0],p:PROBE.user?[PROBE.x,PROBE.n,PROBE.name]:null}));/* p = sondeplek (km, geen ID): na de terugkeer weer daar */}catch(_){EVFR.err='Inloggen lukt niet in deze browser (opslag geblokkeerd).';return;}
  location.assign(EVFR.auth+'/authorize?'+new URLSearchParams({response_type:'code',client_id:EVFR.client,redirect_uri:EVFR.redirect,scope:'static dynam offline_access',state:st,code_challenge:ch,code_challenge_method:'S256'}));}
const evfrForm=o=>fetch(EVFR.auth+'/token',{method:'POST',credentials:'omit',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(o)});
function evfrKeep(t){EVFR.tok={at:t.access_token,rt:t.refresh_token||(EVFR.tok&&EVFR.tok.rt),exp:Date.now()+(+t.expires_in||3600)*1e3};clearTimeout(EVFR.T);EVFR.T=setTimeout(evfrRefresh,Math.max(30e3,(+t.expires_in||3600)*1e3-120e3));}
async function evfrRefresh(){if(!EVFR.tok||!EVFR.tok.rt)return evfrLogout(true);const r=await evfrForm({grant_type:'refresh_token',client_id:EVFR.client,refresh_token:EVFR.tok.rt}).catch(()=>null);
  if(r&&r.ok){evfrKeep(await r.json());return true;}if(r&&(r.status===429||r.status===503)){clearTimeout(EVFR.T);EVFR.T=setTimeout(evfrRefresh,(+r.headers.get('Retry-After')||60)*1e3);return false;}evfrLogout(true);return false;}
function evfrLogout(expired){const t=EVFR.tok;EVFR.tok=null;clearTimeout(EVFR.T);if(t&&t.rt&&!expired)fetch(EVFR.auth+'/revoke',{method:'POST',credentials:'omit',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({token:t.rt,client_id:EVFR.client})}).catch(()=>{});
  EVFR.err=expired?'Je EasyVFR-sessie is verlopen: log opnieuw in.':'';EV=null;if(NOTAM.src==='easyvfr'){NOTAM.src='';NOTAM.on=NOTAM_DEF;if(OWN)ntSamen();else{NOTAM.st='laden';NOTAM.by={};NOTAM.list=[];notamBuild();}notamLoad();}}
function evfrFt(l,dflt){if(!l||l.value==null)return dflt;const u=String(l.unit||'').toUpperCase();return u==='FL'?l.value*100:u==='M'?Math.round(l.value*3.281):l.value;}
function evfrGeo(r){const e=r.easyvfr||{},g=r.geometry;let P=[];const walk=c=>{if(typeof c[0]==='number')P.push(c);else c.forEach(walk);};if(g&&g.coordinates)walk(g.coordinates);else if(g&&g.geometries)g.geometries.forEach(x=>x.coordinates&&walk(x.coordinates));
  if(!P.length&&Array.isArray(e.bbox)&&e.bbox.length===4)P=[[e.bbox[0],e.bbox[1]],[e.bbox[2],e.bbox[3]]];if(!P.length&&Array.isArray(e.position))P=[e.position];if(!P.length)return null;
  const lo=P.map(p=>p[0]),la=P.map(p=>p[1]),c=[(Math.min(...la)+Math.max(...la))/2,(Math.min(...lo)+Math.max(...lo))/2],[cx,cn]=proj(c[1],c[0]);
  const rKm=Math.max(.3,...P.map(p=>{const [x,n]=proj(p[0],p[1]);return Math.hypot(x-cx,n-cn);}));return {c,rNM:rKm/1.852};}/* vereenvoudigd: cirkel die het hele gebied omvat (veilige kant) */
function evfrMap(r){const e=r.easyvfr||{},n=e.notam||{},q=String(n.qCode||'');if(e.kind!=='notam'||!(e.fir==='EHAA'||/^EH/.test(n.nof||''))||q[1]!=='R'&&q[1]!=='W'&&!ntVeld(q)&&!ntDienst(q)&&!ntOb(q)||(e.topics||[]).includes('trigger'))return null;
  const g=evfrGeo(r),E=String(n.itemE||'');return {nr:n.number||r._id,q,ad:ntVeld(q)?[].concat(n.locations||[]).map(String).find(l=>/^EH[A-Z]{2}$/.test(l))||'':undefined,lo:e.lowerLimitText||'',hi:e.upperLimitText||'',loFt:evfrFt(r.lowerLimit,0),hiFt:evfrFt(r.upperLimit,app.CAP),van:e.validFrom||'',tot:e.permanent||!e.validUntil?'PERM':e.validUntil,
    sched:n.itemD||'',e:E,c:g&&g.c,rNM:g&&g.rNM,ids:[...new Set(E.match(/\bEH(?:TRA|TSA|R|D|P)\d+[A-Z]?\b/g)||[])],map:(e.links||{}).map||''};}
async function evfrFetch(retry){if(!EVFR.tok)return;const body={area:{type:'circle',center:{lat:52.25,lon:5.3},radiusNm:100},includeGeometry:true,limit:100},out=[];let meta={};
  for(let k=0;k<15;k++){const r=await fetch(EVFR.api+'/features/query',{method:'POST',credentials:'omit',headers:{'Authorization':'Bearer '+EVFR.tok.at,'Content-Type':'application/json'},body:JSON.stringify(body)}).catch(()=>null);
    if(r&&r.status===401&&!retry){if(await evfrRefresh())return evfrFetch(true);return;}if(!r||!r.ok){EVFR.err='NOTAMs van EasyVFR niet op te halen'+(r?' (HTTP '+r.status+')':'')+'.';if(EV&&!ntFris(EV))EV=null;ntSamen();return;}
    const d=await r.json();meta=d.meta||meta;out.push(...(d.data||[]));const nx=(d.page||{}).nextCursor||d.nextCursor;if(!nx)break;body.cursor=nx;}
  NOTAM.on=true;NOTAM.src='easyvfr';NOTAM.attr=meta.attribution||null;NOTAM.scope=meta.scope||'';EVFR.err='';EV={opgehaald:new Date().toISOString(),notams:out.map(evfrMap).filter(Boolean)};ntSamen();if(!OWN)notamLoad();}
async function evfrReturn(){if(!/^#evfr=/.test(location.hash||''))return;const H=new URLSearchParams(location.hash.slice(1));let s=null;try{s=JSON.parse(sessionStorage.getItem('l3d_evfr')||'null');sessionStorage.removeItem('l3d_evfr');}catch(_){}
  history.replaceState(null,'',location.href.split('#')[0]);const code=H.get('evfr')||'',st=H.get('st')||'';
  if(!s||s.st!==st||!code){EVFR.err='Inloggen bij EasyVFR niet gelukt'+(s&&s.st===st?'':' (sessie klopt niet)')+': probeer het opnieuw.';if(s&&s.p)setTimeout(()=>evfrBack(s.p),0);/* pas als het hele script geladen is; #160: afgebroken of mislukt = terug naar dezelfde sondeplek, met de fout bij de knop */return;}
  const r=await evfrForm({grant_type:'authorization_code',client_id:EVFR.client,redirect_uri:EVFR.redirect,code,code_verifier:s.v}).catch(()=>null);
  if(!r||!r.ok){EVFR.err='Inloggen bij EasyVFR niet gelukt'+(r?' (HTTP '+r.status+')':'')+'.';if(s.p)evfrBack(s.p);return;}EVFR.on=true;evfrKeep(await r.json());NOTAM.on=true;NOTAM.src='easyvfr';NOTAM.st='laden';await evfrFetch();evfrBack(s.p);}
/* terug van het inloggen: niet het startscherm, maar de kaart met de sonde waar je was (zoals rbFromUrl) */
function evfrBack(p){if(app.GATE&&app.GATE.on){setTimeout(()=>evfrBack(p),200);return;}const b=document.querySelector('#modal [data-ac=map]');if(p){PROBE.x=p[0];PROBE.n=p[1];if(p[2])PROBE.name=p[2];PROBE.user=true;}
  if(b&&document.body.classList.contains('welcome'))b.click();else if(app.MODE==='map'&&PROBE.user)app.showProbe();}
/* bronregel onder het NOTAM-vinkje in ⚙: waar komen ze vandaan, hoe oud, en inloggen/uitloggen */
function ntPanel(){const e=$('ntSrcRow');if(!e)return;const own=NOTAM.src==='easyvfr'&&EVFR.tok,t=own?(EVFR.err?ntStale()||`Je ziet onze eigen lijst, opgehaald ${aupHm(NOTAM.opg)}.`:!EV?'Uit jouw EasyVFR-account worden ze opgehaald…':EV.notams.length?`Uit jouw EasyVFR-account, opgehaald ${aupHm(EV.opgehaald)}${OWN?', aangevuld met onze eigen lijst':''}.`:`Jouw EasyVFR-account gaf geen NOTAMs voor Nederland (staat Nederland erin?). ${ntStale()||`Je ziet onze eigen lijst, opgehaald ${aupHm(NOTAM.opg)}.`}`):NOTAM.st==='ok'&&ntVers()?`Opgehaald ${aupHm(NOTAM.opg)}, niet volledig.`:ntStale();
  const h=`${EVFR.err?`<b>${esc(EVFR.err)}</b> `:''}${t}`/* #224 (Christian 1 jan: moeilijk te vinden; het linkje viel op de telefoon onder de rand): een knop naast NOTAMs */;if(e.__h!==h){e.__h=h;e.innerHTML=h;}const k=$('ntIn');if(k){k.hidden=!EVFR.on;const w=own?'logout':'login';if(k.dataset.evfr!==w){k.dataset.evfr=w;k.textContent=own?'EasyVFR uitloggen':'EasyVFR inloggen';}}}
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-evfr]');if(!b)return;e.preventDefault();e.stopPropagation();if(b.dataset.evfr==='login')evfrLogin();else{evfrLogout(false);ntPanel();if(app.MODE==='map'&&PROBE.user)app.showProbe();}},true);
{const g=$('g_notam'),d=document.createElement('p');d.id='ntSrcRow';d.className='note';const lg=document.querySelector('.lagen'),rw=g&&g.closest('.row');if(rw){const r=document.createElement('div'),k=document.createElement('button');r.className='ntrij';k.id='ntIn';k.hidden=true;k.title='Optioneel: ook de NOTAMs uit je eigen EasyVFR-account';if(lg)lg.before(r,d);else rw.after(r,d);r.append(rw,k);}ntPanel();$('btnPanel').addEventListener('click',()=>setTimeout(ntPanel,0));setInterval(()=>{if(!$('panel').classList.contains('hidden'))ntPanel();},1000);}
evfrReturn();setInterval(()=>{if(EVFR.tok&&!document.hidden)evfrFetch();},30*60e3);

/* 1 jan (#226): op de achtergrond staat de klok van elke 30 minuten stil. Kom je na 10 minuten of langer terug, dan meteen verversen; anders keek je nog een half uur naar de lijst van vanochtend */
let WEG=0;document.addEventListener('visibilitychange',()=>{if(document.hidden){WEG=Date.now();return;}if(!WEG||Date.now()-WEG<6e5)return;WEG=0;if(AUP.on)aupLoad();notamLoad();if(EVFR.tok)evfrFetch();});
EVFR.haal=()=>evfrFetch();EVFR.paneel=ntPanel;EVFR.zonder=()=>{OWN=EV=null;};/* voor d_easyvfr */
return {AUP,aupHm,aupLoad,aupMark,aupShort,aupTxt,NOTAM,ntEsc,esc,notamLoad,ntT,ntLine,ntSrc,ntStale,notamFor,ntStatus,ntBinnen,notamHere,ntVliegt,ntGroup,notamBuild,ntAt,ntHier,ntOp,ntKop,ntLim,ntBlock,EVFR,evfrLogout,notamIngest};}
