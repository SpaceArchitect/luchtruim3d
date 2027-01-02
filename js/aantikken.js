/* Aantikken (uit index.html gehaald met #54): welk gebied of obstakel ligt er onder je vinger, en het infovenster dat daarbij hoort.
   maakAantikken(app) geeft ray, pickHits, pickBest, showInfo en de hulpteksten terug. */
import * as THREE from 'three';
import {ntKleur} from 'app/notam';
import {tikRijen,rij,HGT,hgPag,hgWanneer} from 'app/gebied';
import {SCHERM} from 'app/vlucht';
import {CV} from 'app/relief';

export function maakAantikken(app){
const {renderer,camera,airGroup,update,$,GM,lijnVast}=app;
// ---------- aanklikken ----------
const ray=new THREE.Raycaster();ray.layers.enable(1);/* laag 1 = niet getekend, wel aantikbaar (#5) */const down={x:0,y:0};
renderer.domElement.addEventListener('pointerdown',e=>{down.x=e.clientX;down.y=e.clientY;});
/* iPhone (WebKit, testpoort 4 dec): na een tik op de kaart vuurt WebKit de 'click' af op wat er dán onder de vinger ligt. Opent de tik een paneel (doorsnede, sonde),
   dan raakte die klik het ✕ van dat nieuwe paneel en ging het meteen weer dicht. Een klik buiten het canvas vlak na een tik op het canvas is zo'n spookklik: negeren. */
let TAP_T=0;addEventListener('pointerdown',e=>{if(e.target!==renderer.domElement)TAP_T=0;},true);/* nieuwe echte aanraking elders = geen spookklik */addEventListener('click',e=>{if(performance.now()-TAP_T<500&&e.target!==renderer.domElement){e.stopPropagation();e.preventDefault();TAP_T=0;}},true);
renderer.domElement.addEventListener('pointerup',e=>{if(e.pointerType==='touch')TAP_T=performance.now();if(Math.hypot(e.clientX-down.x,e.clientY-down.y)>6)return;
  if(app.MODE==='map'){GM.tik(e);return;}
  ray.setFromCamera(new THREE.Vector2(e.clientX/innerWidth*2-1,-(e.clientY/innerHeight)*2+1),camera);
  const hits=pickHits();
  const fs=[...new Set(hits.map(h=>h.object.userData.f))].filter(Boolean);// S1 fuzz: meshes zonder luchtruim (bv. onderplaat) gaven een crash
  const hs=[...new Set(hits.map(h=>h.object.userData.h))].filter(Boolean);
  if(!fs.length&&!hs.length){closeInfo();return;}
  /* #140 (Christian 19 dec, mobiel: 'tik op TRA Maas/Waal → bovenaan Nieuw Milligen'): alles langs de tiklijn werd op ondergrens gesorteerd en het hoogste geselecteerd.
     Nu: wat je aantikt (pickBest) bovenaan en geselecteerd; daaronder de rest van hoog naar laag. */
  /* #140 rest (Christian 21 dec: 'bovenste regel is niet altijd het volume dat oplicht'): een lier-/modelterrein dat ergens op de lijn lag, stond altijd bovenaan, terwijl het volume
     erachter oplichtte. Nu telt een terrein mee als gewone treffer: aangeraakt = bovenaan = opgelicht. */
  const o1=(pickBest(hits)||{object:{userData:{}}}).object.userData,tap=o1.f||o1.h||null;
  fs.sort((a,b)=>(b===tap)-(a===tap)||b.lo-a.lo);hs.sort((a,b)=>(b===tap)-(a===tap));app.selHg=o1.h||null;app.selected=app.selHg?null:fs[0]||null;showInfo(fs,hs,!!tap,!!app.selHg);update();});
// Christian 25 nov: álles aanklikbaar, ook ENR 5.5-terreinen (lier, zweef, model, ULV); volgorde = wat je raakt
function pickHits(){if(app.RELAX)return [];const ms=airGroup.children.filter(o=>o.isMesh&&o.visible&&o.userData.f);if(app.hgGroup.visible)ms.push(...app.hgCyl.children.filter(o=>o.isMesh&&o.userData.h));
  if(app.ntGroup.visible)ms.push(...app.ntGroup.children.filter(o=>o.isMesh&&o.userData.nts));/* 22 dec (Christian, A55: 'klikken op de NOTAM was onmogelijk'): NOTAM-cilinders deden helemaal niet mee */
  /* bolling (#153): wat ver weg is, staat lager in beeld dan het ligt. De tiklijn buigt mee: in stukken van 8 km, elk zo veel omhoog als het beeld daar zakt */
  let H=[];if(CV[0]){const o=ray.ray.origin,y=o.y;for(let k=0;k<6;k++){const m=k*8+4;ray.near=k*8;ray.far=k<5?k*8+8:Infinity;o.y=y+CV[0]*m*m;H.push(...ray.intersectObjects(ms,false));}o.y=y;ray.near=0;ray.far=Infinity;}else H=ray.intersectObjects(ms,false);
  return H.map(h=>h.object.userData.nts?{distance:h.distance,point:h.point,object:{material:h.object.material,userData:{h:h.object.userData.nts.find(q=>h.faceIndex<q.tot)}}}:h);}
/* 22 dec (Christian: 'tikken nog niet betrouwbaar genoeg'): de eerste wand langs de tiklijn was vaak een grote, bijna doorzichtige TMA vóór het ding dat je bedoelt. Nu wint een duidelijk kleiner zichtbaar
   volume op de lijn, mits het op het scherm groot genoeg is om aan te wijzen (≥ 24 px) en niet verder dan 40 km. Anders: de eerste zichtbare wand, zoals eerst. */
const pickKm=u=>{if(u.h)return 2*u.h.r;const f=u.f;if(!f.pkm){let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const r of f.rings)for(const [x,n] of r){a=Math.min(a,x);b=Math.min(b,n);c=Math.max(c,x);d=Math.max(d,n);}f.pkm=Math.hypot(c-a,d-b);}return f.pkm;};
function pickBest(hits){
  /* zichtbaar = niet het volume waar de camera zelf in hangt (wanden dan onzichtbaar, maar de raycast raakt ze wel: camera 6 km achter het toestel zat in Gilze CTR/Nieuw Milligen TMA) */
  const seen=h=>{const f=h.object.userData.f;return f&&!f.camInside&&!h.object.userData.floor&&h.object.material.visible!==false/* RMZ/TMZ: alleen omlijnd, geen wand om aan te raken */&&(h.object.material.opacity===undefined||h.object.material.opacity>.01);};
  const inNt=h=>h.nt&&Math.hypot(camera.position.x-h.x,-camera.position.z-h.n)<h.r,V=hits.filter(h=>h.object.userData.h?!inNt(h.object.userData.h):seen(h)),px=innerHeight/(2*Math.tan(camera.fov*Math.PI/360));let best=V[0]||null,bk=best?pickKm(best.object.userData):0;
  for(const h of V){const k=pickKm(h.object.userData);if(h.distance<=40&&k/h.distance*px>=24&&(k<bk*.78||(k<bk&&Math.abs(h.distance-best.distance)<.05/* gedeelde wand: altijd dezelfde keuze */))){bk=k;best=h;}}/* pas als het duidelijk (> 22%) kleiner is: bij twee bijna even grote oefengebieden wint gewoon het voorste (testpoort 22 dec) */
  return best||hits.find(h=>h.object.userData.f&&!h.object.userData.f.camInside)||null;}
/* #72 (Christian 5 dec, desktop): sondelade lag over 'Route' rechtsboven: de lade stond vast op 70 px, de knoppenrij loopt op sommige breedtes lager. Lade begint onder de echte onderkant van de knoppen rechts (alleen als hij daar naast/onder ligt). */
function infoBelowHeader(){const box=$('info');if(!box||box.style.display==='none')return;box.style.removeProperty('top');box.style.removeProperty('max-height');const ib=box.getBoundingClientRect();let low=0;
  for(const b of document.querySelectorAll('header button')){const r=b.getBoundingClientRect(),cs=getComputedStyle(b);if(!r.width||cs.visibility==='hidden'||cs.display==='none')continue;if(r.right>ib.left&&r.left<ib.right&&r.top<ib.bottom&&r.bottom>ib.top-4)low=Math.max(low,r.bottom);}/* 6 dec: ook knoppen die lager staan dan de bovenkant van de lade (rij loopt door tot onder de titel) */
  if(low&&low+6>ib.top){box.style.setProperty('top',(low+8)+'px','important');box.style.setProperty('max-height',`calc(100% - ${low+18}px)`,'important');}}/* #82 (6 dec): lager gezet = ook minder hoog, anders liep de lade onder de onderrand (en nu onder de voetregel) *//* CSS heeft top:…!important per vorm */
addEventListener('resize',()=>infoBelowHeader());
function closeInfo(){$('info').style.display='none';app.selected=null;app.selHg=null;update();}
/* #140: gaat de sonde op een andere manier dicht (menu, moduswissel, ✕ in de kaart), dan gaat ook het licht uit; in de kaart bleef het volume van de vlucht anders opgelicht */
new MutationObserver(()=>{if($('info').style.display==='none'&&(app.selHg||app.selected&&!app.TOUR_F))closeInfo();}).observe($('info'),{attributes:true,attributeFilter:['style']});
/* #71c (5 dec): AIP ENR 1.6 (AIRAC 12-2026): 'Gliders starting with the use of a winch are advised to activate the transponder only after the winch is disconnected' (anders ACAS-RA's door de steile klim). Advies, geen plicht. */
const winchNote=h=>app.ACTYPE==='glider'&&!SCHERM&&h.typ==='gld'&&!h.nowinch?' Advies bij een lierstart: zet je transponder pas aan na het ontkoppelen (AIP ENR 1.6).':'';
const WINCH_TIP=' · advies: transponder pas aan na het ontkoppelen (AIP ENR 1.6)';
const hgItem=h=>{if(h.nt)return `<div class="item" style="border-left-color:${ntKleur(h.nt)}"><h4>⚠️ ${h.nm}</h4><p>${app.ntLine(h.nt)}</p><p><small>${app.ntSrc()}</small></p></div>`;const t=HGT[h.typ];return `<div class="item hgitem" style="border-left-color:#${t.c.toString(16).padStart(6,'0')}"><h4>${t.icon} ${t.what} ${h.nm}</h4><div class="lim">${hgPag(h)} · GND – ${h.top} ft ${h.ref}</div><p>${t.txt}${h.nowinch?' (geen lierstarts)':''}.${winchNote(h)} Blijf erbuiten of eroverheen; ${hgWanneer(h)} (AIP ${hgPag(h)}).${h.com?' Radio: <b>'+h.com+'</b> (uitluisteren).':''}</p>${app.aipP(h,'GLD')}</div>`;};
function showInfo(fs,hs=[],tapped=false,hgTop=false){
  const box=$('info');box.classList.remove('mini');/* Christian 28 nov: sonde-lade 'mini' uit de kaart bleef staan → in de vliegmodus alleen ✕ zichtbaar */box.scrollTop=0;box.innerHTML='<button class="close">✕</button><div class="note">'+(fs.length+hs.length<2?'':tapped?'Aangetikt, daaronder de rest langs de kijklijn (hoog → laag):':'Langs deze kijklijn, van hoog naar laag:')+'</div>'+(F=>hgTop||!F.length||!tapped?hs.map(hgItem).join('')+F.join(''):F[0]+hs.map(hgItem).join('')+F.slice(1).join(''))(fs.map(f=>`<div class="item" style="border-left-color:${f.color}"><h4>${f.name}</h4>
  <div class="lim">${f.layer}${f.cls?' · klasse '+f.cls:''} · ${f.loTxt} – ${f.hiTxt}</div>
  ${(R=>R?`<div class="lgn een"><div class="lg">${R}</div></div>`:'')(tikRijen(f,app.ACTYPE).map(rij).join(''))}${(au=>au?`<details class="mr"><summary aria-label="Dagplan"></summary><p>${au}</p></details>`:'')(app.aupTxt(f))/* alleen het actuele dagplan (EAUP) is een klik waard */}${app.aipP(f)}</div>`));if(!/check zelf/i.test(box.innerHTML))box.insertAdjacentHTML('beforeend','<p class="note">Vereenvoudigd. Controleer altijd de AIP en NOTAMs.</p>');
  lijnVast(box);box.style.display='block';box.scrollTop=0;/* 30 dec: op 0 zetten terwijl hij dicht is, doet niets; hij opende dan halverwege, zonder titel */infoBelowHeader();box.querySelector('.close').onclick=closeInfo;}
return {ray,pickHits,pickBest,infoBelowHeader,winchNote,WINCH_TIP,hgItem,showInfo};}
