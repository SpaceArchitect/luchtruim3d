/* Beginnen (#54): de eerste vlucht met losse oefeningen, en een nieuwe vlucht starten (randomStart).
   maakEersteVlucht(app) geeft de functies terug. app = zie 'const APP' in index.html. */
import {gx0,gn0,gx1,gn1} from 'app/geo';
import {MISSIONS} from 'app/missies';
import {governing,needsClr,applies,rmzLive} from 'app/regels';
import {DAYS,hm} from 'app/tijd';
import {zetWind,windAt} from 'app/vlucht';

export function maakEersteVlucht(app){
const {LAYERS,featsAt,kolom,inNL,START,PLANE,WARNED,REFUSED,setRelax,PROBE,tempoMem,tempoLoad,setTempo,COARSE,chase,FAILS,CLR,planNo,pickTask,NL_PLACES,misDone,LVL,misRef,misStars,misSeries,misTimeOn,misTimeOff,nextMission,misLegGoal,misTask,genAsync,newTask,setMode,hudTick,hgNear}=app;
// ---------- EERSTE VLUCHT ----------
/* #88b (24 dec): beginnen. Nieuwe bezoeker: 'Begin hier' (= de rondleiding) → Eerste vlucht → missie 1. Alles mag je overslaan; wie al een missie haalde, ziet er niets van.
   Eerste vlucht: vijf oefeningen in het gewone missievak, in vrije lucht op di 10:00, in rustig tempo. De volgende komt als de vorige lukt. Onthouden: l3d_start (r = rondleiding, v = vlucht), lokaal, geen ID. */
const startGet=()=>{try{return JSON.parse(localStorage.getItem('l3d_start')||'{}')||{}}catch(_){return {}}},startSet=k=>{try{localStorage.setItem('l3d_start',JSON.stringify({...startGet(),[k]:1}));}catch(_){}};
const isNieuw=()=>!misDone().length&&!Object.keys(misStars()).length;
const evKnop=(k,ac=app.ACTYPE)=>COARSE?({r:'→ of kantelen',l:'← of kantelen',o:'↑',n:'↓',p:'Pauze'})[k]:({r:'pijltje →',l:'pijltje ←',...(ac==='balloon'?{o:'pijltje ↑',n:'pijltje ↓'}:{o:'pijltje ↓: neus omhoog',n:'pijltje ↑: neus omlaag'}),p:'spatie'})[k];/* 24 dec: ↑ duwt de neus omlaag (KMAP), behalve in de ballon */
function evStap(ac){const a=app.EV.a0,hi=a+(ac==='balloon'?500:200),b={o:{t:`Klim naar ${hi} ft`,k:'o',ok:()=>PLANE.alt>=hi-10},n:{t:`Daal terug naar ${a} ft`,k:'n',ok:()=>PLANE.alt<=a+49/* de hoogte in beeld is afgerond: staat er 900, dan is het ook goed (3 spelers) */},p:{t:'Even stil en weer door',k:'p',ok:()=>app.EV.p&&!app.PAUSED}};
  return ac==='balloon'?[b.o,b.n,b.p]:[{t:'Maak een bocht naar rechts',k:'r',ok:()=>app.EV.som>=45},{t:'Maak een bocht naar links',k:'l',ok:()=>app.EV.som<=-45},b.o,b.n,b.p];}
/* vrije plek: 10 km rondom geen gebied onder 2300 ft waar je iets voor moet doen (de TMZ begint op 1200 ft; zweef en motor blijven eronder) en geen terrein uit ENR 5.5. Eerst een paar vaste plaatsen, na een AIRAC-wissel zo nodig een andere. */
const evVrij=p=>{const bad=f=>f.lo<2300&&(planNo(f)||['CTR','ATZ','RMZ','D'].includes(f.layer)||needsClr(f));for(let q=0;q<25;q++){const d=q?10/3*(1+(q-1)%3):0,h=Math.floor((q-1)/3)*Math.PI/4,x=p.x+Math.sin(h)*d,n=p.n+Math.cos(h)*d;if(!(x>gx0+5&&x<gx1-5&&n>gn0+5&&n<gn1-5&&inNL(x,n))||featsAt(x,n).some(bad)||hgNear(x,n,2.6).length)return false;}return true;};
function evPlek(){const f=['Raalte','Hasselt','Sommelsdijk'];for(const p of [...f.map(k=>NL_PLACES.find(q=>q.nm===k)).filter(Boolean),...NL_PLACES])if(evVrij(p))return p;return null;}
function evStart(ac){if(app.RELAX)setRelax(false);/* anders is de banner met de oefeningen onzichtbaar */misTimeOff();misTimeOn(null);app.MISSION=null;zetWind(null);app.GOAL=null;app.FAIL_SHOWN=false;app.GEN_HERE=false;app.GEN_AREA=null;PROBE.user=false;const p=evPlek();if(!p){misTimeOff();newTask();return;}
  setMode('fly',ac);setTempo(ac==='balloon'?3:1);const a0=ac==='balloon'?1000:900;Object.assign(PLANE,{x:p.x,n:p.n,alt:a0,hdg:ac==='balloon'?Math.round((windAt(a0).from+180)%360):90,bank:0,pitch:0,vs:0,heat:0,u:60,coll:0});PLANE.trk=PLANE.hdg;app.ST0=[p.x,p.n];WARNED.clear();FAILS.clear();CLR.clear();REFUSED.clear();
  app.EV={ac,i:0,a0,h:PLANE.hdg,som:0,p:false};const S=evStap(ac);evTaak();app.PAUSED=true;app.NOTICE=`🎯 <b>Eerste vlucht</b><br>${S.length} korte oefeningen${ac==='balloon'?'. Een ballon stuur je met hoogte: op elke hoogte waait het anders':''}. Er is hier geen luchtruim in de weg.${ac==='glider'?' (Vereenvoudigd: in het echt klim je alleen met thermiek of een lier.)':''}<br><small>▶ = start</small>`;chase(0,true);hudTick();}
function evTaak(){const S=evStap(app.EV.ac),s=S[app.EV.i];app.TASK=`Eerste vlucht ${app.EV.i+1}/${S.length} · <b>${s.t}</b> (${evKnop(s.k)})`;}
function evTick(){if(!app.EV||app.MODE!=='fly')return;if(app.PAUSED){if(!app.NOTICE&&app.EV.st)app.EV.p=true;return;}app.EV.st=true;for(const f of LAYERS)if(f.layer==='TMZ')WARNED.add(f.ident);/* ballon: de transponder komt later */app.EV.som+=((PLANE.hdg-app.EV.h+540)%360)-180;app.EV.h=PLANE.hdg;const S=evStap(app.EV.ac);if(!S[app.EV.i].ok())return;app.EV.i++;app.EV.som=0;app.EV.p=false;
  if(app.EV.i<S.length){evTaak();return;}app.EV=null;startSet('v');app.TASK='';misTimeOff();if(tempoMem()[app.ACTYPE])tempoLoad();else setTempo(app.TI+1);/* #171: niet van ×2 naar ×10 springen; eigen keuze gaat voor */app.PAUSED=true;app.NOTICE=`✅ <b>Je kunt vliegen!</b><br>Nu het echte werk: naar je doel, zonder een gebied in te vliegen waar je niet mag. De app waarschuwt je op tijd.<br><small>▶ = eerste missie</small> <button class="nt">🎯 Eerste missie</button>`;}
function randomStart(ac){if(app.EV)tempoLoad();app.EV=null;app.FAIL_SHOWN=false;misTimeOff();const nm=nextMission(ac);app.MISSION=null;zetWind(null);if(nm&&nm.m&&MISSIONS.includes(nm.m))misTimeOn(nm.m);
  if(nm&&nm.pending){genAsync(nm.ac,nm.L,()=>{if(app.MODE==='fly'&&app.TOESTEL===nm.ac&&!app.MISSION&&app.NOTICE.includes('wordt gemaakt'))newTask();},nm.seed||0);return {x:PLANE.x,n:PLANE.n,alt:PLANE.alt||1000,hdg:PLANE.hdg,task:null,pending:true};}
  if(nm){if(nm.m.t)misTimeOn(nm.m);/* ook een oefenvlucht kan een eigen tijd hebben (#41, #42) */app.MISSION=nm.m;zetWind(nm.m.wind||null);app.LASTGOAL={...misLegGoal(nm.m,0),mis:nm.m.id,li:0};app.MREF=misRef(nm.m,nm.st);app.MDIST=0;app.MLAST=null;app.MRT=[];app.MNEAR=null;app.MLOW=false;if(!nm.m.day){const d=misDone().filter(i=>i.startsWith('gen-'+ac+'-')).length;/* 28 nov (Christian): geen rekenwerk tijdens het vliegen; de volgende uitdaging wordt onder het laadscherm gemaakt */}const ser=misSeries(nm.m.ac);return {...nm.st,task:misTask(nm.m,0)+`<span class="mbrief"><br><b>${nm.m.title}</b> · ${nm.m.brief}${app.MIS_T0?` · <span class="mtime">🕙 missietijd ${DAYS[app.MIS_T.dow]} ${hm(app.MIS_T.min)}${app.udpNog()!==null?`, nog ${app.udpNog()} min daglicht (UDP)`:''}</span>`:''}</span><br class="mlvl"><small class="mlvl"><span class="mlv">${nm.m.day?'voor iedereen dezelfde':nm.m.gen?'oefenvlucht '+nm.m.genL:LVL[nm.m.lvl]+' · missie '+(ser.indexOf(nm.m)+1)+'/'+ser.length} · </span>🎓 ${nm.m.goal}</small>`};}
  const alt=2000;/* (= CRUISE) Christian 5 dec: vrije vlucht start ook op 2000 ft (was 1000, ballon 800) */
  for(let k=0;k<400;k++){const x=gx0+8+Math.random()*(gx1-gx0-16),n=gn0+8+Math.random()*(gn1-gn0-16);if(!inNL(x,n))continue;
    const hdg=ac==='balloon'?Math.round((windAt(alt).from+180)%360):Math.round(Math.random()*360);let ok=true;
    for(let d=0;d<=12&&ok;d+=1){const h=hdg*Math.PI/180,ax=x+Math.sin(h)*d,an=n+Math.cos(h)*d;
      if(ax<gx0+3||ax>gx1-3||an<gn0+3||an>gn1-3){ok=false;break;}
      const fs=applies(kolom(ax,an),alt);if(needsClr(governing(fs))||fs.some(f=>['P','R','UAS','PJA'].includes(f.layer)||(d<=4&&rmzLive(f))))ok=false;}
    if(!ok||hgNear(x,n,2.6).some(h=>alt<=h.topA+700))continue;const task=pickTask(x,n,hdg,ac);if(!task)continue;return {x,n,alt,hdg,task};}
  return {...START,task:null};}
return {startGet,startSet,isNieuw,evStap,evPlek,evStart,evTaak,evTick,randomStart};}
