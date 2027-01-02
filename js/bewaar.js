/* #212 (Christian 30 dec: AIP-link geopend, na ±1 minuut terug: pagina herladen, vlucht weg). Een telefoon ruimt een tabblad op de achtergrond op om geheugen vrij te maken; kom je terug, dan laadt de pagina opnieuw.
   Daarom bewaart de app de vlucht zodra je hem verlaat, en zet hem na herladen terug, op pauze. Alleen in dit tabblad (sessionStorage): een nieuw tabblad begint gewoon vooraan, en dicht = weg. Geen ID's.
   maakBewaar(app, V) geeft de functies terug. app = zie 'const APP', V = zie 'const VLUCHT' in index.html: de stand van de vlucht, per naam te lezen en te zetten. */
import {SCHERM,WIND,zetWind} from 'app/vlucht';
import {MISSIONS} from 'app/missies';

export const BW_K='l3d_vlucht',BW_UUR=12;
/* Map en Set overleven JSON niet; een gebied bewaren we als zijn ident (de lagen zelf komen uit de data) */
const pak=v=>v instanceof Map?{_m:[...v]}:v instanceof Set?{_s:[...v]}:v;
const giet=(doel,v)=>{doel.clear();if(v&&v._m)for(const [k,w] of v._m)doel.set(k,w);if(v&&v._s)for(const k of v._s)doel.add(k);};
/* een vaste missie is het object uit de lijst (de app vergelijkt op object), een oefenvlucht of uitdaging gaat heel mee */
const misIn=m=>!m?null:MISSIONS.includes(m)?{id:m.id}:{los:m},misUit=o=>{if(!o)return null;const m=o.los||MISSIONS.find(q=>q.id===o.id);if(!m)throw Error('missie bestaat niet meer');return m;};

export function maakBewaar(app,V){
const {PLANE,PROBE,LAYERS,setMode,setRelax,setTempo,applyTime,chase,hudTick,newTask,gatePrep,showProbe,$}=app,laag=id=>{const f=LAYERS.find(q=>q.ident===id);if(!f)throw Error('gebied bestaat niet meer');return f;};
let BEZIG=null;/* de bewaarde vlucht, zolang hij nog teruggezet wordt: ga je intussen weer weg, dan blijft hij staan */
const P0=['x','n','alt','hdg','bank','pitch','vs','heat','u','trk','coll'];
function lees(){const o={v:1,t:Date.now(),airac:app.AIRAC.nr,url:location.search,mode:app.MODE,ac:app.TOESTEL,relax:app.RELAX,ti:app.TI,wind:WIND,wacht:app.NOTICE===V.WACHT,
    plane:Object.fromEntries(P0.map(k=>[k,PLANE[k]])),probe:{x:PROBE.x,n:PROBE.n,name:PROBE.name,user:!!PROBE.user},tijd:{m:app.TIMEMODE,c:app.CUSTOM,t:app.MIS_T,t0:app.MIS_T0,k:app.klokStand()},
    mis:misIn(app.MISSION),dag:app.LAST_DAY&&{m:misIn(app.LAST_DAY.m),n:app.LAST_DAY.n},near:app.MNEAR&&{...app.MNEAR,f:app.MNEAR.f.ident},rt:V.RT&&{...V.RT,f:V.RT.f.ident},toon:LAYERS.filter(f=>f.forceShow).map(f=>f.ident),w:{},c:{}};
  for(const k in V.waarden)o.w[k]=V.waarden[k];for(const k in V.sets)o.c[k]=pak(V.sets[k]);
  if(V.LOOP)Object.assign(o.plane,{alt:V.LOOP.alt0,pitch:0});/* midden in een looping: terug naar de hoogte van vóór de looping */
  return o;}
/* op het startscherm (⌂) is er geen vlucht om naar terug te gaan; de toestelkeuze boven een vlucht telt wel */
const vliegt=()=>app.CHOSEN&&!($('modal').style.display==='flex'&&!$('modal').classList.contains('acOnly'));
function bewaar(){try{if(BEZIG)return;if(!vliegt()){sessionStorage.removeItem(BW_K);return;}sessionStorage.setItem(BW_K,JSON.stringify(lees()));}catch(_){}}
/* wat er ligt, als het nog past: zelfde adres, zelfde AIRAC, niet te oud, en niet al twee keer misgegaan (anders blijft een pagina die hierop vastloopt dat doen) */
function klaar(){let o=null;try{o=JSON.parse(sessionStorage.getItem(BW_K)||'null');if(!o)return null;const oud=Date.now()-o.t;if(o.v!==1||o.url!==location.search||o.airac!==app.AIRAC.nr||!(oud>=0&&oud<BW_UUR*36e5)||(o.keer||0)>1){sessionStorage.removeItem(BW_K);return null;}
    sessionStorage.setItem(BW_K,JSON.stringify({...o,keer:(o.keer||0)+1}));}catch(_){return null;}return o;}
function zet(o){const mis=misUit(o.mis),dag=o.dag&&{m:misUit(o.dag.m),n:o.dag.n},near=o.near&&{...o.near,f:laag(o.near.f)},rt=o.rt&&{...o.rt,f:laag(o.rt.f)};/* eerst alles opzoeken: klopt er iets niet, dan is er nog niets veranderd */
  const T=o.tijd,klok=(m,c)=>{app.TIMEMODE=m;app.CUSTOM=c;};PROBE.user=false;if(!!o.relax!==app.RELAX)setRelax(!!o.relax);setMode('fly',o.ac);
  app.MIS_T=T.t;app.MIS_T0=T.t0;app.klokStand(T.k);klok(T.m,T.c);zetWind(o.wind||null);applyTime();
  Object.assign(PLANE,o.plane);setTempo(o.ti);app.MISSION=mis;app.LAST_DAY=dag||null;app.MNEAR=near||null;V.RT=rt||null;for(const k in V.sets)giet(V.sets[k],o.c[k]);for(const k in V.waarden)if(k in o.w)V.waarden[k]=o.w[k];for(const f of LAYERS)if(o.toon.includes(f.ident))f.forceShow=true;
  if(!app.PAUSED){app.PAUSED=true;app.NOTICE='⏸ <b>Je vlucht staat op pauze</b><br>De pagina is opnieuw geladen. Alles staat zoals je het achterliet.<br><small>▶ = verder</small>';}
  /* #215: na herladen zie je het startscherm niet; offline staat het dan in de pauzemelding, ook als die al bewaard was. Niet bij een missie: die vliegt op een vaste dag */
  if(!mis&&app.ntMist()&&/op pauze/.test(app.NOTICE)&&!/ontbreken/.test(app.NOTICE))app.NOTICE=app.NOTICE.replace(/<br><small>|$/,m=>"<br>⚠ <b>Offline: actuele NOTAM's ontbreken.</b>"+m);
  if(o.mode!=='fly'){setMode('map');if(!T.t0)klok(T.m,T.c);applyTime();Object.assign(PROBE,o.probe);showProbe();return;}
  if(o.wacht){newTask();return;}/* je ging weg terwijl de missie nog gemaakt werd */
  chase(0,true);hudTick();}
/* bij het laden. true = er is een vlucht om terug te zetten; het startscherm verschijnt dan niet. Lukt het niet, dan alsnog het startscherm */
function terug(voor,mis){const o=klaar();if(!o)return false;BEZIG=o;voor();gatePrep('Vlucht terugzetten…',()=>{try{zet(o);}catch(e){console.warn('vlucht niet teruggezet: '+e);try{sessionStorage.removeItem(BW_K);}catch(_){}mis();}finally{BEZIG=null;}});return true;}
document.addEventListener('visibilitychange',()=>{if(document.hidden)bewaar();});addEventListener('pagehide',bewaar);
return {bewaar,terug,lees,zet};}
