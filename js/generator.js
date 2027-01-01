/* De missiegenerator (#54): oefenvluchten per niveau, elk zonder klaring haalbaar, met leerdoel uit de geplande route.
   maakGenerator(app) geeft de functies terug; rekenen gaat in plakjes (genAsync), zodat de pagina nooit vastzit. app = zie 'const APP' in index.html. */
import {AIPINFO} from 'app/aip';
import {HGT,hgPag} from 'app/gebied';
import {LON0,LAT0,KX,KY,proj,gx0,gn0,gx1,gn1,insideRing} from 'app/geo';
import {MEM,needsClr,applies,rNu,rmzLive} from 'app/regels';
import {inRegion} from 'app/tegels';
import {WIND,KIST,SCHERM,zetWind,windAt,basis,cijfers} from 'app/vlucht';

export function maakGenerator(app){
const {LAYERS,TILE_ST,tileLoad,genTiles,featsAt,inNL,genKey,balloonPlan,balloonSim,planNo,PLAN_BAD,planBlocked,planRoute,MPT0,MPT,DAY_L,misFree,MIS_ST,lineInNL,MIS_LIM,atMisTime,MIS_OK,misVerify,startRoom}=app;
// ---------- missiegenerator ----------
// Elke uitdaging is 100% haalbaar: de 3D-planner vindt een route zónder klaring (omvliegen, stijgen of dalen), dus ook als de toren weigert.
// Moeilijker per niveau: meer keerpunten, meer gebieden op de rechte lijn, hoogtewissels nodig, grotere omweg. Zelfde niveau = zelfde missie (seed).
const GEN=new Map(),ZAAD={glider:11,motor:23,balloon:37,para:41,ulv:43,heli:47};
function rng(seed){return ()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};}
/* heel NL (28 nov): start je via de sonde buiten het kerngebied, dan maakt de generator uitdagingen rond die plek (≤ 40 km). Dagelijkse uitdaging blijft in het kerngebied (zelfde voor iedereen). */
function genPool(ac,area){const L=MPT0(),out=[],nMax=proj(5.5,51.98)[1];for(const [nm,p] of Object.entries(L)){const [x,n]=p;if(/^(Lommel|Turnhout|Arendonk|Neerpelt|Hamont|Bimmen)$/.test(nm)/* buitenland: geen luchtruimdata */||(area?Math.hypot(x-area[0],n-area[1])>40:(n>nMax||!inRegion(x/KX+LON0,n/KY+LAT0)))/* kerngebied: Brabant, Rivierenland, Arnhem–Nijmegen. 4 dec: alleen de ingebakken regio, niet wat er toevallig aan tegels geladen is (anders hangt de reeks, en de dagelijkse uitdaging, af van waar je eerder was) */||!inNL(x,n)||x<gx0+5||x>gx1-5||n<gn0+5||n>gn1-5)continue;
  if(planBlocked(x,n,1000,true,.3,[x,n])&&planBlocked(x,n,500,true,.3,[x,n]))continue;out.push({nm,x,n});}return out;}// doelen buiten CTR's en verboden gebieden
function lineAreas(a,b,alt){const d=Math.hypot(b[0]-a[0],b[1]-a[1]),on=new Map();for(let s2=0;s2<=d;s2+=.3){const x=a[0]+(b[0]-a[0])*s2/d,n=a[1]+(b[1]-a[1])*s2/d;
  for(const f of applies(featsAt(x,n),alt))if(planNo(f)||needsClr(f))on.set(f.ident,f);for(const h of app.HG)if(Math.hypot(h.x-x,h.n-n)<h.r+.3&&alt<=h.topA+700&&Math.hypot(h.x-b[0],h.n-b[1])>1.5)on.set('HG'+h.nm,{ident:'HG'+h.ident,layer:'HG',name:h.nm});}return [...on.values()];}
/* #86 (Christian 5 dec, #39 punt 7): reeks en dagelijkse uitdaging ook buiten Brabant. Niveau 1–2 in het kerngebied (beginners); vanaf 3 per niveau een andere streek, de dagelijkse uitdaging per dag (voor iedereen gelijk). Lukt een streek niet, dan slaat de app het niveau over (nextGen). */
const GEN_REG=[null,[4.80,52.62],[5.80,53.08],[6.60,52.95],[6.45,52.25],[3.85,51.50],[5.95,51.20]].map(c=>c&&proj(c[0],c[1]));
const genReg=(L,seed)=>seed?(seed%3===0?null/* #80: corridor-dag in het kerngebied (lage plafonds: TMA Eindhoven/Schiphol) */:GEN_REG[seed%GEN_REG.length]):L<=2?null:GEN_REG[(L-3)%GEN_REG.length];
/* #40 (23 dec): het leerdoel komt uit wat de route zonder klaring écht doet, niet uit een algemene zin over de rechte lijn. Na het kiezen van de missie loopt een sonde
   langs die route (genTrack) en meet per gebied op de rechte lijn hoe de route het oplost: eromheen, eronderdoor of eroverheen (genHow). Het zwaarste daarvan wordt het ene leerdoel,
   met de grens uit de AIP-data erbij; de uitleg na afloop zegt het per gebied. genNear telt ook wat de route zelf raakt (binnen 1 km of 500 ft): daar zit een plafond per niveau op.
   Alles onder het laadscherm (in de generator), niets tijdens het vliegen. */
function genTrack(m,st,rts){const L=MPT(),out=[],W0=WIND;zetWind(m.wind||null);let from=[st.x,st.n],alt=st.alt;
  try{m.legs.forEach((nm,i)=>{const g=L[nm];if(!g)return;
    if(m.ac==='balloon'){const d=Math.hypot(g[0]-from[0],g[1]-from[1]),pl=rts?rts[i]:balloonPlan(from[0],from[1],g,d,alt);/* rts: wat de generator al rekende (ballon: het hoogteplan), anders opnieuw */if(pl)balloonSim(from[0],from[1],g,d,alt,...pl,(x,n,a)=>out.push({x,n,alt:a}));from=g;return;}
    const r=rts?rts[i]:planRoute(from,g,alt,{ac:m.ac,noClr:true,limit:120000});if(!r){from=g;return;}
    for(let k=1;k<r.length;k++){const a=r[k-1],b=r[k],d=Math.hypot(b.x-a.x,b.n-a.n);for(let t=0;t<=d;t+=.2)out.push({x:a.x+(b.x-a.x)*t/(d||1),n:a.n+(b.n-a.n)*t/(d||1),alt:b.alt});}
    from=g;alt=r[r.length-1].alt;});}finally{zetWind(W0);}return out;}
const genIn=(f,p)=>f.rings.some(r=>p.x>=r.bb[0]&&p.x<=r.bb[2]&&p.n>=r.bb[1]&&p.n<=r.bb[3]&&insideRing([p.x,p.n],r));
function genHow(tr,ar){const how={};for(const f of ar){if(f.layer==='HG'){const h=app.HG.find(h=>'HG'+h.ident===f.ident);if(h)how[f.ident]=tr.some(p=>Math.hypot(h.x-p.x,h.n-p.n)<h.r)?'over':'om';continue;}
  let u=0,o=0,i=0;for(const p of tr){if(!genIn(f,p))continue;if(p.alt<f.lo)u++;else if(p.alt>=f.hi)o++;else i++;}how[f.ident]=i?'door':u&&u>=o?'onder':o?'over':'om';}return how;}
function genNear(tr,ar){const on=new Set(ar.map(f=>f.ident)),bad=f=>planNo(f)||needsClr(f);for(let k=0;k<tr.length;k+=3){const p=tr[k];
  for(const f of featsAt(p.x,p.n))if(bad(f)&&((p.alt<f.lo&&f.lo-p.alt<=500)||(p.alt>=f.hi&&p.alt-f.hi<=500)))on.add(f.ident);
  for(const [dx,dn] of [[1,0],[-1,0],[0,1],[0,-1]])for(const f of applies(featsAt(p.x+dx,p.n+dn),p.alt))if(bad(f))on.add(f.ident);}return on.size;}
const genCap=(ac,L)=>(ac==='balloon'?Math.min(1+Math.floor((L-1)/3),2):Math.min(1+Math.floor((L-1)/2),4))+2;/* plafond = het minimum op de rechte lijn + 2 (gemeten 23 dec: niveau 1–8 raakt 1–5 gebieden; +1 gooide op niveau 1 juist de les 'om P Vught' weg) */
/* waarom je eruit blijft, per soort (zelfde regels als de uitleg in misLesson0; klasse A = alleen IFR, ENR 1.4; TRA/TSA/R nooit 'inactief') */
const genWhy=f=>({P:'daar mag je nooit in',R:'in een beperkt gebied mag je alleen als het niet actief is',TRA:'het kan actief zijn (check AUP/UUP en NOTAM)',TSA:MEM[f.ident]?'daar kan een herdenking zijn (check NOTAM)':'het kan actief zijn (check AUP/UUP en NOTAM)',PJA:'daar kunnen parachutisten springen',UAS:'daar kunnen drones vliegen',TMZ:'zonder transponder mag je er niet in'})[f.layer]||(f.cls==='A'?'klasse A is alleen voor IFR':'erin mag niet zonder klaring');
function genGoal(ac,ar,how,lc){const pr=f=>{const h=how[f.ident];return !h||h==='door'?-1:(h==='om'?0:10)+({P:6,TMZ:5,R:5,TRA:4,TSA:4,PJA:3,UAS:3,HG:1})[f.layer]||(h==='om'?0:10)+2;};
  const f=lc&&how[lc.ident]==='onder'?lc:ar.slice().sort((a,b)=>pr(b)-pr(a))[0];if(!f||pr(f)<0)return null;const h=how[f.ident];
  if(f.layer==='HG'){const t=app.HG.find(t=>'HG'+t.ident===f.ident),w=HGT[t.typ].what.toLowerCase();return {f,goal:h==='over'?`Ruim over ${t.nm} heen: ${w} tot ${t.top} ft ${t.ref} (AIP ${hgPag(t)}), dus blijf er ruim boven.`:ac==='balloon'?`Langs ${t.nm}: ${w} tot ${t.top} ft ${t.ref} (AIP ${hgPag(t)}). Kies de hoogte waarop de wind je erlangs draagt.`:`Om ${t.nm} heen: ${w} tot ${t.top} ft ${t.ref} (AIP ${hgPag(t)}). Plan je bocht op tijd.`};}
  const s=app.short(f),w=genWhy(f);return {f,goal:h==='onder'?`${s}: daal op tijd onder ${f.loTxt}, want ${w}.`:h==='over'?`${s}: klim op tijd boven ${f.hiTxt}, want ${w}.`
    :ac==='balloon'?`Langs de ${s}: kies de hoogte waarop de wind je erlangs draagt, want ${w}.`:f.lo<=0&&!planNo(f)?`Om de ${s} heen: ${w}, en onderdoor kan niet (begint op de grond).`:`Om de ${s} heen: ${w}. Plan je bocht op tijd.`};}
function* genSteps(ac,L,seed=0){const key=genKey(ac,L,seed);if(GEN.has(key))return GEN.get(key);const reg=app.GEN_AREA&&!seed?app.GEN_AREA:genReg(L,seed);let m=yield* genSteps0(ac,L,seed,reg,key);
  if(!m&&reg&&!(app.GEN_AREA&&!seed)){GEN.delete(key);m=yield* genSteps0(ac,L,seed,null,key);}/* #86: lukt de streek niet, dan het kerngebied (elk niveau houdt een missie; testpoort 7 dec: zweef niveau 7 in Overijssel) */return m;}
function* genSteps0(ac,L,seed,area,key){const pool=genPool(ac,area);yield 0;if(!pool.length){GEN.set(key,null);return null;}/* fuzz 7 dec (seed 693799): lege pool (ballon vanaf de sonde) gaf pool[0]=undefined → TypeError; geen doelen = geen uitdaging, net als bij een mislukte zoektocht */let best=null,spare=null,over=null;const capC=genCap(ac,L);
  const WA=(L>=3&&L%2===1||seed%3===0&&seed>0)&&ac!=='balloon';/* #80 deel 2: ook elke 3e dagelijkse uitdaging */
  /* #80 deel 2 (Gemini via Christian 6 dec): corridor-doelen liggen bewust ónder een klasse A/C/D-volume met ondergrens 1000–1500 ft (op 2000 ft zit je erin) */
  const lowCeil=q=>applies(featsAt(q.x,q.n),2000).find(f=>needsClr(f)&&f.lo>=1000&&f.lo<=1500&&f.layer!=='CTR'),poolC=WA?pool.filter(q=>lowCeil(q)):[];
  /* #155 (22 dec): de ballonuitdaging ging vier dagen achter elkaar naar Swalmen (buurdagen = buurseeds, en weinig haalbare doelen). Elke plaats hoort bij één van de 5 dagen (naam-hash), dus
     hetzelfde eerste doel kan pas na 5 dagen terugkomen; de derde poging mag weer alles, zodat er altijd een missie is. */
  const dn=seed?Math.round(Date.UTC(Math.floor(seed/1e4),Math.floor(seed/100)%100-1,seed%100)/864e5):0,nmH=t=>{let h=7;for(const c of t)h=Math.imul(h,31)+c.charCodeAt(0)|0;return (h>>>3)%5;},dag=L0=>{const q=seed?L0.filter(p=>nmH(p.nm)===dn%5):L0;return q.length?q:L0;};
  for(let att0=0;att0<(WA?6:seed?7:3)&&!best&&!spare&&!over;att0++){const corr=WA&&att0<3,att=WA?att0%3:att0,r=rng(L*7919+ZAAD[ac]+att*104729+seed*131+(corr?7:0));
  const nl=ac==='balloon'?1:L<=2?1:L<=5||ac==='para'?2:3/* met 20 kt duren drie poten te lang */,minC=ac==='balloon'?Math.min(1+Math.floor((L-1)/3),2):Math.min(1+Math.floor((L-1)/2),ac==='para'?2:4)/* korte poten raken minder gebieden */,wantAlt=WA,alts=(app.GEN_AREA&&!seed)||corr?[2000]/* #50: vanaf de sonde start je op 2000 ft (Christian 5 dec), net als vrij vliegen. #80 (6 dec, idee Gemini): hoogte-uitdagingen ook op 2000 ft → je moet dalen onder een lage ondergrens (corridor); eerst 3 corridor-pogingen, dan precies de oude 3 (zelfde toeval) zodat geen niveau wegvalt */:basis(ac)==='motor'?[1000,1500,2000,2500]:[1000,1500,2000];
  for(let tr=0,planned=0;tr<300&&planned<(ac==='balloon'?30:8)&&!best;tr++){if(tr%3===2)yield 0;const alt=alts[Math.floor(r()*alts.length)],legs=[];const PL0=corr&&poolC.length?poolC:pool,PL=(seed?att0<5:att<2)?dag(PL0):PL0;/* 24 dec: met de ruimere lierzone lukte de eerste twee keer minder vaak; eerst vaker binnen de plaatsen van deze dag zoeken */let p=PL[Math.floor(r()*PL.length)];legs.push(p);
    for(let k=1;k<nl;k++){const c=pool.filter(q=>!legs.includes(q)&&Math.hypot(q.x-p.x,q.n-p.n)>(ac==='para'?4:6)&&Math.hypot(q.x-p.x,q.n-p.n)<(ac==='para'?12:20));if(!c.length)break;p=c[Math.floor(r()*c.length)];legs.push(p);}
    if(legs.length<nl)continue;{const pv=seed?null:GEN.get(genKey(ac,L-1,0));if(pv&&pv.legs[0]===legs[0].nm)continue;}/* niet twee keer achter elkaar hetzelfde doel */const W0=WIND;const wind=ac==='balloon'&&L>=3?{f0:180+r()*120,f1:240+r()*90,k0:6,k1:24}:null;if(ac==='balloon')zetWind(wind);
    const dd=ac==='para'?7+r()*(3+Math.min(L,5)):8+r()*(6+Math.min(L,8))+(basis(ac)==='motor'?6:0),b0=ac==='balloon'?windAt(alt).from-25:r()*360;let sx=null,sn=null;
    for(let k=0;k<12&&sx===null;k++){const brg=(b0+(ac==='balloon'?k*5:k*30))*Math.PI/180,x=legs[0].x+Math.sin(brg)*dd,n=legs[0].n+Math.cos(brg)*dd;if(misFree(x,n,alt)&&!planBlocked(x,n,alt,true,.6)&&startRoom(x,n,alt,ac==='balloon'?(windAt(alt).from+180)%360:(Math.atan2(legs[0].x-x,legs[0].n-n)*180/Math.PI+360)%360,ac))[sx,sn]=[x,n];}// ballon: bovenwinds van het doel
    zetWind(W0);if(sx===null)continue;
    let a=[sx,sn],areas=new Map();for(const q of legs){for(const f of lineAreas(a,[q.x,q.n],alt))areas.set(f.ident,f);a=[q.x,q.n];}
    if(areas.size<minC)continue;
    if(ac==='balloon'){zetWind(wind);const pl=balloonPlan(sx,sn,[legs[0].x,legs[0].n],dd,alt);zetWind(W0);planned++;yield 0;if(!pl)continue;
      const cb={id:'v'+tr+att+L+ac,ac,gen:true,legs:legs.map(q=>q.nm),wind};MIS_OK.delete(cb.id);if(!misVerify(cb,{x:sx,n:sn,alt}))continue;
      const cand={st:{x:sx,n:sn,alt,hdg:0},legs,areas:[...areas.values()],wind,plan:pl};cand.tr=genTrack(cb,cand.st,[pl]);cand.conf=genNear(cand.tr,cand.areas);if(cand.conf>capC){over=over||cand;continue;}/* #40: te druk voor dit niveau → alleen als er niets anders is */
      best=cand;break;}
    planned++;yield 0;let ok=true,len=0,ach=0,from=[sx,sn],al=alt;const rts=[];for(const q of legs){const pr=planRoute(from,[q.x,q.n],al,{ac,noClr:true,limit:120000});if(!pr){ok=false;break;}rts.push(pr);len+=pr.len;ach+=pr.alts.length-1;al=pr[pr.length-1].alt;from=[q.x,q.n];}
    if(!ok)continue;{let ref=0,p0=[sx,sn];for(const q of legs){ref+=Math.hypot(q.x-p0[0],q.n-p0[1]);p0=[q.x,q.n];}if(len>ref*(MIS_LIM(ac)-.05))continue;}/* #148: alle 5 sterren moeten te halen zijn, dus ook 'strakke route' */const cand={st:{x:sx,n:sn,alt,hdg:Math.round((Math.atan2(legs[0].x-sx,legs[0].n-sn)*180/Math.PI+360)%360)},legs,areas:[...areas.values()],ach};{const cv={id:'v'+tr+att+L+ac,ac,gen:true,legs:legs.map(q=>q.nm)};MIS_OK.delete(cv.id);if(!misVerify(cv,cand.st))continue;cand.tr=genTrack(cv,cand.st,rts);cand.conf=genNear(cand.tr,cand.areas);}if(cand.conf>capC){over=over||cand;continue;}/* #40: plafond aan het aantal gebieden dat de route raakt */if(wantAlt&&!ach){spare=spare||cand;continue;}cand.lc=corr&&poolC.includes(legs[0])?lowCeil(legs[0]):null;best=cand;}
  }
  best=best||spare||over;if(!best){GEN.set(key,null);return null;}
  const ar=best.areas,has=l=>ar.some(f=>f.layer===l),nm=f=>f.layer==='HG'?f.name:app.short(f);
  const how=genHow(best.tr,best.lc?[...ar,best.lc]:ar),gg=genGoal(ac,ar,how,best.lc);/* #40 */
  const goal=gg?gg.goal:best.lc?`${app.short(best.lc)}: daal op tijd onder ${best.lc.lo} ft, want erin mag niet zonder klaring.`:best.ach?'Hoogte als uitweg: daal onder een ondergrens of klim over een bovengrens (met marge).':has('P')||has('R')?'Om een verboden of beperkt gebied heen: plan je bocht op tijd.':has('TRA')||has('TSA')?'Militaire oefengebieden (TRA/TSA): als ze actief zijn, blijf je eruit; plan om of onderdoor.':ar.some(needsClr)?'Om een klaringsgebied heen, of erover/eronder: klaring vragen mag, maar hoeft niet.':'Lees vooruit: wat ligt er op je route?';
  const m={id:seed?`day-${seed}-${ac}`:`gen-${ac}-${L}`+(app.GEN_AREA?`@${app.GEN_AREA.join(',')}`:''),gen:true,day:seed||undefined,lvl:Math.min(3,1+Math.floor((L-1)/3)),genL:L,ac,goal,title:seed?'📅 Uitdaging van vandaag':`Oefenvlucht ${L}`,legs:best.legs.map(q=>q.nm),les:null,teach:[...new Set([gg&&gg.f,...ar].filter(f=>f&&f.layer!=='HG'&&how[f.ident]!=='door').map(f=>f.ident))].slice(0,2),dec:gg?gg.f.ident:undefined,how,conf:best.conf,cap:capC,lc:best.lc?best.lc.ident:undefined,alt:best.st.alt,wind:best.wind||undefined,
    brief:`${best.legs.map(q=>q.nm).join(' → ')}. `+(L<=3?`Op de rechte lijn: ${[...new Set(ar.map(nm))].slice(0,3).join(', ')}${ar.length>3?' en meer':''}. `:`Kijk zelf wat er op de rechte lijn ligt (${ar.length} gebieden). `)+(ac==='balloon'?'Er is altijd een hoogteplan dat het haalt.':'Er is altijd een route zonder klaring: om, over of onder.')};
  MIS_ST.set(m.id,best.st);GEN.set(key,m);return m;}
/* #42 (23 dec): elke zesde oefenvlucht (zweef en motor) is een oproepmissie: het doel ligt ín een RMZ, op zaterdag 14:00 als de militaire torens dicht zijn (ENR 2.2: SAT SUN HOL).
   SERA.6005(b): vóór je een RMZ in vliegt, meld je je op de radio; een klaring is niet nodig. De radioster krijg je hier alleen mét die oproep (misScore, m.call). Erboven langs kan, maar dan mis je de ster.
   Een TMZ telt niet mee: daar gaat het om de transponder, een oproep is er niet verplicht. Alles onder het laadscherm; elk rekenstapje zet de missietijd zelf aan en weer uit, zodat de klok van de gebruiker nooit verspringt. */
const CALL_T={dow:6,min:14*60,hol:false},genIsCall=(ac,L,seed)=>!seed&&ac!=='balloon'&&L%6===0;
/* #44 (24 dec): niveau 10, 16, 22 … (zweef en motor) = zijwind. De rechte lijn is vrij en loopt 0,7–2 km langs een CTR, P- of R-gebied, maar de wind staat er dwars op: houd je alleen je neus op het doel gericht, dan
   drijf je het gebied in (nagerekend: zelfde koers, wind erbij → erin). Tegen de wind in sturen is de les. Missietijd di 10:00. */
const genIsWind=(ac,L,seed)=>!seed&&ac!=='balloon'&&L>=10&&L%6===4;
/* waar kom je uit als je de koers van de rechte lijn aanhoudt? true = het gebied in (of door een ander gebied heen) */
function windIn(st,g,wind,kt,f){const d=Math.hypot(g[0]-st.x,g[1]-st.n),h=Math.atan2(g[0]-st.x,g[1]-st.n),t=wind.k0/kt,to=(wind.f0+180)*Math.PI/180;for(let s=0;s<=d;s+=.1)if(genInR(f,st.x+Math.sin(h)*s+Math.sin(to)*s*t,st.n+Math.cos(h)*s+Math.cos(to)*s*t))return s;return null;}
function* genWind(ac,L,key){const T={t:GANG_T},area=app.GEN_AREA,at=(f,w)=>atMisTime(()=>{const o=WIND;zetWind(w||null);try{return f();}finally{zetWind(o);}},T),r=rng(L*3571+ZAAD[ac]+(area?Math.round(area[0]*31+area[1]*17):0)),pv=GEN.get(genKey(ac,L-1,0)),alt=1000+500*Math.floor(r()*2),kt=cijfers(ac).kt;
  const Z=at(()=>genWall(alt).filter(f=>/^EH/.test(f.ident)&&f.lo<=500&&f.hi>alt+200&&(f.layer==='P'||(f.layer==='R'&&rNu(f.ident)===true)/* alleen als erin vliegen ook echt fout is */||(f.layer==='CTR'&&needsClr(f)))&&(!area||Math.hypot(f.lp[0]-area[0],f.lp[1]-area[1])<40)&&!/^EHAA/.test(f.ident))),PL=Object.entries(MPT0());yield 0;if(!Z.length)return null;
  for(let tr=0,plan=0;tr<400&&plan<40;tr++){if(tr%4===3)yield 0;const f=Z[Math.floor(r()*Z.length)],th=r()*2*Math.PI,ux=Math.sin(th),un=Math.cos(th),zij=r()<.5?1:-1,vx=-un*zij,vn=ux*zij;
    let p=null,b=-1e9;for(const R of f.rings)for(const q of R){const d=q[0]*ux+q[1]*un;if(d>b){b=d;p=q;}}/* verste punt naar buiten = daar raakt de lijn bijna */
    const Q=PL.filter(([nm,[x,n]])=>{const dx=x-p[0],dn=n-p[1],o=dx*ux+dn*un,l=dx*vx+dn*vn;return o>.8&&o<2.4&&l>2&&l<9&&inNL(x,n)&&x>gx0+5&&x<gx1-5&&n>gn0+5&&n<gn1-5&&!(pv&&pv.legs[0]===nm);});if(!Q.length)continue;
    const [nm,[gx,gn]]=Q[Math.floor(r()*Q.length)],o=.8+r()*1.2,l=(basis(ac)==='motor'?10:7)+r()*4,x=p[0]+ux*o-vx*l,n=p[1]+un*o-vn*l,k=ac==='para'?5+Math.round(r()*3):ac==='ulv'?13+Math.round(r()*5):basis(ac)==='motor'?18+Math.round(r()*7):10+Math.round(r()*5),from=Math.round((th*180/Math.PI+360)%360/10)*10,wind={f0:from,f1:from,k0:k,k1:k},st={x,n,alt,hdg:Math.round((Math.atan2(gx-x,gn-n)*180/Math.PI+360)%360)};
    if(!at(()=>misFree(x,n,alt)&&!planBlocked(x,n,alt,true,.6)&&!planBlocked(gx,gn,alt,true,.3,[gx,gn])&&lineInNL(x,n,[gx,gn])))continue;const inS=windIn(st,[gx,gn],wind,kt,f);if(inS===null||inS<4)continue;plan++;yield 0;
    const M=at(()=>{const pr=planRoute([x,n],[gx,gn],alt,{ac,noClr:true,limit:120000}),d=Math.hypot(gx-x,gn-n);if(!pr||pr.len>d*1.04||pr.alts.length>1||genMarge(pr)<.3||!startRoom(x,n,alt,st.hdg,ac,wind))return null;let mn=1e9;for(let s=0;s<=d;s+=.2)mn=Math.min(mn,ringD(f,x+(gx-x)*s/d,n+(gn-n)*s/d));if(mn<.5||mn>2.2)return null;
      const cv={id:'wind',ac,gen:true,legs:[nm],wind};MIS_OK.delete(cv.id);const good=misVerify(cv,st);MIS_OK.delete(cv.id);if(!good)return null;
      const rel=((from-st.hdg+540)%360)-180,wc=Math.round(Math.asin(Math.min(1,k*Math.sin(Math.abs(rel)*Math.PI/180)/kt))*180/Math.PI);
      return {id:`gen-${ac}-${L}`+(area?`@${area.join(',')}`:''),gen:true,t:GANG_T,wind,zijwind:{id:f.ident,wc,rel,mn},lvl:Math.min(3,1+Math.floor((L-1)/3)),genL:L,ac,title:`Oefenvlucht ${L} · zijwind`,legs:[nm],les:null,teach:[f.ident],alt,
        goal:`Zijwind van ${rel<0?'links':'rechts'} (${k} kt) duwt je naar ${gebNaam(f)}. Stuur ongeveer ${wc}° naar ${rel<0?'links':'rechts'}, tegen de wind in. Kies een punt op de horizon: schuift het opzij, dan zet de wind je weg en stuur je meer op.`,
        brief:`${nm}. De rechte lijn is vrij, maar er staat ${k} kt dwars op je route. Houd je de koers van de rechte lijn (${String(st.hdg).padStart(3,'0')}°) aan, dan drijf je ${gebNaam(f)} in.`,tip:`Opsturen: bij ${kt} kt vliegsnelheid en ${k} kt zijwind is de correctie ongeveer ${wc}°. Alleen je neus op het doel houden is ook niet handig: dan vlieg je een boog, met de wind mee naar het gebied toe.`};},wind);
    if(!M)continue;MIS_ST.set(M.id,st);GEN.set(key,M);return M;}
  return null;}
const gebNaam=f=>f.layer==='R'?'het beperkte gebied '+app.short(f).replace(/^Beperkt\s+/i,''):f.layer==='P'?'het verboden gebied '+app.short(f).replace(/^Verboden\s+/i,''):'de '+app.short(f);
function* genAny(ac,L,seed=0){if(genIsWind(ac,L,seed)){const k=genKey(ac,L,0);if(GEN.has(k))return GEN.get(k);return (yield* genWind(ac,L,k))||(yield* genSteps(ac,L,0));}
  if(genIsGang(ac,L,seed)){const k=genKey(ac,L,0);if(GEN.has(k))return GEN.get(k);return (yield* genGang(ac,L,k))||(yield* genSteps(ac,L,0));}if(!genIsCall(ac,L,seed))return yield* genSteps(ac,L,seed);const key=genKey(ac,L,0);if(GEN.has(key))return GEN.get(key);
  return (yield* genCall(ac,L,key))||(yield* genSteps(ac,L,0));}/* geen RMZ in de buurt (oefenen vanaf de sonde): een gewone oefenvlucht */
function* genCall(ac,L,key){const T={t:CALL_T},at=f=>atMisTime(f,T),area=app.GEN_AREA,r=rng(L*6151+ZAAD[ac]+(area?Math.round(area[0]*31+area[1]*17):0)),pv=GEN.get(genKey(ac,L-1,0));
  const Z=at(()=>LAYERS.filter(f=>rmzLive(f)&&!/^EHAA|^EHTW/.test(f.ident)/* EHAA…: RMZ's van de buren (Kleine-Brogel, Niederrhein). Twente: de AIP raadt sterk aan er buiten te blijven als je er niet landt (AD 2 EHTW 2.22) */)),P=[];yield 0;
  for(const [nm,[x,n]] of Object.entries(MPT0())){if(!Z.some(f=>genInR(f,x,n))||(area&&Math.hypot(x-area[0],n-area[1])>40)||!inNL(x,n)||x<gx0+5||x>gx1-5||n<gn0+5||n>gn1-5||pv&&pv.legs[0]===nm)continue;P.push({nm,x,n,z:Z.filter(f=>genInR(f,x,n))});}
  yield 0;const ids=[...new Set(P.map(p=>p.z[0].ident))].sort();if(!ids.length)return null;
  for(let tr=0,plan=0;tr<240&&plan<24;tr++){const id=ids[Math.floor(r()*ids.length)],Q=P.filter(p=>p.z[0].ident===id),g=Q[Math.floor(r()*Q.length)],legs=[g];
    if(L>=12){const c=P.filter(q=>q!==g&&Math.hypot(q.x-g.x,q.n-g.n)>6&&Math.hypot(q.x-g.x,q.n-g.n)<25);if(c.length)legs.push(c[Math.floor(r()*c.length)]);}
    const alt=[1000,1500,2000][Math.floor(r()*3)],dd=10+r()*8,b0=r()*360,m=at(()=>{if(legs.some(q=>planBlocked(q.x,q.n,1000,'rmz',.3,[q.x,q.n])))return null;
      for(let k=0;k<12;k++){const brg=(b0+k*30)*Math.PI/180,x=g.x+Math.sin(brg)*dd,n=g.n+Math.cos(brg)*dd,hdg=Math.round((brg*180/Math.PI+180)%360);if(!misFree(x,n,alt)||planBlocked(x,n,alt,'rmz',.6)||!startRoom(x,n,alt,hdg,ac))continue;
        let vrij=true;for(let d=0;d<=4&&vrij;d+=.5)if(featsAt(x-Math.sin(brg)*d,n-Math.cos(brg)*d).some(rmzLive))vrij=false;/* minstens 4 km om de oproep te doen */if(!vrij)continue;return {x,n,alt,hdg};}return null;});
    if(tr%3===2)yield 0;if(!m)continue;plan++;yield 0;
    const M=at(()=>{const cv={id:'oproep',ac,gen:true,call:[1],legs:legs.map(q=>q.nm)};let from=[m.x,m.n],al=m.alt,len=0,ref=0;for(const q of legs){const pr=planRoute(from,[q.x,q.n],al,{ac,noClr:'rmz',limit:120000});if(!pr)return null;len+=pr.len;ref+=Math.hypot(q.x-from[0],q.n-from[1]);al=pr[pr.length-1].alt;from=[q.x,q.n];}
      if(len>ref*(MIS_LIM(ac)-.05))return null;MIS_OK.delete(cv.id);const good=misVerify(cv,m);MIS_OK.delete(cv.id);if(!good)return null;
      const zs=[...new Set(legs.flatMap(q=>q.z))],nmZ=f=>'de '+app.short(f).replace(/^(RMZ)\s+RMZ/,'$1'),wie=zs.map(f=>`${AIPINFO[f.ident].unit} ${AIPINFO[f.ident].freq}`);
      return {id:`gen-${ac}-${L}`+(area?`@${area.join(',')}`:''),gen:true,t:CALL_T,call:zs.map(f=>f.ident),lvl:Math.min(3,1+Math.floor((L-1)/3)),genL:L,ac,title:`Oefenvlucht ${L} · oproepen`,legs:legs.map(q=>q.nm),les:null,teach:zs.slice(0,2).map(f=>f.ident),alt:m.alt,
        goal:`Eerst oproepen, dan pas ${nmZ(zs[0])} in: meld je vóór de grens bij ${[...new Set(wie)].join(' en ')}. Een klaring is niet nodig.`,
        brief:`${legs.map(q=>q.nm).join(' → ')}, op zaterdag. Je doel ligt in een RMZ. Wie roep je op, en wanneer? De radioster krijg je alleen met een goede oproep.`};});
    if(!M)continue;MIS_ST.set(M.id,m);GEN.set(key,M);return M;}
  return null;}
/* #41 (23 dec): vanaf niveau 9 is elke zesde oefenvlucht (zweef en motor: 9, 15, 21 …) een smalle gang: tussen twee gebieden door die op jouw hoogte minder dan 3 km uit elkaar liggen.
   De gangen worden niet met de hand gekozen maar gemeten in de geladen grenzen (na een AIRAC-wissel vanzelf andere): de kortste afstand tussen twee randen, met het midden vrij. De planner-route moet er echt
   doorheen gaan en overal minstens 300 m van elke grens blijven (genMarge, gemeten langs de route). Missietijd di 10:00, zoals de vaste missies: dan zijn de militaire CTR's open. */
const genIsGang=(ac,L,seed)=>!seed&&ac!=='balloon'&&L>=9&&L%6===3,GANG_T={dow:2,min:10*60,hol:false};
const genWall=alt=>LAYERS.filter(f=>f.active!==false&&f.lo<=alt+199&&f.hi>alt-199&&(PLAN_BAD.includes(f.layer)||needsClr(f)||rmzLive(f)));/* zelfde band als planBlocked */
const ringD=(f,x,n)=>{let m=1e9;for(const r of f.rings){const b=r.bb;if(b&&(x<b[0]-m||x>b[2]+m||n<b[1]-m||n>b[3]+m))continue;for(let i=0,j=r.length-1;i<r.length;j=i++){const [ax,an]=r[j],dx=r[i][0]-ax,dn=r[i][1]-an,L=dx*dx+dn*dn||1e-9,t=Math.max(0,Math.min(1,((x-ax)*dx+(n-an)*dn)/L)),d=Math.hypot(ax+t*dx-x,an+t*dn-n);if(d<m)m=d;}}return m;};
function genMarge(route){let m=1e9;const W=new Map();for(let k=1;k<route.length;k++){const a=route[k-1],b=route[k],d=Math.hypot(b.x-a.x,b.n-a.n);for(const h of a.alt===b.alt?[b.alt]:[a.alt,b.alt]){if(!W.has(h))W.set(h,genWall(h));for(let t=0;t<=d;t+=.1){const x=a.x+(b.x-a.x)*t/(d||1),n=a.n+(b.n-a.n)*t/(d||1);if(h!==b.alt&&t>0)break;for(const f of W.get(h))m=Math.min(m,genInR(f,x,n)?0:ringD(f,x,n));}}}return m;}
/* kortste verbinding tussen twee gebieden: van elk hoekpunt van de een naar elke zijde van de ander */
function gangTussen(A,B,max){let best=null;for(const [P,Q] of [[A,B],[B,A]])for(const r of P.rings)for(const p of r)for(const q of Q.rings){const bb=q.bb,lim=best?best.w:max;if(bb&&(p[0]<bb[0]-lim||p[0]>bb[2]+lim||p[1]<bb[1]-lim||p[1]>bb[3]+lim))continue;
  for(let i=0,j=q.length-1;i<q.length;j=i++){const [ax,an]=q[j],dx=q[i][0]-ax,dn=q[i][1]-an,L=dx*dx+dn*dn||1e-9,t=Math.max(0,Math.min(1,((p[0]-ax)*dx+(p[1]-an)*dn)/L)),x=ax+t*dx,n=an+t*dn,w=Math.hypot(x-p[0],n-p[1]);if(w<(best?best.w:max))best={w,x:(x+p[0])/2,n:(n+p[1])/2,ux:(x-p[0])/(w||1),un:(n-p[1])/(w||1)};}}return best;}
function* genGang(ac,L,key){const T={t:GANG_T},at=f=>atMisTime(f,T),area=app.GEN_AREA,r=rng(L*4271+ZAAD[ac]+(area?Math.round(area[0]*31+area[1]*17):0)),pv=GEN.get(genKey(ac,L-1,0)),G=[];
  for(const alt of [1000,1500]){const W=at(()=>genWall(alt)),bb=W.map(f=>f.rings.reduce((b,r)=>{for(const p of r){b[0]=Math.min(b[0],p[0]);b[1]=Math.min(b[1],p[1]);b[2]=Math.max(b[2],p[0]);b[3]=Math.max(b[3],p[1]);}return b;},[1e9,1e9,-1e9,-1e9]));yield 0;let n=0;const wand=f=>/^EH/.test(f.ident)&&!/^EHAARMZ/.test(f.ident)&&!/^EHTRA/.test(f.name||'')&&f.lo<=500;/* wat de gang vormt: Nederlands, met een echte naam en vanaf (bijna) de grond, anders vlieg je er gewoon onderdoor; bij de marge telt alles mee */
    for(let i=0;i<W.length;i++)for(let j=i+1;j<W.length;j++){if(app.short(W[i])===app.short(W[j])||!wand(W[i])||!wand(W[j])||bb[i][0]>bb[j][2]+3||bb[j][0]>bb[i][2]+3||bb[i][1]>bb[j][3]+3||bb[j][1]>bb[i][3]+3)continue;if(++n%12===0)yield 0;const g=gangTussen(W[i],W[j],3);
      if(!g||g.w<1.2||!inNL(g.x,g.n)||(area&&Math.hypot(g.x-area[0],g.n-area[1])>40))continue;G.push({...g,alt,A:W[i],B:W[j]});}}
  yield 0;const vrij=[];for(const g of G){if(at(()=>!planBlocked(g.x,g.n,g.alt,true,.3)))vrij.push(g);if(vrij.length%8===7)yield 0;}
  /* elk niveau een andere gang: de paren op volgorde, te beginnen bij dit niveau; per paar 8 pogingen */const paren=[...new Set(vrij.map(g=>g.A.ident+'|'+g.B.ident))].sort();if(!paren.length)return null;const PL=Object.entries(MPT0()),k0=(L-9)/6*5+(basis(ac)==='motor'?3:0);/* sprongen van 5: niet twee keer achter elkaar dezelfde */
  for(let tr=0;tr<paren.length*8;tr++){const pk=paren[(k0+Math.floor(tr/8))%paren.length],U=vrij.filter(g=>g.A.ident+'|'+g.B.ident===pk),g=U[Math.floor(r()*U.length)],zij=r()<.5?1:-1,vx=-g.un*zij,vn=g.ux*zij;/* dwars op de kortste verbinding = door de gang */if(tr%4===3)yield 0;
    const Q=PL.filter(([nm,[x,n]])=>{const dx=x-g.x,dn=n-g.n,d=Math.hypot(dx,dn);return d>4&&d<14&&(dx*vx+dn*vn)/d>.9&&inNL(x,n)&&x>gx0+5&&x<gx1-5&&n>gn0+5&&n<gn1-5&&!(pv&&pv.legs[0]===nm);});if(!Q.length)continue;
    const [nm,[x,n]]=Q[Math.floor(r()*Q.length)],d0=Math.hypot(x-g.x,n-g.n),st=at(()=>{if(planBlocked(x,n,g.alt,true,.3,[x,n]))return null;let res=null;/* liefst een start waarbij de rechte lijn een van de twee raakt: dan moet je de gang echt zoeken */for(const d of [6,8,10,7,9]){for(const k of [16,-16,24,-24,8,-8,0]){const h=Math.atan2(x-g.x,n-g.n)+k*Math.PI/180,sx=g.x-Math.sin(h)*d,sn=g.n-Math.cos(h)*d,hdg=Math.round((Math.atan2(x-sx,n-sn)*180/Math.PI+360)%360);if(misFree(sx,sn,g.alt)&&!planBlocked(sx,sn,g.alt,true,.6)&&startRoom(sx,sn,g.alt,hdg,ac)){const c={x:sx,n:sn,alt:g.alt,hdg};if(lineAreas([sx,sn],[x,n],g.alt).some(f=>f===g.A||f===g.B))return c;res=res||c;}}}return res;});
    if(!st)continue;yield 0;
    const M=at(()=>{const pr=planRoute([st.x,st.n],[x,n],st.alt,{ac,noClr:true,limit:120000});if(!pr||pr.len>Math.hypot(x-st.x,n-st.n)*(MIS_LIM(ac)-.05))return null;
      /* gaat de route op deze hoogte écht door de gang? */let door=false;for(let k=1;k<pr.length;k++){const a=pr[k-1],b=pr[k],s1=(a.x-g.x)*vx+(a.n-g.n)*vn,s2=(b.x-g.x)*vx+(b.n-g.n)*vn;if(s1*s2>0||s1===s2)continue;const t=s1/(s1-s2),c=(a.x+(b.x-a.x)*t-g.x)*g.ux+(a.n+(b.n-a.n)*t-g.n)*g.un;if(Math.abs(c)<g.w/2&&b.alt===g.alt)door=true;}
      if(!door)return null;const mg=genMarge(pr);if(mg<.3)return null;const cv={id:'gang',ac,gen:true,legs:[nm]};MIS_OK.delete(cv.id);const good=misVerify(cv,st);MIS_OK.delete(cv.id);if(!good)return null;
      const N=gebNaam,km=g.w.toFixed(1).replace('.',',');
      return {id:`gen-${ac}-${L}`+(area?`@${area.join(',')}`:''),gen:true,t:GANG_T,gang:{w:g.w,x:g.x,n:g.n,ids:[g.A.ident,g.B.ident],mg},lvl:Math.min(3,1+Math.floor((L-1)/3)),genL:L,ac,title:`Oefenvlucht ${L} · smalle gang`,legs:[nm],les:null,teach:[g.A.ident,g.B.ident],alt:st.alt,
        goal:`Door de gang tussen ${N(g.A)} en ${N(g.B)}: op ${g.alt} ft is hij ±${km} km breed. Houd het midden aan en je hoogte vast.`,
        brief:`${nm}. Onderweg liggen twee gebieden dicht bij elkaar. Ertussendoor kan zonder klaring, maar er is weinig ruimte: kijk links én rechts.`};});
    if(!M)continue;MIS_ST.set(M.id,st);GEN.set(key,M);return M;}
  return null;}
const genInR=(f,x,n)=>f.rings.some(r=>insideRing([x,n],r));
function genMission(ac,L){return app.metKist(ac,()=>{const it=genAny(ac,L);let r;do{r=it.next();}while(!r.done);return r.value;});}function genDay(ac,seed){const it=genSteps(ac,DAY_L,seed);let r;do{r=it.next();}while(!r.done);return r.value;}// synchroon, alleen tests// synchroon (tests, rapport)
// in de app: in plakjes van ±25 ms rekenen, zodat de pagina (knijpen, knoppen, 60 fps) nooit vastzit (25 nov: suite ving haperen)
const GEN_RUN=new Map(),GEN_WAIT='🛠 Nieuwe opdracht wordt gemaakt en eerst zelf uitgevlogen…<br><small>Even geduld, hij start vanzelf.</small>';
/* 28 nov (stotter A55: 1562/978/391 ms 'generator'): het vooraf maken van de volgende uitdaging blokkeerde de telefoon tijdens het vliegen
   (één stap = 15 routepogingen ≈ 1 s op een A55). Achtergrondwerk (bg) rekent nu alleen als je stilstaat (pauze, melding, kaart); wacht je er zelf op, dan meteen. */
const genIdle=()=>!(typeof app.MODE!=='undefined'&&app.MODE==='fly'&&!app.PAUSED);
function genAsync(ac,L,cb,seed=0,bg=false){const key=genKey(ac,L,seed);if(GEN.has(key)){if(cb)cb(GEN.get(key));return;}if(GEN_RUN.has(key)){if(cb){GEN_RUN.get(key).push(cb);GEN_RUN.get(key).fg=true;}return;}
  const cbs=cb?[cb]:[];cbs.fg=!bg;GEN_RUN.set(key,cbs);const it=genAny(ac,L,seed),need=genTiles(ac,L,seed),tw=performance.now();for(const t of need)if(!TILE_ST[t.id])tileLoad(t).on=false;
  const tick=()=>{if(need.some(t=>TILE_ST[t.id].state==='loading')&&performance.now()-tw<20000){setTimeout(tick,100);return;}if((SCHERM||KIST[ac])&&SCHERM!==(KIST[ac]?ac:'')/* #176: alleen rekenen met de regels van het toestel zelf (TMZ-ondergrens); van toestel wisselen bouwt volumes opnieuw, dus wachten */||!cbs.fg&&!genIdle()){setTimeout(tick,400);return;}const t0=performance.now();let r;do{r=it.next();app.GEN_STEPS++;}while(!r.done&&performance.now()-t0<25&&(cbs.fg||genIdle()));
    if(!r.done){setTimeout(tick,0);return;}GEN_RUN.delete(key);for(const f of cbs)try{f(r.value)}catch(_){}};setTimeout(tick,0);}
return {GEN,genPool,lineAreas,genReg,genTrack,genHow,genNear,genIsCall,genIsWind,windIn,genIsGang,genWall,ringD,genMarge,genGang,genMission,genDay,GEN_RUN,GEN_WAIT,genAsync};}
