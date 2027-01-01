/* Herkenningspunten uit de kaarttegels (#54): molens, watertorens, vuurtorens, schoorstenen, koeltorens, stadions, hoogbouw en kerken.
   maakHerkenning({camera, controls, toestel, vliegt, schaal, aan, bol, eigen, dubbel, vindbaar}) geeft LMK, add() (punt uit een tegel) en tick() (elk frame) terug; in de scène zetten doet index.html.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus · schaal() = hoogteschaal · aan() = herkenningspunten aan · bol = met de bolling van de aarde · eigen() = plekken [x,n] met een eigen model ·
   dubbel(x,n) = staat daar al een obstakel uit de AIP · vindbaar({nm,x,n,tile}) = meld een punt aan voor de sonde. */
import * as THREE from 'three';
import {proj} from 'app/geo';
import {terr} from 'app/relief';
import {PUNT,maakZicht} from 'app/zicht';
import {vcGeo,LMK_VORM} from 'app/vormen';

/* #118/#119 (Christian 9 dec: 'één systeem voor heel NL'): herkenningspunten uit OSM (tools/build_landscape.py landmarks2) met één vormenbibliotheek. Per soort één InstancedMesh met vaste
   capaciteit; elke ±2 km worden de dichtstbijzijnde ingevuld (A3 van #124: elke soort heeft zijn eigen zichtafstand). Samen 7 draw calls, nooit nieuwe buffers tijdens het vliegen.
   Hoogte uit OSM; staat die er niet, dan een gewone maat voor die soort (vereenvoudigd). Schaal op afstand zoals lmMinSize, maar in de vertex shader. */
export function maakHerkenning({camera,controls,toestel,vliegt,schaal,aan,bol,eigen,dubbel,vindbaar}){
const LMK={own:[],cap:{M:300,W:70,V:50,C:14,K:14,S:48,H:190,T:70},R:{M:16,W:30,V:60,C:60,K:60,S:40,H:40,T:30},list:[],mesh:{},z:{}/* per soort: midden en zichtafstand */,r:{},at:null,dirty:false,grp:new THREE.Group(),u:{uLK:{value:.02},uLB:{value:3}}};
{const mat=(lim,k)=>{const m=terr(new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide})),ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,LMK.u,{uLZ:LMK.z[k]});sh.vertexShader='uniform float uLK;uniform float uLB;uniform vec3 uLZ;varying float vLZ;\n'+sh.vertexShader.replace('#include <begin_vertex>',`float lmS=clamp(uLK*distance(cameraPosition,instanceMatrix[3].xyz),uLB,uLB*3.0);vec3 transformed=position*${lim?'vec3(min(lmS,1.6),lmS,min(lmS,1.6))':'lmS'};vLZ=1.0-smoothstep(uLZ.z*0.8,uLZ.z,distance(uLZ.xy,instanceMatrix[3].xz));if(vLZ<=0.0)transformed=vec3(0.0);`);
 sh.fragmentShader='varying float vLZ;\n'+sh.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nif(vLZ<'+PUNT+')discard;');};m.customProgramCacheKey=()=>'lmk'+(lim?1:0);return m;};
 for(const k in LMK.cap){LMK.z[k]={value:new THREE.Vector3(0,0,0)};const o=new THREE.InstancedMesh(vcGeo(LMK_VORM[k]()),mat(k==='S'||k==='K',k),LMK.cap[k]);o.frustumCulled=false;o.count=0;o.name='lmk'+k;LMK.mesh[k]=o;LMK.grp.add(o);}}
const LMK_H={M:26,W:42,V:30,C:100,K:90,S:28,H:70,T:75},LMK_ICO={S:'🏟️',V:'🗼',H:'🏢',T:'⛪',W:'🗼'};
/* een tegel levert zijn punten aan; wat al een eigen model heeft (Philips Stadion, Domtoren …) niet nog eens */
function add(m,AL,id){if(!LMK.own.length)LMK.own=eigen();
  const [k0,nm,lo,la]=m,k=k0==='H'&&(m[5]||/kerk|toren.*(kerk|sint|st\.)|kathedraal|basiliek|^(sint|st\.?)[ -]/i.test(nm))?'T':k0,[x,n]=proj(lo,la),d=k==='M'?.9:.35;
  if(LMK.own.some(o=>Math.hypot(o[0]-x,o[1]-n)<d))return;if(!/[SMK]/.test(k)&&dubbel(x,n))return;/* #179: staat dit bouwwerk in ENR 5.4, dan staat het er al als obstakel, met naam en hoogte: geen tweede model erdoorheen */const h=(k==='S'?LMK_H.S:m[4]||LMK_H[k])/1000;LMK.list.push({k,x,n,h,w:k==='S'?m[5]/1000:1,l:k==='S'?m[4]/1000:1,r:k==='S'?-m[6]*Math.PI/180:(lo*7919%1)*(k==='M'?.8:.3),nm,tile:id});LMK.dirty=true;
  if(nm&&!/Bunkertoren|Catharinakerk|Vestedatoren|De Regent|Strijp/.test(nm)/* Christian 22 nov: geen label (docs/herkenningspunten-voorstel.md) */&&(k==='S'||k==='T'||(k==='V'&&h>=.02&&(m[4]||/vuurtoren/i.test(nm)))||(k==='H'&&h>=.09))){const LL=AL((LMK_ICO[k]||'')+' '+nm.replace(/^Vuurtoren (van )?/,'Vuurtoren '),'lm',()=>new THREE.Vector3(x,h*LMK.u.uLB.value+.12,-n),k==='S'?2.1:2.2/* na de bruggen (2): de dichtstbijzijnde brug houdt zijn label (#84) */);LL.isLm=true;LL.isLmk=k;if(k==='S'||k==='V')vindbaar({nm,x,n,tile:id});}}
const ZI=Object.fromEntries(Object.keys(LMK.cap).map(k=>[k,maakZicht()]));
function tick(){const c=vliegt()?[toestel().x,toestel().n]:[controls.target.x,-controls.target.z],z=vliegt()?1:Math.max(1,camera.position.distanceTo(controls.target)/25);
  LMK.grp.visible=aan();const base=Math.max(1,schaal()/2),P=document.body.classList.contains('big')?22:14;LMK.u.uLB.value=base;LMK.u.uLK.value=P*2*Math.tan(camera.fov*Math.PI/360)/(.1*innerHeight);
  /* vliegend komt elk punt geleidelijk in beeld (js/zicht.js); op de kaart staat alles er meteen */const zicht=()=>{for(const k in LMK.z)LMK.z[k].value.set(c[0],-c[1],vliegt()?ZI[k](c,LMK.at,LMK.r[k]):1e9);};
  if(!LMK.dirty&&LMK.at&&Math.hypot(LMK.at[0]-c[0],LMK.at[1]-c[1])<2&&Math.abs(LMK.at[2]-z)<.3*z){zicht();return;}LMK.dirty=false;LMK.at=[c[0],c[1],z];
  const B={},far=bol&&vliegt()?1.7:1;/* bol: objecten blijven tot de horizon staan */for(const o of LMK.list){const d=Math.hypot(o.x-c[0],o.n-c[1]);if(d<LMK.R[o.k]*z*far+2)(B[o.k]||(B[o.k]=[])).push([d,o]);}
  const X=LMK.M||(LMK.M=new THREE.Matrix4()),R=LMK.M2||(LMK.M2=new THREE.Matrix4());
  for(const k in LMK.mesh){const L=(B[k]||[]).sort((a,b)=>a[0]-b[0]),q=LMK.mesh[k],N=Math.min(L.length,LMK.cap[k]);LMK.r[k]=N<L.length?L[N][0]:LMK.R[k]*z*far+2;for(let i=0;i<N;i++){const o=L[i][1];q.setMatrixAt(i,X.makeTranslation(o.x,0,-o.n).multiply(R.makeRotationY(o.r)).scale(LMK.V.set(o.w,o.h,o.l)));}q.count=N;q.instanceMatrix.needsUpdate=true;}zicht();}
LMK.V=new THREE.Vector3();
return {LMK,add,tick};}
