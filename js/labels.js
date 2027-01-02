/* Labels plaatsen (uit index.html gehaald met #54): per beeld kiezen welke namen er staan en waar, zonder overlap, binnen het budget en zonder knipperen.
   maakLabels(app) geeft placeLabels, measureLabels en acRect (het vak van het toestel op het scherm) terug. De lijst labels zelf en addLabel staan in index.html. */
import * as THREE from 'three';
import {SCHERM} from 'app/vlucht';

export function maakLabels(app){
const {BOL,cvDrop,scene,camera,controls,BR_C,aboveBand,vis,LF,FD,labels,HAZ,lmMinSize}=app;
const v=new THREE.Vector3();
const _ab=new THREE.Box3(),_av=new THREE.Vector3();
function acRect(){const o=app.MODE!=='fly'&&app.RB.open&&app.RB.mk&&app.RB.mk.visible?app.RB.mk/* 24 dec (Christian): in de routebriefing lag 'Modelvliegen Rosmalen' over het toestel; de vrije zone gold alleen voor je eigen vliegtuig */:app.models[SCHERM||app.ACTYPE];if(!o||!o.visible)return null;o.updateMatrixWorld(true);_ab.setFromObject(o);if(_ab.isEmpty())return null;let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
  for(let i=0;i<8;i++){_av.set(i&1?_ab.max.x:_ab.min.x,i&2?_ab.max.y:_ab.min.y,i&4?_ab.max.z:_ab.min.z).project(camera);if(_av.z>1)return null;const sx=(_av.x+1)/2*innerWidth,sy=(1-_av.y)/2*innerHeight;x0=Math.min(x0,sx);x1=Math.max(x1,sx);y0=Math.min(y0,sy);y1=Math.max(y1,sy);}
  return [x0,y0,x1,y1];}
/* 26 nov: verborgen labels maten 0 → standaard 80×16 (2–5× te klein: overlap, budget). Meten in één batch: eerst alles uitklappen (schrijven), dan alles lezen (één layout), dan terug. Per label meten gaf op de Galaxy A55 een frame van 112 ms bij ▶ (Christian, ?fps=1) */
function measureLabels(list){const todo=list.filter(L=>L.ok&&!L.w);if(!todo.length)return;const hid=todo.filter(L=>L.el.style.display!=='block');
  for(const L of hid){L.el.style.visibility='hidden';L.el.style.display='block';}for(const L of todo){L.w=L.el.offsetWidth||80;L.h=L.el.offsetHeight||16;}for(const L of hid){L.el.style.display='none';L.el.style.visibility='';}}
function placeLabels(){lmMinSize();
  const W=innerWidth,H=innerHeight,placed=[];const cam=camera.position;
  /* Christian 5 dec ('alleen labels, geen kaart' ver uitgezoomd; 'Leeuwarden boven de Amercentrale', labels > 200 km): een label alleen als wat erbij hoort zichtbaar is.
     Kaart: mist schuift mee met de zoom (kaart blijft zichtbaar), labels niet voorbij de mist. Vliegen: niet verder dan het zicht (40 km) en de horizon vanaf je hoogte. Doel blijft. */
  LF.value=app.HC?0:app.MODE==='fly'?1:.73;if(app.MODE==='fly')FD.value.set(12,35,20,50);if(app.MODE!=='fly'){const vd=cam.distanceTo(controls.target),fa=vd+Math.max(25,vd*.6),fb=vd+Math.max(80,vd*2);FD.value.set(fa,fb,vd+(fa-vd)*1.6,vd+(fb-vd)*1.5);scene.fog.near=Math.max(160,vd*1.4);scene.fog.far=Math.max(340,vd*2.8);}else if(BOL){const hz=Math.max(35,3.83*Math.sqrt(Math.max(30,cam.y/app.EXAG*1000)));scene.fog.near=hz*.55;scene.fog.far=hz*1.35;}/* nevel naar de horizon toe: ver = minder scherp */else{scene.fog.near=160;scene.fog.far=340;}
  /* Christian 12 dec: 'dichtbij meer labels, verder minder; voorbij de horizon sowieso geen' (vervangt de vaste 40 km van 5 dec). Horizon = 3,83·√h[m] km (met refractie,
     9 dec) op de echte hoogte, ook voor de kaartcamera als die laag kijkt. Dichtheid: een label reikt tot LBL_R/prio km (belangrijker = verder). */
  const hzn=m=>3.83*Math.sqrt(Math.max(30,m)),LBLMAX=app.MODE==='fly'?hzn(app.PLANE.alt*.3048):Math.min(scene.fog.near,hzn(cam.y/app.EXAG*1000)),LBL_R=80+(app.MODE==='fly'?app.PLANE.alt*.3048*.04:0);/* hoger = meer overzicht: op 2000 m reikt een label 2× zo ver */
  const dG=L=>{const q=L.pos3();return Math.hypot(q.x-app.PLANE.x,-q.z-app.PLANE.n);};/* dichtheid op grondafstand tot het toestel, niet tot de camera (die hangt hoog en achter) */
  const naastJe=L=>app.MODE==='fly'&&L.isHg&&L.top+300>app.PLANE.alt&&dG(L)<(L.isOb?6:4);/* #172 obstakel, #171 terrein (modelvliegkoker, lier) op jouw hoogte en dichtbij: dan hoort de naam erbij */
  for(const L of labels){L.prev=L.show;L.show=false;}// eerst: hysterese moet het vorige frame lezen, niet dat van twee frames terug (dat gaf knipperen 0101…, bug 24 nov Deelen)
  const list=labels.filter(L=>{
    if(!L.isGoal&&L.pos3().distanceTo(cam)>LBLMAX*(L.prev?1.05:1))return false;
    if(L.tile&&!app.TILE_ST[L.tile].on)return false;// heel NL: labels van een verre tegel niet
    if(app.MODE==='fly'&&!L.isAir&&!L.isGoal&&!L.isPin&&L.prio>0&&dG(L)>LBL_R/L.prio*(L.prev?1.08:1))return false;
    if(L.ref&&(L.ref.hidden||!(vis[L.ref.group.id]||L.ref.forceShow)))return false;
    if(L.tickFt!==undefined&&L.tickFt>app.CAP)return false;
    if(L.ref&&L.ref.lo!==undefined&&aboveBand(L.ref))return false;
    if(L.ref&&typeof app.MODE!=='undefined'&&app.MODE==='fly'&&!L.ref.near)return false;
    if(L.isAir&&L.ref&&(typeof app.MODE==='undefined'||app.MODE!=='fly')&&!L.ref.forceShow){// kaart: label aan/uit op afstand (geen vervaging); gevaren reiken verder
      const vd=camera.position.distanceTo(controls.target),far=vd*(HAZ.has(L.ref.layer)?1.6:1.0)*(L.prev?1.1:1);if(L.pos3().distanceTo(cam)>Math.max(far,(HAZ.has(L.ref.layer)?45:35)*(L.prev?1.1:1)))return false;}/* 0j: luchtruim reikt minstens zo ver als plaatsnamen (was 25 vs 45) */
    if(L.isAir&&L.ref&&(typeof app.MODE==='undefined'||app.MODE!=='fly')&&!L.ref.forceShow){/* heel NL (26 nov): uitgezoomd alleen labels van volumes die op het scherm groot genoeg zijn; gevaren eerder. Hysterese tegen knipperen */
      const R=Math.sqrt(L.ref.size||1),k=R/Math.max(1,L.pos3().distanceTo(cam))*(L.prev?1.2:1);if(k<(HAZ.has(L.ref.layer)?.045:.09))return false;}
    if(app.MODE!=='fly'&&typeof app.RB!=='undefined'&&(app.RB.pick||app.RB.open)&&(L.isPin||L.isLake||L.isLm||/\b(road|knp|water)\b/.test(L.el.className)))return false;/* 26 dec (speelronde, 4 van 4): ook bij een stop geen stadions, meren, wegbordjes of 'sonde'; plaatsen, terreinen en torens blijven */
    if(app.MODE!=='fly'&&typeof app.RB!=='undefined'&&(app.RB.pick||app.RB.open&&!app.$('rb').classList.contains('stop'))){/* 24 dec: een route kies je op plaatsnaam; niemand vond Breda of Nijmegen */const c=L.el.className;if(/\b(road|knp)\b/.test(c)||L.isLm||L.isHg)return false;if(L.isAir&&L.ref&&L.ref.lo>Math.max(app.RB.alt,2000)+1500)return false;}
    if(L.isPin&&app.MODE==='fly')return false;
    if(L.isGoal&&!app.goalViz.visible)return false;
    if(L.isHg&&(!vis.gld&&!L.isOb/* #179: een obstakel staat er altijd, ook met de zweefvelden uit */||app.RELAX||(L.isOb?(app.MODE==='fly'?dG(L):L.pos3().distanceTo(cam))>app.OBZ.km()*(L.prev?.95:.9)/* #182: naam en model verschijnen samen, vanaf je toestel gemeten */:L.pos3().distanceTo(cam)>(app.MODE==='fly'?15:60)*(L.dicht?.55:1))))return false;
    if(app.RELAX&&(L.isPin||L.isAir))return false;
    if(app.WJ_STOP&&!L.isAir&&!L.isTown){if(L.vlv===undefined)L.vlv=L.el.textContent.includes('✈');if(!L.vlv)return false;}/* #24 (testpanel 22 dec, 4/4): alleen het gebied, vliegvelden en plaatsen; geen wegen en kanalen */
    if(app.TOUR_F&&L.isAir&&L!==app.TOUR_F.label)return false;/* #81 (instructeur 6 dec): in de rondleiding alleen het label van het besproken gebied */
    if(L.isKnp&&L.pos3().distanceTo(cam)>6)return false;
    if(L.isTown&&(innerWidth<=600&&app.MODE!=='fly'||(app.MODE==='fly'?dG(L)>14:L.pos3().distanceTo(cam)>45)))return false;/* 12 dec: vliegend grondafstand tot het toestel (camera hangt hoog en achter) */
    if(L.isLm&&!L.isGoal&&app.MODE==='fly'&&app.MISSION&&dG(L)>8)return false;
    if(L.isLake&&L.pos3().distanceTo(cam)>(typeof app.MODE!=='undefined'&&app.MODE==='fly'?12:app.LM_NEAR))return false;
    if(L.isVrp&&(app.RELAX||L.pos3().distanceTo(cam)>(typeof app.MODE!=='undefined'&&app.MODE==='fly'?20:40)))return false;
    if(L.isLm&&(!app.LM_ON||((typeof app.MODE==='undefined'||app.MODE!=='fly')&&L.pos3().distanceTo(cam)>app.LM_NEAR*(L.prev?1.15:1))))return false;
    if(typeof app.MODE!=='undefined'&&app.MODE==='fly'&&L.tickFt!==undefined)return false;
    return true;});
  for(const L of list){const p=cvDrop(L.pos3());L.d=p.distanceTo(cam);v.copy(p).project(camera);L.sx=(v.x+1)/2*W;L.sy=(1-v.y)/2*H;L.ok=v.z<1&&L.sx>-50&&L.sx<W+50&&L.sy>-20&&L.sy<H+20;}
  /* 0j (Christian 1 dec): volgorde = soort + afstand. Alleen 'soort' liet een stad of herkenningspunt op 40 km vóór een CTR op 5 km gaan (prio 1,5–2 vs 1–3).
     Nu telt elke 15 km als één prioriteitsstap: luchtruim dichtbij eerst, dan plaatsen/herkenningspunten van dichtbij naar ver (oriëntatie blijft). */
  const kies=app.MODE!=='fly'&&typeof app.RB!=='undefined'&&(app.RB.pick||app.RB.open&&!app.$('rb').classList.contains('stop')),pr=L=>L.isPin?-99:kies&&L.prio===9?-50+(L.stad?0:5)+(L.d||0)/15:app.MODE!=='fly'&&(L.stad||L.ref&&HAZ.has(L.ref.layer))?(L.stad?.4:L.prio-4)+(L.d||0)/15-(L.prev?.5:0)/* 24 dec (5 van 5 kaarttesters: geen naam bij Den Bosch, op geen enkel zoomniveau; de Sint-Jan en de A59 gingen voor): op de kaart gevaren eerst, dan grote steden */:(app.MODE==='fly'&&!L.isAir?(naastJe(L)?.8:L.prio)*(1+dG(L)/10):L.prio+(L.d||0)/15)-(L.prev?0.5:0);/* 12 dec (Christian: 'dichtbij meer, verder minder'): vliegend weegt afstand zwaarder, op grondafstand *//* #61: de sonde gaat altijd voor (anders verdween hij achter een label dichterbij) */list.sort((a,b)=>pr(a)-pr(b)||a.idx-b.idx);
  const BR=(()=>{const t=performance.now();if(t-BR_C.t<500)return BR_C.r;BR_C.t=t;const r=[];/* 12 dec: niet alleen het missievak; geen label onder een knop of chip (tempo ×10 over een brugnaam, SE liggend) */
    for(const e of document.querySelectorAll('#banner,#ctrl,#coll,#tChip,#loc,#timebar,#btnMode,#btnPanel,#btnHome,#btnRoute,#compass,#north,#offLbl,#rbTop,#vChip,#relaxChip')){if(e.closest('.hidden'))continue;const q=e.getBoundingClientRect();/* verborgen = maat 0; niet op style.display kijken: het kompas heeft daar 'none' en wordt via de CSS getoond */if(q.width>0&&q.height>0)r.push([q.left,q.top,q.right,q.bottom]);}BR_C.vrij=Math.max(W*H*.3,W*H-r.reduce((o,q)=>o+Math.max(0,Math.min(W,q[2])-Math.max(0,q[0]))*Math.max(0,Math.min(H,q[3])-Math.max(0,q[1])),0));return BR_C.r=r;})();/* hooguit 2×/s meten: geen layout per frame (30 fps) */
  const AR=(()=>{const A=acRect();return A&&((typeof app.MODE!=='undefined'&&app.MODE==='fly')||(A[2]-A[0])*(A[3]-A[1])>400)?A:null;})();/* 1 dec (Christian, A55 kaartmodus): toestel staat ook in de kaart in beeld → labels ook daar eromheen (was alleen vliegmodus); een stipje in de verte (< 400 px²) blokkeert niets (d_label_near_air p7l: CTR-label weg door 11×2 px toestel) */
  /* Christian 26 nov: niet te druk. Budget: luchtruim, doel en sonde altijd; de rest (wegen, water, plaatsen, herkenningspunten, terreinen) samen ≤ 15% van het scherm in de kaart, ≤ 10% in vliegmodus. Al getoond = 10% marge (geen knipperen). */
  const FLY=typeof app.MODE!=='undefined'&&app.MODE==='fly',BUD=FLY?.08*BR_C.vrij:W*H*.15;let usedA=0,airA=0,SPELD=null;/* #194 (Christian 30 dec: 'het gaat om hoeveel ruimte de labels innemen', niet om een aantal): in de vlucht delen alle labels samen 8% van de vrije ruimte: het venster zonder adresbalk, min onze eigen knoppen en meldingen. Een laptop toont dus veel, liggend op een telefoon blijft het minste over. Luchtruim staat er altijd en gaat er eerst af; van de rest telt iets op 30 km twee keer zo zwaar als iets binnen 15 km */// Christian 25 nov: labels bedekten het eigen toestel → vrije zone; hysterese (al getoond = kleinere marge) tegen knipperen
  for(const L of list){if(!L.ok)continue;if(!L.w){const e=L.el,hid=e.style.display!=='block';if(hid){e.style.visibility='hidden';e.style.display='block';}L.w=e.offsetWidth||80;L.h=e.offsetHeight||16;if(hid){e.style.display='none';e.style.visibility='';}}/* stotter-a: per label meten (zoals vóór 26 nov 20:58) */
    const isTick=L.tickFt!==undefined;if(!isTick&&(L.sx<(L.prev?-6:2)||L.sx>W-(L.prev?-6:2)))continue;let x0=isTick?L.sx:Math.max(4,Math.min(W-L.w-4,L.sx-L.w/2))/* #81: helemaal in beeld of niet; bij de rand schuift het label mee naar binnen */;let y0=L.isPin?L.sy-L.h-6:L.sy-L.h/2;/* #61: ▼ wijst naar de tikplek op de grond */const r=[x0-2,y0-2,x0+L.w+2,y0+L.h+2];
    /* 24 dec: raakt het een knop of het kompas aan de rand, dan schuift het ernaast, zolang het punt onder het label blijft; anders was een CTR-label op 320 px weg door één pixel kompas */
    if(!isTick&&!L.isPin){const B=BR.find(B=>r[0]<B[2]&&r[2]>B[0]&&r[1]<B[3]&&r[3]>B[1]);if(B){const nx=(B[0]+B[2])/2<L.sx?B[2]+4:B[0]-L.w-4;if(nx>=4&&nx+L.w<=W-4&&nx<L.sx&&nx+L.w>L.sx){x0=nx;r[0]=x0-2;r[2]=x0+L.w+2;}
      else{const dn=B[3]+3-y0,up=y0+L.h+3-B[1],d=dn<=up?dn:-up;if(Math.abs(d)<=L.h){y0+=d;r[1]=y0-2;r[3]=y0+L.h+2;}}/* te breed (Safari op 320 px): een klein stukje eronder of erboven */}}
    if(SPELD&&!isTick&&!L.isPin){const S=SPELD,over=q=>[...placed,...BR].some(z=>q[0]<z[2]&&q[2]>z[0]&&q[1]<z[3]&&q[3]>z[1]);if(r[0]<S[2]&&r[2]>S[0]&&r[1]<S[3]&&r[3]>S[1]){/* de ▼ van de sonde lag op de bovengrens van de CTR eronder ('grond – ▼00 ft'): de naam schuift eronder of erboven, als daar plek is; anders blijft hij staan (#61: de sonde duwt geen naam weg) */
      const dn=S[3]+1-r[1],up=r[3]-S[1]+1,m=L.onder===undefined?0:10,o=dn+(L.onder===false?m:0)<=up+(L.onder?m:0);for(const k of [...(o?[dn,-up]:[-up,dn]),...(o?[dn+L.h+3,-up-L.h-3]:[-up-L.h-3,dn+L.h+3])/* kleine iPhone met brede letter: dan één regel verder */])if(!over([r[0],r[1]+k,r[2],r[3]+k])){y0+=k;r[1]+=k;r[3]+=k;L.onder=k>0;break;}/* geen plek ernaast: een wegnummer of waternaam wijkt voor de plek waar je kijkt; luchtruim blijft altijd staan */if(!L.isAir&&!L.isGoal&&!naastJe(L)&&r[0]<S[2]&&r[2]>S[0]&&r[1]<S[3]&&r[3]>S[1])continue;}else L.onder=undefined;}
    const gev=naastJe(L);/* #172 (25 dec): obstakel op jouw hoogte en dichtbij = gevaar: de naam gaat voor het labelbudget, en schuift naast of boven wat er al staat in plaats van te verdwijnen */
    const bots=q=>placed.some(z=>q[0]<z[2]&&q[2]>z[0]&&q[1]<z[3]&&q[3]>z[1]);if(bots(r)){if(!gev)continue;let k=1;while(k<=4&&bots([r[0],r[1]-k*(L.h+5),r[2],r[3]-k*(L.h+5)]))k++;if(k>4||r[1]-k*(L.h+5)<4)continue;const u=k*(L.h+5);y0-=u;r[1]-=u;r[3]-=u;}
    if(BR.some(B=>r[0]<B[2]&&r[2]>B[0]&&r[1]<B[3]&&r[3]>B[1]))continue;/* #81 (6 dec, kleine iPhone): geen label onder het missievak */
    if(AR&&!L.isPin){const m=L.prev?2:14;if(r[0]<AR[2]+m&&r[2]>AR[0]-m&&r[1]<AR[3]+m&&r[3]>AR[1]-m){if(!L.isOb&&!gev)continue;/* een herkenningspunt recht vooruit (Domtoren) schuift ook naast het toestel */const vrij=q=>q[0]>=4&&q[2]<=W-4&&q[1]>=4&&![...placed,...BR].some(z=>q[0]<z[2]&&q[2]>z[0]&&q[1]<z[3]&&q[3]>z[1]),nx=L.sx>(AR[0]+AR[2])/2?AR[2]+17:AR[0]-17-L.w,op=y0+L.h+3-(AR[1]-14);
      if(nx<L.sx&&nx+L.w>L.sx&&vrij([nx-2,r[1],nx+L.w+2,r[3]])){x0=nx;r[0]=nx-2;r[2]=nx+L.w+2;}else if(gev&&op<=110&&vrij([r[0]+2,r[1]-op,r[2]-2,r[3]-op])){y0-=op;r[1]-=op;r[3]-=op;}else continue;}}
    if(L.prio>=9&&L.d>140&&!(kies&&L.stad))continue;
    {const ess=L.isAir||L.isGoal||L.isPin||gev,la=L.w*L.h;const kost=FLY&&!ess?la*Math.max(1,dG(L)/15):la;if(!ess&&usedA+kost>(FLY?Math.max(BUD*.4,BUD-airA):BUD)*(L.prev?1.1:1))continue;if(FLY&&ess)airA+=la;else usedA+=kost;}
    if(L.isPin)SPELD=r;else placed.push(r);/* #61: de sonde ligt bovenop (z-index) en duwt geen luchtruimlabel weg (d_defaults_labels/d_label_near_air 6 dec) */L.show=true;{const tf=`translate(${Math.round(x0)}px,${Math.round(y0)}px)`;if(L.tf!==tf){L.tf=tf;L.el.style.transform=tf;}}/* 28 nov: alleen bij verandering (minder stijlwerk) */}
  for(const L of labels){const disp=L.show?'block':'none';if(L.el.style.display!==disp)L.el.style.display=disp;}
}
return {acRect,measureLabels,placeLabels};}
