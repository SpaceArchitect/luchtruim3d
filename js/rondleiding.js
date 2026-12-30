/* Rondleiding langs de soorten luchtruim en 'Wat is er veranderd?' na een AIRAC-wissel (#54). Samen in één module: ze delen hetzelfde venster (#tour).
   maakRondleiding(app) hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {FT,proj,gx0,gn0,gx1,gn1,decode,area} from 'app/geo';
import {lijn} from 'app/iconen';

export let TI_=-1;
export function maakRondleiding(app){
const {WAS_HIER,DATA,SUP0322_SPLIT,LAYERS,scene,camera,update,$,oneMenu,setRelax,tweenCam,startGet,startSet,isNieuw,setMode,openChooser}=app;
// ---------- RONDLEIDING (backlog M4): korte geleide camera-tour langs de soorten luchtruim; teksten uit de data zelf ----------
const TOUR=[
 {id:null,txt:()=>'Dit is het luchtruim boven Nederland in 3D, met de hoogte 6× overdreven. Elke kleur is een soort luchtruim. We lopen de belangrijkste soorten langs.',cam:()=>{const c=[(gx0+gx1)/2,(gn0+gn1)/2];return [[c[0]-30,95,-(c[1]-95)],[c[0],0,-c[1]]];}},
 {id:'EHEH',txt:f=>`<b>CTR</b> (controlezone), hier <b>${f.name}</b>: begint op de grond en loopt tot ${f.hiTxt}. Klasse ${f.cls}: je hebt <b>klaring</b> nodig van de toren.`},
 {id:'EHEH1',txt:f=>`<b>TMA</b> (naderingsgebied), <b>${f.name}</b>: zweeft boven de grond, van ${f.loTxt} tot ${f.hiTxt}. <b>Eronder</b> mag je zonder klaring vliegen, als daar geen ander luchtruim ligt. Let op je hoogte!`},
 {id:'EHP29',txt:f=>`<b>Verboden gebied</b> (P), <b>${f.name}</b>, ${f.loTxt}–${f.hiTxt}. Hier vlieg je <b>nooit</b> in. Op de kaart is het gearceerd.`},
 {id:'EHVK',txt:f=>`<b>Militaire CTR</b>, <b>${f.name}</b>. Buiten de openingstijden wordt het een <b>RMZ</b>: dan moet je eerst oproepen (Dutch MIL Info). Met de klok bovenin zie je dat veranderen.`},
 {id:'EHAAGLD087',txt:f=>`<b>Zweefvlieggebied</b>, <b>${f.name}</b> (${f.loTxt}–${f.hiTxt}): hier vliegen zweefvliegers in de thermiek. De <b>oranje</b> kokers zijn modelvliegterreinen, de <b>paarse</b> zijn lierterreinen van scherm- en deltavliegers. Dunne <b>rode strepen</b> zijn hoge masten en torens.`},
 {id:null,txt:()=>'Zelf ontdekken? Tik op de kaart: de <b>sonde</b> laat zien wat er boven dat punt hangt. Of kies <b>Vliegen</b> en probeer een missie.',cam:null},
];

function tourGo(i){TI_=i;const st=TOUR[i];if(!st){tourStop();if(isNieuw()&&!startGet().v)openChooser('ev');return;}const f=st.id?LAYERS.find(g=>g.ident===st.id):null;if(st.id&&!f){tourGo(i+1);return;}
  $('tourTxt').innerHTML=lijn(st.txt(f))+`<br><small>${i+1}/${TOUR.length} · vereenvoudigd, de AIP is leidend</small>`;const evN=i===TOUR.length-1&&isNieuw()&&!startGet().v;if(i===TOUR.length-1)startSet('r');$('tourNext').textContent=evN?'Eerste vlucht ▶':i===TOUR.length-1?'Klaar ✓':'Volgende ▶';
  let cam=st.cam?st.cam():null;if(f){const [x,n]=f.lp,top=Math.min(f.hi,app.CAP)*FT*app.EXAG,d=Math.max(8,Math.sqrt(Math.abs(area(f.rings[0]||[[0,0]])))*1.3);cam=[[x-d*.55,Math.max(top*1.6,d*.75),-(n-d)],[x,top*.35,-n]];}
  app.selected=f||null;app.TOUR_F=f||null;update();if(cam)tweenCam(new THREE.Vector3(...cam[0]),new THREE.Vector3(...cam[1]),1400);}
function tourStart(){if(app.MODE!=='map')setMode('map');oneMenu('tour');$('info').style.display='none';$('tour').classList.remove('hidden');document.body.classList.add('xsopen');tourGo(0);}
function tourStop(){if(WJ.on)wjOff();TI_=-1;app.TOUR_F=null;$('tour').classList.add('hidden');document.body.classList.remove('xsopen');app.selected=null;update();}
$('btnTour').onclick=()=>{$('panel').classList.add('hidden');tourStart();};$('tourNext').onclick=()=>WJ.on?wjGo(WJ.i+1):tourGo(TI_+1);$('tourStop').onclick=tourStop;
// ---------- WAT IS ER VERANDERD? (#24): na een AIRAC-wissel langs elk gewijzigd gebied, met één uitleg erbij. Gebruikt het venster van de rondleiding ----------
/* data/wijzigingen.txt komt uit tools/airac_diff.py (geometrie) plus hand-regels (tijden, frequenties). Alleen geldig tijdens de eigen AIRAC (28 dagen vanaf de ingangsdatum),
   dus nooit wijzigingen tonen die nog niet gelden of allang gewoon zijn. ?wijz=1 = altijd tonen (proefkijken). */
const WJ={on:false,i:-1,L:[],nr:'',max:8,k:'l3d_airac',grp:new THREE.Group(),keep:[],...(()=>{const L=[];let nr='',t0=NaN;
  for(const l of DATA.wijzigingen.trim().split('\n')){const f=l.split('|');if(f[0]==='#airac'){nr=f[1];t0=Date.parse(f[2]+'T00:00:00Z');}
    else if(f.length>=4&&/^(nieuw|weg|anders|hand)$/.test(f[0]))L.push({soort:f[0],ids:f[1].split(','),txt:f[2],bron:f[3],
      oud:f[4]?f[4].split('~').map(o=>{const [lo,hi,r]=o.split(':');return {lo:+lo,hi:+hi,rings:r.split(';').map(decode).map(q=>q.map(([a,b])=>proj(a,b)))};}):[]});}
  const force=/[?&]wijz=1/.test(location.search),now=Date.now();return {nr,L,force,sinds:new Date(t0).toLocaleDateString('nl-NL',{day:'numeric',month:'long',timeZone:'UTC'}),geldt:force||now>=t0&&now<t0+28*864e5};})()};
scene.add(WJ.grp);
const wjEsc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
/* kop//regel//regel; wat er na → staat is de nieuwe waarde: vet */
const wjTxt=s=>{const [k,...L]=wjEsc(s).split('//');return `<b>${k}</b>`+L.map(l=>`<div>${l.replace(/→ ([^,.]+)/g,'→ <b>$1</b>')}</div>`).join('');};
const wjFeats=s=>s.soort==='weg'?[]:LAYERS.filter(f=>s.ids.includes(f.ident)||SUP0322_SPLIT.has(f.ident.slice(0,-1))&&s.ids.includes(f.ident.slice(0,-1)));/* gesplitst volume (…U) hoort bij hetzelfde gebied */
function wjClean(){for(const f of WJ.keep)f.forceShow=false;WJ.keep=[];for(const o of [...WJ.grp.children]){WJ.grp.remove(o);o.geometry.dispose();o.material.dispose();if(o.dispose)o.dispose();}}
function wjOff(){WJ.on=false;app.WJ_STOP=false;document.body.classList.remove('wijz');WJ.i=-1;wjClean();app.FOCUS=null;$('tour').setAttribute('aria-label','Rondleiding');$('tourStop').textContent='Stop';}
/* oude grens als oranje streeplijn: onder- en bovenrand plus staanders op de hoeken. Staafjes (één InstancedMesh) i.p.v. een lijn: WebGL-lijnen zijn 1 px en vielen weg tegen het volume */
function wjOud(s,d){const M=[],w=d*.0045,on=d*.022,off=d*.014,up=new THREE.Vector3(0,0,1),v=new THREE.Vector3();
  const staaf=(a,b)=>{const L=a.distanceTo(b);if(L<1e-6)return;v.copy(b).sub(a).divideScalar(L);const q=new THREE.Quaternion().setFromUnitVectors(up,v);for(let t=0;t<L&&M.length<6000;t+=on+off){const l=Math.min(on,L-t);M.push(new THREE.Matrix4().compose(a.clone().addScaledVector(v,t+l/2),q,new THREE.Vector3(w,w,l)));}};
  for(const o of s.oud){const a=o.lo*FT*app.EXAG,b=Math.min(o.hi,app.CAP)*FT*app.EXAG;if(a>=b)continue;for(const r of o.rings){let k=1e9;for(let i=0;i<r.length;i++){const p=r[i],q=r[(i+1)%r.length],P=y=>new THREE.Vector3(p[0],y,-p[1]);
    for(const y of [a,b])staaf(P(y),new THREE.Vector3(q[0],y,-q[1]));if(k>d*.12){staaf(P(a),P(b));k=0;}k+=Math.hypot(q[0]-p[0],q[1]-p[1]);}}}
  if(!M.length)return;const m=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshBasicMaterial({color:0xffb000,depthTest:false,transparent:true}),M.length);M.forEach((x,i)=>m.setMatrixAt(i,x));m.frustumCulled=false;m.renderOrder=1101;
  /* witte rand eronder: oranje op blauw haalt anders geen 3:1 (WCAG 1.4.11) */const u=new THREE.InstancedMesh(m.geometry.clone(),new THREE.MeshBasicMaterial({color:0xffffff,depthTest:false,transparent:true}),M.length),k=new THREE.Matrix4().makeScale(1.9,1.9,1.12);M.forEach((x,i)=>u.setMatrixAt(i,x.clone().multiply(k)));u.frustumCulled=false;u.renderOrder=1100;WJ.grp.add(u,m);}
function wjGo(i){const n=WJ.L.length,S=Math.min(n,WJ.max),steps=S+(n>S?2:1);if(i>=steps){tourStop();return;}WJ.i=i;wjClean();const s=i>0&&i<=S?WJ.L[i-1]:null,F=s?wjFeats(s):[];
  const foot=`<small>${i&&s?i+'/'+n+' · ':''}${s?'bron: '+wjEsc(s.bron):'AIRAC '+WJ.nr} · vereenvoudigd</small>`/* 'de AIP is leidend' staat altijd in de voetregel */;
  let h;if(!n)h=`<b>Sinds ${WJ.sinds}</b> is er in deze app geen luchtruim veranderd.<br>`;
  else if(i===0)h=`<b>Nieuw sinds ${WJ.sinds}:</b> ${n===1?'één wijziging':n+' wijzigingen'} in het luchtruim. Vlieg je even mee? Later terugzien: ⚙, onderaan bij Over.<br>`;
  else if(s)h=wjTxt(s.txt)+(s.oud.length?'<div><span class="wjoud">Oranje streeplijn = zoals het was.</span></div>':'')+(F.length&&F.every(f=>f.hidden)?` Dit ligt boven ${app.CAP===10000?'FL100':'FL0'+app.CAP/100}, daarom zie je het hier niet.`:'');
  else h=`Er is nog meer veranderd: <ul class="wjrest">${WJ.L.slice(S).map(x=>`<li>${wjEsc(x.txt.split('//')[0])}</li>`).join('')}</ul>`;
  $('tourTxt').innerHTML=h+foot;$('tourTxt').scrollTop=0;$('tourNext').textContent=i>=steps-1?'Klaar ✓':i===0?'Vlieg mee ▶':'Volgende ▶';$('tourStop').textContent=i===0&&n?'Later':'Stop';
  app.selected=null;app.WJ_STOP=!!s;app.FOCUS=s?new Set(F):null;for(const f of F)if(!f.forceShow){f.forceShow=true;WJ.keep.push(f);}update();
  const R=[...F.flatMap(f=>f.rings),...(s?s.oud.flatMap(o=>o.rings):[])].flat();if(!R.length)return;
  let x0=1e9,n0=1e9,x1=-1e9,n1=-1e9;for(const [x,y] of R){x0=Math.min(x0,x);x1=Math.max(x1,x);n0=Math.min(n0,y);n1=Math.max(n1,y);}
  const x=(x0+x1)/2,m=(n0+n1)/2,d=Math.max(9,Math.max(x1-x0,n1-n0)*1.15)*Math.max(1,1.15/camera.aspect),top=Math.min(app.CAP,Math.max(...F.map(f=>f.hi),...s.oud.map(o=>o.hi)))*FT*app.EXAG;
  const z=m-d*(innerHeight<500?.26:.18);/* iets zuidelijker mikken: het gebied komt boven het tekstvak */if(s)wjOud(s,d);
  tweenCam(new THREE.Vector3(x-d*.45,Math.max(top*1.6,d*.8),-(z-d*.73)),new THREE.Vector3(x,top*.3,-z),1600);}
function wjSeen(){try{localStorage.setItem(WJ.k,WJ.nr)}catch(_){}}
function wjStart(){if(app.MODE!=='map')setMode('map');oneMenu('tour');if(app.RELAX)setRelax(false);WJ.on=true;document.body.classList.add('wijz');$('info').style.display='none';$('tour').setAttribute('aria-label','Wat is er veranderd?');$('tour').classList.remove('hidden');document.body.classList.add('xsopen');wjSeen();wjGo(0);}
/* eerste keer de kaart open na een nieuwe AIRAC; niet voor wie hier nog nooit was (die kent het oude luchtruim niet) */
function wjAuto(){let seen=null;try{seen=localStorage.getItem(WJ.k)}catch(_){return;}if(!WJ.geldt||!WJ.L.length||app.RELAX||(!WJ.force&&seen===WJ.nr))return;if(!WAS_HIER&&!WJ.force){wjSeen();return;}wjStart();}
$('wjRow').hidden=!WJ.geldt;$('btnWijz').onclick=()=>{$('panel').classList.add('hidden');wjStart();};
return {TOUR,tourStart,tourStop,WJ,wjGo,wjAuto};}
