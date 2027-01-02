/* De opdrachten (#54): doelen op de kaart, vaste missies, dagelijkse uitdaging, sterren, eigen tijd van een missie en het vooraf zelf uitvliegen (misVerify). De missies zelf staan in js/missies.js.
   maakOpdracht(app) geeft de functies terug; de stand van de missie (MISSION, GOAL …) blijft in index.html. app = zie 'const APP' in index.html. */
import {proj,gx0,gn0,gx1,gn1,decode} from 'app/geo';
import {MISSIONS} from 'app/missies';
import {MEM,memTxt,isMil,viaNotam,governing,needsClr,applies,R_AIP,rNu,rTxt,rmzLive} from 'app/regels';
import {perMinuut,udpNow} from 'app/tijd';
import {AC,WIND,zetWind,windAt,basis,geenXpdr} from 'app/vlucht';

export function maakOpdracht(app){
const {DATA,LAYERS,CITYXY,TOWNXY,FIELDS,OSM,featsAt,kolom,inNL,applyTime,FAILS,CLR,MIS_TD,genKey,driftHits,driftMist,balloonPlan,balloonSim,planBlocked,planRoute,newTask,startRoom,hudTick,nextTo,obNear,hgNear,nearestOn}=app;
// ---------- OPDRACHT ----------
// ---------- willekeurige start + passende opdracht ----------
const TASKF=(()=>{const out=[];for(const [t,name,a,b] of OSM){if(t==='L'){if(name==='Zweefveld Malden')continue;const [x,n]=proj(+a,+b);out.push({t,name,pts:[[x,n]]});}
  else if(t==='R'||t==='W'){const pts=decode(a).map(([lo,la])=>proj(lo,la)),nm=name.replace('A ','A'),o=out.find(f=>f.t===t&&f.name===nm);/* Christian 25 nov (ballon aan de Maas): OSM knipt rivieren en wegen in stukken; doel = alle stukken met die naam */if(o){o.pts=o.pts.concat(pts);o.lines.push(pts);}else out.push({t,name:nm,pts,lines:[pts]});}}return out;})();
function balloonReach(brg){const off=[];for(let al=300;al<=3000;al+=100){const d=(windAt(al).from+180)%360;off.push((((brg-d)+540)%360)-180);}return Math.min(...off)<=6&&Math.max(...off)>=-6;}// bereikbaar = koers ligt tussen de driftrichtingen van 300–3000 ft (±6°)
function pickTask(x,n,hdg,ac){let best=null;
  for(const f of TASKF){for(const [px,pn] of f.pts){if(px<gx0+10||px>gx1-10||pn<gn0+10||pn>gn1-10||!inNL(px,pn))continue;const d=Math.hypot(px-x,pn-n);if(d<3||d>(f.t==='L'?20:14))continue;
    const brg=(Math.atan2(px-x,pn-n)*180/Math.PI+360)%360,diff=Math.abs(((brg-hdg+540)%360)-180);if(diff>30)continue;if(ac==='balloon'&&!balloonReach(brg))continue;// S1 (Christian): ballondoel moet met de wind bereikbaar zijn
    const score=d+(f.t==='L'?-4:f.t==='R'?0:2)+diff/10;if(!best||score<best.score)best={f,d,score,px,pn};}}
  if(!best)return null;const f=best.f,km=Math.round(best.d);app.LASTGOAL={x:best.px,n:best.pn,name:f.name};
  const Q='<br><small>Luchtruim vrij?</small>';if(f.t!=='L'){app.LASTGOAL.pts=f.pts;app.LASTGOAL.lines=f.lines;}// doel = de hele weg/rivier (D2: 'A2' telt als lijn)
  if(f.t!=='L')app.LASTGOAL.name=`de ${f.name}`;
  if(ac==='balloon')return `Drijf naar <b>${f.name}</b> (${km} km)`+Q;
  return f.t==='L'?`Vlieg naar <b>${f.name}</b> (${km} km)`+Q:`Vlieg naar de <b>${f.name}</b> (${km} km)`+Q;}// D2: 'vlieg naar', geen 'volg'; richting staat al in de pijl
const GLINES=g=>g.lines||[g.pts];function goalDist(g,x,n){return g.pts?Math.min(...GLINES(g).map(p=>distPoly(x,n,p))):Math.hypot(g.x-x,g.n-n);}
function goalNear(g,x,n){return g.pts?GLINES(g).map(p=>nearestOn(p,x,n)).reduce((b,q)=>Math.hypot(q[0]-x,q[1]-n)<Math.hypot(b[0]-x,b[1]-n)?q:b):[g.x,g.n];}
function nearRing(f,x,n,R){for(const r of f.rings){const b=r.bb;if(!b||x<b[0]-R||x>b[2]+R||n<b[1]-R||n>b[3]+R)continue;if(distPoly(x,n,r)<=R||Math.hypot(r[0][0]-r[r.length-1][0],r[0][1]-r[r.length-1][1])>.01&&distPoly(x,n,[r[r.length-1],r[0]])<=R)return true;}return false;}
function distPoly(x,n,pts){let m=1e9;for(let i=0;i<pts.length;i++){const [ax,an]=pts[i];if(pts.length===1||i===pts.length-1){m=Math.min(m,Math.hypot(ax-x,an-n));continue;}const [bx,bn]=pts[i+1],dx=bx-ax,dn=bn-an,L=dx*dx+dn*dn||1e-9,t=Math.max(0,Math.min(1,((x-ax)*dx+(n-an)*dn)/L));m=Math.min(m,Math.hypot(ax+t*dx-x,an+t*dn-n));}return m;}
// ---------- MISSIES (Christian 21 nov: 'interessantere missies dan 5 km rechtuit') ----------

/* #94 (7 dec): de pool alleen uit ingebakken data (OSM-regio, steden, velden, plaatsen.txt), niet uit geladen tegels, en op naam gesorteerd:
   dan is de reeks en de dagelijkse uitdaging voor iedereen gelijk, waar je ook eerder was (vangnet d_gen_deterministic) */
const MPT0=()=>{const L={};for(const f of TASKF)if(f.t==='L'&&!f.tile)L[f.name]=f.pts[0];for(const c of CITYXY)if(!c.tile)L[c.nm]=[c.x,c.n];for(const [ic,nm,lo,la,g] of FIELDS)L[(g?'Zweefveld ':'Vliegveld ')+nm]=proj(lo,la);
  for(const t of TOWNXY)if(!t.tile&&!L[t.nm])L[t.nm]=[t.x,t.n];for(const p of NL_PLACES)if(p.k!=='v'&&!L[p.nm])L[p.nm]=[p.x,p.n];Object.assign(L,MPT_EXTRA);return Object.fromEntries(Object.entries(L).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0));};
const MPT=()=>{const L=MPT0();for(const p of NL_PLACES)if(p.k==='v'&&!L[p.nm])L[p.nm]=[p.x,p.n];/* #15: kleine dorpen alleen als doel van vaste missies (De Cocksdorp), niet in de generatorpool */for(const f of TASKF)if(f.t==='L'&&!L[f.name])L[f.name]=f.pts[0];for(const c of CITYXY)if(!L[c.nm])L[c.nm]=[c.x,c.n];for(const t of TOWNXY)if(!L[t.nm])L[t.nm]=[t.x,t.n];return L;};/* #94: ingebakken eerst (zelfde plek als de generator), tegels vullen alleen aan */
/* #67 (5 dec): alle steden en dorpen van heel NL (data/plaatsen.txt, tools/build_places.py) voor missies, ook als de tegel nog niet geladen is; geen labels */
const NL_PLACES=(DATA.plaatsen||'').split('\n').filter(l=>l&&l[0]!=='#').map(l=>{const [nm,lo,la,k]=l.split('|');const [x,n]=proj(+lo,+la);return {nm,x,n,k};});const MPT_EXTRA={};// MPT_EXTRA: alleen voor tests (AIRAC-vangnet)
const misDone=()=>{try{return JSON.parse(localStorage.getItem('l3d_missies')||'[]')}catch(_){return []}};
// ---------- DAGELIJKSE UITDAGING (BACKLOG P2-D, Christian 23 nov) ----------
// Iedereen krijgt per dag (Nederlandse datum) per toestel dezelfde uitdaging: generator met datum-seed, niveau 4 (twee keerpunten).
// Lokaal (localStorage, geen ID's): beste sterren per dag en de reeks opeenvolgende dagen. Delen = tekst, geen account.
const DAY_L=4;
function daySeed(){return perMinuut('dag',daySeed0);}
function daySeed0(){const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).map(x=>[x.type,x.value]));return +(p.year+p.month+p.day);}
function dayLog(){try{return JSON.parse(localStorage.getItem('l3d_dag')||'{}')}catch(_){return {}}}
function dayRecord(m,n){try{const d=dayLog(),k=String(m.day);d[k]=Math.max(d[k]||0,n);localStorage.setItem('l3d_dag',JSON.stringify(d));}catch(_){}}
function dayStreak(){const d=dayLog();let s=0;const t=new Date(Date.UTC(Math.floor(daySeed()/1e4),Math.floor(daySeed()/100)%100-1,daySeed()%100));
  for(;;s++){const k=t.toISOString().slice(0,10).replace(/-/g,'');if(!d[k]){if(s===0){t.setUTCDate(t.getUTCDate()-1);const k2=t.toISOString().slice(0,10).replace(/-/g,'');if(d[k2])continue;}break;}t.setUTCDate(t.getUTCDate()-1);}return s;}
function dayShareText(m,n){const s=String(m.day);return `Luchtruim 3D · uitdaging ${s.slice(6)}-${s.slice(4,6)} (${AC[m.ac].name.toLowerCase()}) · ${'⭐'.repeat(n)}${'☆'.repeat(5-n)} · reeks ${dayStreak()} ${dayStreak()===1?'dag':'dagen'} · luchtruim3d.nl`;}
function startDay(){app.DAY_REQ=app.ACTYPE;newTask();hudTick();}
async function dayShare(){const m=app.LAST_DAY;if(!m)return;const t=dayShareText(m.m,m.n);try{if(navigator.share){await navigator.share({text:t});return;}}catch(_){}
  try{await navigator.clipboard.writeText(t);app.NOTICE=app.NOTICE.replace(/📋 Delen/,'✓ Gekopieerd');hudTick();}catch(_){prompt('Kopieer:',t);}}
function misMark(id){try{const d=misDone();if(!d.includes(id)){d.push(id);localStorage.setItem('l3d_missies',JSON.stringify(d));document.body.classList.remove('nieuw');}}catch(_){}}
function misFree(x,n,alt){if(x<gx0+4||x>gx1-4||n<gn0+4||n>gn1-4||!inNL(x,n))return false;if(hgNear(x,n,2.6).some(h=>alt<=h.topA+700))return false;/* niet starten naast een ENR 5.5-terrein: anders eerst een waarschuwing i.p.v. de opdracht (full suite 21 nov) */if(obNear(x,n,1.5,alt-300).length)return false;const fs=applies(kolom(x,n),alt);return !needsClr(governing(fs))&&!fs.some(f=>['P','R','UAS','PJA','TRA','TSA'].includes(f.layer)||rmzLive(f));}
const MIS_ST=new Map();function misStart(m){if(MIS_ST.has(m.id))return MIS_ST.get(m.id);return app.metKist(m.ac,()=>misStart1(m));}
function misStart1(m){if((m.t||m.udp)&&!atT(misT(m)))return atMisTime(()=>misStart(m),m);/* #43: eigen tijd geldt altijd, wie het ook vraagt */const W0=WIND;zetWind(m.wind||null);try{const r=misStart0(m);MIS_ST.set(m.id,r);return r;}finally{zetWind(W0);}}
/* 5 dec: met #8 (omkeerruimte) kwam 'tmam' 16 km van Reusel te liggen; de rechte lijn liep over België, de planner blijft in NL → geen route zonder klaring, leerdoel weg (d_stars). Startlijn moet binnen NL blijven. */
const lineInNL=(x,n,g)=>{const d=Math.hypot(g[0]-x,g[1]-n);for(let s=0;s<=d;s+=.5)if(!inNL(x+(g[0]-x)*s/d,n+(g[1]-n)*s/d))return false;return true;};
function misStart0(m){const L=MPT(),g=L[m.legs[0]];if(!g)return null;const al=m.alt;
  if(m.start){const [x,n]=proj(...m.start),hdg=Math.round((Math.atan2(g[0]-x,g[1]-n)*180/Math.PI+360)%360);return misFree(x,n,al)&&!planBlocked(x,n,al,true,.6)&&startRoom(x,n,al,hdg,m.ac,m.wind)?{x,n,alt:al,hdg}:null;}/* #44: vaste startplek (de wind hoort bij deze lijn); niet vrij na een AIRAC-wissel = missie overslaan */
  for(let d=9;d<=(m.ac==='balloon'?18:m.ac==='para'?14:basis(m.ac)==='motor'?34:22);d+=1.5)for(let k=0;k<36;k++){const brg=(k*10+(m.ac==='balloon'?0:5))%360;const to=(brg+180)%360;// brg = richting vanaf het doel naar de start
    if(m.ac==='balloon'&&!balloonReach(to))continue;const x=g[0]+Math.sin(brg*Math.PI/180)*d,n=g[1]+Math.cos(brg*Math.PI/180)*d;
    if(!misFree(x,n,al)||!misFree(x+Math.sin(to*Math.PI/180)*1.5,n+Math.cos(to*Math.PI/180)*1.5,al)||planBlocked(x,n,al,true,.6)||!startRoom(x,n,al,to,m.ac)||(m.ac!=='balloon'&&!lineInNL(x,n,g)))continue;/* 25 nov: start ruim (0,6 km, ±150 ft) buiten klaringsgebieden: niet op de grens */
    if(m.ac==='balloon'){if(m.les&&!driftHits(x,n,300,d*1.2,m.les)||m.kies&&driftMist(x,n,al,d*1.4,g)<2)continue;/* kies (#216): op de starthoogte blijven hangen mag het doel niet halen, anders hoef je geen hoogte te kiezen */if(!balloonPlan(x,n,g,d,al))continue;return {x,n,alt:al,hdg:Math.round(to)};}
    /* #216: niet alleen de lijn zelf, ook de lijnen 500 m links en rechts ervan. 'Langs Witten' sneed EHR65 over 150 m: wie iets scheef vloog, kwam het lesgebied nooit tegen */
    const ux=(g[0]-x)/d,un=(g[1]-n)/d,raakt=o=>{for(let s2=0;s2<=d;s2+=.25)if(featsAt(x+ux*s2+un*o,n+un*s2-ux*o).some(f=>f.ident===m.les&&f.lo<=al&&f.hi>al))return true;return false;},hit=!m.les||raakt(0)&&raakt(-.5)&&raakt(.5);
    if(hit)return {x,n,alt:al,hdg:Math.round(to)};}return null;}

const LVL=['','makkelijk','medium','pittig'];
function misRef(m,st){const L=MPT();let p=[st.x,st.n],d=0;for(const nm of m.legs){const q=L[nm];d+=Math.hypot(q[0]-p[0],q[1]-p[1]);p=q;}return d;}// rechte lijn start → keerpunten
const misStars=()=>{try{return JSON.parse(localStorage.getItem('l3d_sterren')||'{}')}catch(_){return {}}};
function misStar(id,n){try{const s=misStars();if(!(s[id]>=n)){s[id]=n;localStorage.setItem('l3d_sterren',JSON.stringify(s));}}catch(_){}}
const MIS_LIM=ac=>ac==='balloon'?1.6:1.35;
function misScore(fl){// #31 (4 dec): 5 sterren, elk los te halen: ⭐ gehaald · ⭐ zonder overtreding · ⭐ strakke route (≤ 1,35× de rechte lijn; ballon 1,6×) · ⭐ radio (verplichte oproep/klaring gedaan, oproep en readback in één keer goed) · ⭐ marge (nergens binnen 200 ft boven of onder een grens die je niet in mocht)
  const r=app.MREF>0?app.MDIST/app.MREF:1,lim=MIS_LIM(app.ACTYPE),miss=[...FAILS.values()].find(t=>/zonder (oproep|klaring)/.test(t))||(app.MISSION&&app.MISSION.call||[]).map(id=>LAYERS.find(f=>f.ident===id)).filter(f=>f&&!app.rmzOk(f,LAYERS.filter(g=>g.layer==='CTR'&&nextTo(f,g)))/* zelfde regel als het label OPGEROEPEN: één oproep geldt voor elke RMZ op die frequentie */).map(f=>app.short(f)+' niet opgeroepen')[0];/* #42: oproepmissie */
  const S=[[true,'doel'],[!fl&&!app.MLOW,fl?'overtreding':app.MLOW?'onder 1000 ft boven bebouwing (SERA.5005(f))':'geen overtreding'],[r<=lim,r<=lim?'strakke route':`route ${r.toFixed(1).replace('.',',')}× de rechte lijn`],
    [!miss&&!app.MRT.length,miss?'radio: '+miss:app.MRT.length?'radio: '+app.MRT[0]:CLR.size?'radio goed':'radio: niets verplicht'],
    [!app.MNEAR,app.MNEAR?`${app.MNEAR.d} ft ${app.MNEAR.side} ${app.short(app.MNEAR.f)} (marge 200 ft)`:'200 ft marge']];
  const n=S.filter(x=>x[0]).length;return {n,S,txt:`${n}/5 ⭐ <span class="stars${n===5?' alle':''}">`+S.map(([ok,t])=>`<span class="${ok?'son':'soff'}">${ok?'⭐':'☆'} ${t}</span>`).join('')/* scheidingsteken via CSS (#93: op smalle schermen alleen tussen de zichtbare gemiste sterren) */+'</span>'};}
const MIS_ORDER=['vught','tmag','assen','terlet','volkel','gouda','maldeng','torens','volkelm','tmam','gilze','lichtstad','kooy','harlingen','harlingz','texel','arnhem','lely','peel','groningen','teuge','rotterdam','twente','vaals','zijvught','zijolde','bwaal','boost','bvught','bmaas','bassen','bwijk','bgilze','btra','pvught','prdam','pbergen','pwitten','poldeb','plely','udag','uschoon','ukooy','uolde','uharen','udonker','hschip','hgrond','hrmz','hnacht','hgrens','hlaat'];// gemeten zwaarte (25 nov): keerpunten + meldingen + klaring + hoogtewissel + afstand; zie docs/MISSIES.md
const misSeries=ac=>MISSIONS.filter(m=>m.ac===ac).sort((a,b)=>a.lvl-b.lvl||((MIS_ORDER.indexOf(a.id)+1)||999)-((MIS_ORDER.indexOf(b.id)+1)||999));// opdracht B: makkelijk → medium → pittig
/* #88 (Christian 6 dec, #41): door naar de volgende missie pas met ≥ 4 van de 5 ⭐ (harde eis). 'Doel' en 'geen overtreding' zijn al verplicht (anders niet gehaald). Gehaald zonder score (oude opslag, vóór #31) telt als door. */
const MIS_PASS=4,misPassed=(id,done=misDone(),st=misStars())=>done.includes(id)&&!(st[id]<MIS_PASS);
/* #103: niveaus die niet te maken zijn (GEN = null) en al gehaalde overslaan; vanaf de sonde telt de voortgang van die plek (id met @plek). Vóór 22 dec begon hij elke keer bij niveau 1 van de gewone reeks: na een geslaagde vlucht rond een plek, of boven een niet-maakbaar niveau, gaf 'Volgende' steeds dezelfde. */
const genId=(ac,L)=>'gen-'+ac+'-'+L+(app.GEN_AREA?'@'+app.GEN_AREA.join(','):'');
function nextGen(ac,done){const st=misStars();for(let L=1,nul=0;nul<4&&L<400;L++){if(misPassed(genId(ac,L),done,st))continue;const gk=genKey(ac,L,0);if(!app.GEN.has(gk))return {pending:gk,ac,L};const g=app.GEN.get(gk);if(g)return {m:g,st:MIS_ST.get(g.id)};nul++;}return null;}
/* #125 (Christian 9 dec: 'missie speelt op eigen tijd'): vaste missies rekenen en vliegen op een vaste werkdag (di 10:00, militaire CTR's open, binnen de UDP).
   Zo slaat ▶ 's avonds of in het weekend geen missie stil over en is 'Volgende' in de lijst ook wat ▶ start. Terug naar de kaart = je eigen tijd terug. */
/* #43 (22 dec): een missie mag een eigen tijd hebben (m.t), bv. zaterdag: dezelfde route, maar de toren is dicht en er geldt een RMZ. MIS_T = de tijd van de missie die nu speelt. */

/* #176: een ULV-missie kan een klok hebben: m.udp = zoveel minuten vóór het einde van de daglichtperiode vertrek je (GEN 2.7, van de dag zelf). De klok loopt mee met de vliegtijd (misKlok). */
const misT=m=>m&&m.udp?{...MIS_TD,min:udpNow(MIS_TD).to-m.udp}:m&&m.t||MIS_TD;
let KLOK=0;function misKlok(s){if(!app.MIS_T0||!app.MISSION||!app.MISSION.udp)return false;const T=app.MIS_T,a=T.min;KLOK+=s;T.min=misT(app.MISSION).min+Math.floor(KLOK/60);if(T.min!==a&&app.CUSTOM.min===a)app.CUSTOM.min=T.min;return T.min!==a;}
const klokStand=v=>v===undefined?KLOK:(KLOK=v);/* #212: bewaard bij weggaan */
const udpNog=()=>app.MISSION&&app.MISSION.udp&&app.MIS_T0?udpNow(MIS_TD).to-app.MIS_T.min:null;
const atT=T=>app.TIMEMODE==='custom'&&app.CUSTOM.dow===T.dow&&app.CUSTOM.min===T.min&&!!app.CUSTOM.hol===!!T.hol;
function atMisTime(fn,m){const T=misT(m);if(atT(T)||(app.MIS_T0&&T===app.MIS_T))return fn();const o={m:app.TIMEMODE,c:app.CUSTOM};app.TIMEMODE='custom';app.CUSTOM={...T};applyTime();try{return fn();}finally{app.TIMEMODE=o.m;app.CUSTOM=o.c;applyTime();}}
function misTimeOn(m,door){if(app.MIS_T0)return;if(!door)KLOK=0;app.MIS_T=misT(m);if(m&&m.udp)app.MIS_T.min+=Math.floor(KLOK/60);app.MIS_T0={m:app.TIMEMODE,c:app.CUSTOM};app.TIMEMODE='custom';app.CUSTOM={...app.MIS_T};applyTime();}
function misTimeOff(){if(!app.MIS_T0)return;const o=app.MIS_T0;app.MIS_T0=null;if(app.TIMEMODE==='custom'&&app.CUSTOM.dow===app.MIS_T.dow&&app.CUSTOM.min===app.MIS_T.min&&!app.CUSTOM.hol){app.TIMEMODE=o.m;app.CUSTOM=o.c;}applyTime();}/* zelf de tijd veranderd tijdens de missie? dan blijft die staan */
function nextMission(ac){if(app.RELAX)return null;const done=misDone();
  if(app.PLAY_REQ&&app.PLAY_REQ.ac===ac){const id=app.PLAY_REQ.id,m=MISSIONS.find(x=>x.id===id),g=/^gen-[a-z]+-(\d+)$/.exec(id);
    if(g&&!app.GEN.has(genKey(ac,+g[1],0)))return {pending:genKey(ac,+g[1],0),ac,L:+g[1]};/* blijft staan tot de uitdaging gemaakt is (callback → newTask) */app.PLAY_REQ=null;
    if(m){const st=atMisTime(()=>{const st=misStart(m);return st&&misVerify(m,st)?st:null;},m);if(st)return {m,st};}
    else if(g){const gm=app.GEN.get(genKey(ac,+g[1],0));if(gm)return {m:gm,st:MIS_ST.get(gm.id)};}}
  if(app.GEN_HERE)return nextGen(ac,done);
  if(app.DAY_REQ===ac){const sd=daySeed(),key=ac+DAY_L+'d'+sd;if(!app.GEN.has(key))return {pending:key,ac,L:DAY_L,seed:sd};app.DAY_REQ=null;const g=app.GEN.get(key);if(g)return {m:g,st:MIS_ST.get(g.id)};}const stars=misStars();for(const m of misSeries(ac)){if(m.ac!==ac||misPassed(m.id,done,stars))continue;const st=atMisTime(()=>{const s=misStart(m);return s&&misVerify(m,s)?s:null;},m);if(st)return {m,st};}/* na een AIRAC onhaalbaar? overslaan, nooit aanbieden */
  // vaste reeks klaar → gegenereerde uitdagingen, oplopend (besluit 23 nov); alleen missies met een bewezen route zonder klaring
  return nextGen(ac,done);}
// ---------- missie eerst zelf volledig vliegen (Christian 25 nov) ----------
// Loopt de route van de planner af in stappen van 0,1 km (stijgen/dalen op de plek, zoals cirkelen) en past dezelfde regels toe als
// FAILS in de app: nooit in P/PJA/UAS, geen klaringsgebied zonder klaring (allowClr: klaring mag, alleen voor vaste klaringsmissies),
// RMZ = oproepen (kan altijd). Ballon: het hoogteplan met 500 ft/min. Pas als dit slaagt, krijgt de speler de missie.
const MIS_OK=new Map();
/* review 23 dec: dwars door Oldebroek (R, H24 verboden) gaf 'geslaagd, 5/5'. Verboden = P, PJA, drones, een R-gebied dat volgens de AIP-tijden nu actief is, en in een gangmissie de twee wanden (ook TRA/TSA: kan actief zijn). Eén regel voor overtreding, margester en vlucht-check. */
const noGo=(f,m)=>['P','PJA','UAS'].includes(f.layer)||(f.layer==='R'&&rNu(f.ident)===true)||!!(m&&m.gang&&['R','TRA','TSA'].includes(f.layer)&&m.gang.ids.includes(f.ident))||geenXpdr(f);
const noGoTxt=f=>f.layer==='TMZ'?app.nm(f).replace(/^(?!RTMZ)(TMZ )?/i,'TMZ ')+'. Een transponder is daar verplicht en een paraglider heeft er geen'/* Christian 2 jan: 'niet helemaal duidelijk waarom de missie gefaald was' */:({P:'verboden gebied ',PJA:'paradropzone ',UAS:'dronegebied ',R:'beperkt gebied '}[f.layer]||(isMil(f)?'militair gebied ':'tijdelijk gebied '))+app.nm(f).replace(/^(verboden|para|drones?|beperkt)\s+/i,'');
function misFailAt(x,n,alt,allowClr){const ins=applies(kolom(x,n),alt).filter(f=>f.layer!=='LFA');if(ins.some(f=>noGo(f)))return true;return !allowClr&&needsClr(governing(ins));}
function misVerify(m,st){if(MIS_OK.has(m.id))return MIS_OK.get(m.id);return app.metKist(m.ac,()=>misVerify1(m,st));}
function misVerify1(m,st){if((m.t||m.udp)&&!atT(misT(m)))return atMisTime(()=>misVerify(m,st),m);const L=MPT(),W0=WIND;zetWind(m.wind||null);let ok=true,from=[st.x,st.n],alt=st.alt;
  try{for(const nm of m.legs){const g=L[nm];if(!g){ok=false;break;}
    if(m.ac==='balloon'){const d=Math.hypot(g[0]-from[0],g[1]-from[1]),pl=balloonPlan(from[0],from[1],g,d,alt);if(!pl){ok=false;break;}
      let bad=false;if(!balloonSim(from[0],from[1],g,d,alt,...pl,(x,n,a)=>{if(misFailAt(x,n,a,false))bad=true;})||bad){ok=false;break;}from=g;continue;}
    {const d=Math.hypot(g[0]-from[0],g[1]-from[1]);let ok2=true;for(let t=0;t<=d&&ok2;t+=.1)if(misFailAt(from[0]+(g[0]-from[0])*t/d,from[1]+(g[1]-from[1])*t/d,alt,!m.gen))ok2=false;
      if(ok2){from=g;continue;}}// snel: de rechte lijn kan al (vaste missies: klaring mag) → geen planner nodig
    let r=planRoute(from,g,alt,{ac:m.ac,noClr:m.call&&m.gen?'rmz':true}),clr=false;if(!r&&!m.gen){r=planRoute(from,g,alt,{ac:m.ac});clr=true;}// vaste klaringsmissie: klaring lukt altijd (opnieuw vragen)
    if(!r){ok=false;break;}
    for(let k=1;k<r.length&&ok;k++){const a=r[k-1],b=r[k],d=Math.hypot(b.x-a.x,b.n-a.n);
      for(let h=a.alt;h!==b.alt;h+=Math.sign(b.alt-h)*Math.min(50,Math.abs(b.alt-h)))if(misFailAt(a.x,a.n,h,clr))ok=false;
      for(let t=0;t<=d&&ok;t+=.1)if(misFailAt(a.x+(b.x-a.x)*t/(d||1),a.n+(b.n-a.n)*t/(d||1),b.alt,clr))ok=false;}
    if(!ok)break;from=g;alt=r[r.length-1].alt;}}finally{zetWind(W0);}
  MIS_OK.set(m.id,ok);return ok;}
function misLegGoal(m,i){const L=MPT(),p=L[m.legs[i]];return {x:p[0],n:p[1],name:m.legs[i]};}
function misTask(m,i){const g=misLegGoal(m,i);return (m.ac==='balloon'?'Drijf naar ':'Vlieg naar ')+`<b>${g.name}</b>`+(m.legs.length>1?` (${i+1}/${m.legs.length})`:'');}
function misLesson(m){return `<br>🎓 ${m.goal}`+misLesson0(m);}
function misLesson0(m){const fs=[...new Set([...(m.teach||[m.les]),...[...FAILS.keys()]])].map(id=>LAYERS.find(f=>f.ident===id)).filter(Boolean).slice(0,2);
  return fs.map(f=>`<br>📘 <b>${app.short(f)}</b> · ${f.loTxt}–${f.hiTxt}: ${({P:'nooit in, op geen enkele hoogte binnen de grenzen',R:R_AIP[f.ident]?rTxt(f.ident).replace(/\.$/,''):'beperkt gebied: alleen als het niet actief is',CTR:'klaring nodig'+(f.cls?' (klasse '+f.cls+')':''),TMA:f.cls==='A'?'geen VFR (klasse A)':'klaring nodig'+(f.cls?' (klasse '+f.cls+')':''),RMZ:'eerst oproepen op de radio',TMZ:geenXpdr(f)?'transponder verplicht, dus zonder transponder blijf je eruit':'transponder aan',PJA:'parachutisten: status opvragen',UAS:'drones: blijf weg als het actief is',TRA:'militair, actief per '+(viaNotam(f)?'':'AUP/UUP of ')+'NOTAM; dan verboden zonder toestemming (ENR 5.2); status in de lucht: Dutch MIL Info 132.350',TSA:MEM[f.ident]?memTxt(f.ident).replace(/^./,c=>c.toLowerCase()).slice(0,-1):(isMil(f)?'militair':'drones')+', actief per NOTAM; dan verboden zonder toestemming (ENR 5.2); status in de lucht: Dutch MIL Info 132.350'})[f.layer]||'check de AIP'}.${app.aipA(f,' ')}${m.how&&{om:1,onder:1,over:1}[m.how[f.ident]]?` <i>${m.ac==='balloon'?'Hoogteplan':'Route zonder klaring'}: ${({om:m.ac==='balloon'?'erlangs':'eromheen',onder:'eronderdoor, onder '+f.loTxt,over:'eroverheen, boven '+f.hiTxt})[m.how[f.ident]]}.</i>`:''}`).join('')+(m.tip?`<br>📘 ${m.tip}`:'')+'<br><small>Vereenvoudigd; de AIP is leidend.</small>';}
return {TASKF,balloonReach,pickTask,GLINES,goalDist,goalNear,nearRing,distPoly,MPT0,MPT,NL_PLACES,MPT_EXTRA,misDone,DAY_L,daySeed,dayLog,dayRecord,dayStreak,dayShareText,startDay,dayShare,misMark,misFree,MIS_ST,misStart,lineInNL,LVL,misRef,misStars,misStar,MIS_LIM,misScore,MIS_ORDER,misSeries,MIS_PASS,misPassed,genId,nextGen,atMisTime,misTimeOn,misTimeOff,misKlok,klokStand,udpNog,nextMission,MIS_OK,noGo,noGoTxt,misVerify,misLegGoal,misTask,misLesson};}
