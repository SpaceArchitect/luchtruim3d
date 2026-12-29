/* Het zoekvak (#54): plaatsen, vliegvelden en meldpunten zoeken vanuit de sonde of bij het kiezen van een route. Het zoeken zelf staat in js/zoek.js.
   maakZoekvak(app) hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {proj} from 'app/geo';
import {ico} from 'app/iconen';
import {maakZoek} from 'app/zoek';

export function maakZoekvak(app){
const {camera,controls,FIELDS,$,VRP,PROBE,tweenCam,NL_PLACES,showProbe,hudTick,RB,rbAdd}=app;
// ---------- ZOEKVAK ----------
/* #81 (26 dec): zoeken zonder extra knop in de balk: de titel van de sonde ís het zoekveld; bij het kiezen van een route kiest zoeken het volgende punt. Alles lokaal, er gaat niets naar buiten. */
let ZOEK=null,ZK_TERUG=null;
/* VFR-meldpunten (AD 2) erbij: vaak je keerpunt (Christian 26 dec); dezelfde naam komt bij meer velden voor, dus altijd met het veld */
const zkLijst=()=>ZOEK||(ZOEK=maakZoek([...Object.entries(VRP).filter(([k])=>k!=='EHEH').map(([k,p])=>{const [ad,nm]=k.includes(':')?k.split(':'):['EHEH',k];return {nm:'Meldpunt '+nm,zoek:nm+' '+ad+' meldpunt',kort:nm,x:p[0],n:p[1],k:'m',s:ad};}),...FIELDS.map(([ic,nm,lo,la,g])=>{const [x,n]=proj(lo,la);return {nm:(g?'Zweefveld ':'Vliegveld ')+nm,zoek:nm+(g?'':' '+ic),kort:nm,x,n,k:'af',s:g?'zweefveld':ic};}),...NL_PLACES.map(p=>({nm:p.nm,x:p.x,n:p.n,k:p.k,s:p.nm==="'s-Hertogenbosch"?'Den Bosch':'',zoek:p.nm==="'s-Hertogenbosch"?"'s-Hertogenbosch Den Bosch":p.nm}))]));
function zkOpen(){ZK_TERUG=document.activeElement;$('zoekvak').classList.remove('hidden');$('zkIn').value='';zkToon();$('zkIn').focus();}
function zkDicht(focus=true){if($('zoekvak').classList.contains('hidden'))return;$('zoekvak').classList.add('hidden');const t=ZK_TERUG&&ZK_TERUG.id&&$(ZK_TERUG.id);if(focus&&t)t.focus();}
function zkToon(){const q=$('zkIn').value,R=zkLijst()(q),dub=nm=>R.filter(o=>o.nm===nm).length>1;$('zkLijst').innerHTML='';R.forEach(o=>{const b=document.createElement('button');b.className='xsbtn';b.append(o.nm);const w=o.s||(dub(o.nm)?whereZoek(o):'');if(w){const e=document.createElement('small');e.textContent=w;b.append(e);}b.onclick=()=>zkKies(o);$('zkLijst').append(b);});$('zkMsg').textContent=q.trim()&&!R.length?'Niets gevonden. Probeer een plaats in de buurt.':'';}
/* twee plaatsen met dezelfde naam (Zeeland, Beek…): zeg bij welke stad */
function whereZoek(o){let b=null,bd=1e9;for(const p of NL_PLACES)if(p.k==='c'&&p.nm!==o.nm){const d=Math.hypot(p.x-o.x,p.n-o.n);if(d<bd){bd=d;b=p;}}return b?'bij '+b.nm:'';}
function zkKies(o){zkDicht(false);const T=new THREE.Vector3(o.x,0,-o.n),off=camera.position.clone().sub(controls.target),l=off.length();if(l>45)off.multiplyScalar(45/l);
  if(RB.pick){tweenCam(T.clone().add(off),T);rbAdd(o.x,o.n);return;}
  tweenCam(T.clone().add(off),T);PROBE.user=true;PROBE.x=o.x;PROBE.n=o.n;PROBE.name=o.nm;hudTick();showProbe();const z=$('zkOpen');if(z)z.focus({preventScroll:true});}
$('zkIn').addEventListener('input',zkToon);$('zkX').onclick=()=>zkDicht();$('rbZoek').innerHTML=ico('zoek');$('rbZoek').onclick=zkOpen;
$('zoekvak').addEventListener('keydown',e=>{e.stopPropagation();if(e.key==='Escape'){e.preventDefault();zkDicht();}else if(e.key==='Enter'&&e.target.id==='zkIn'){e.preventDefault();/* anders klikt dezelfde Enter op de titel die daarna de focus krijgt */const b=$('zkLijst').querySelector('button');if(b)b.click();}});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#zoekvak,#zkOpen,#rbZoek'))zkDicht(false);},true);
return {zkLijst,zkOpen};}
