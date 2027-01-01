/* #107 (1 jan 2027): elke kerk op zijn eigen plek, met de toren op de plek uit OpenStreetMap of uit de plattegrond (tools/build_kerken.py). Aan de toren herken je vanuit de lucht een dorp.
   Plek, maat en richting komen uit OSM. Is de hoogte onbekend, dan volgt die uit de breedte (vereenvoudigd); is er geen toren bekend, dan tekenen we er geen.
   maakKerken({tekst, plek, schaal, aan, bezet, stand}) geeft {KERK, tick}: plek() = [x,n,zoom] waar je bent · schaal() = hoogteschaal · aan() = herkenningspunten aan · bezet(x,n) = daar staat al een ander model ·
   stand() = een getal dat verandert als er modellen bijkomen.
   Twee tekenopdrachten (schip en toren) met vaste plaats voor de dichtstbijzijnde kerken; tijdens het vliegen ontstaat er niets nieuws. */
import * as THREE from 'three';
import {proj} from 'app/geo';
import {terr} from 'app/relief';
import {vcGeo,lmBox} from 'app/vormen';

export function leesKerken(tekst){let x=0,y=0;const L=[];for(const l of (tekst||'').split('\n')){if(!l||l[0]==='#')continue;const q=l.split(',').map(Number);if(q.length<5||q.some(Number.isNaN))continue;x+=q[0];y+=q[1];
  const [X,N]=proj(x/1e4,y/1e4),k={x:X,n:N,l:q[2]/1e3,b:q[3]/1e3,h:Math.min(.024,Math.max(.007,q[3]*.0006)),r:q[4]*Math.PI/180};
  if(q.length>8)k.t={x:X+q[5]/1e3,n:N+q[6]/1e3,b:Math.min(14,Math.max(5,q[7]))/1e3,h:(q[8]||Math.min(60,Math.max(20,q[7]*4.2)))/1e3,d:q[9]||0};L.push(k);}return L;}

const DIK=1.3;/* iets dikker dan echt: in de hoogte tekenen we ook twee keer zo groot */
const dak=(l,b,y0,y1,c)=>{const g=new THREE.BufferGeometry(),a=l/2,d=b/2,V=[[-a,y0,d],[a,y0,d],[a,y1,0],[-a,y1,0],[-a,y0,-d],[a,y0,-d]],F=[0,1,2,0,2,3,5,4,3,5,3,2,1,5,2,4,0,3];g.setAttribute('position',new THREE.Float32BufferAttribute(F.flatMap(i=>V[i]),3));return [g,c];};
const SCHIP=()=>[lmBox(1,.55,1,0,0,0,0xb59574),dak(1.02,1.08,.53,1,0x858c8f)];
/* toren: romp met drie daken in één vorm; de shader laat er per kerk één staan (soort: 0 tentdak, 1 zadeldak, 2 plat) en klapt de andere plat in de romp. Een dak is zo hoog als de toren breed is, los van de hoogte van de toren en van de hoogteschaal: anders wordt elke toren een naald (Christian 1 jan, twee keer) */
const TOREN=()=>[lmBox(1,.76,1,0,0,0,0xb8977a),lmBox(1.08,.025,1.08,0,.74,0,0xcbb294)],
 DAKEN=[()=>[[new THREE.CylinderGeometry(.01,.74,.235,4).rotateY(Math.PI/4).translate(0,.882,0),0x4f5b60]],()=>[dak(1.04,1.04,.765,.95,0x8a5a48)],()=>[lmBox(1,.06,1,0,.76,0,0xa98a6e)]];
function torenGeo(){const D=[vcGeo(TOREN()),...DAKEN.map(d=>vcGeo(d()))].map(g=>g.index?g.toNonIndexed():g),n=D.reduce((a,g)=>a+g.attributes.position.count,0),g=new THREE.BufferGeometry(),soort=new Float32Array(n);
  for(const k of Object.keys(D[0].attributes)){const q=D[0].attributes[k].itemSize,A=new Float32Array(n*q);let o=0;for(const d of D){A.set(d.attributes[k].array,o);o+=d.attributes[k].array.length;}g.setAttribute(k,new THREE.BufferAttribute(A,q,D[0].attributes[k].normalized));}
  let o=0;D.forEach((d,i)=>{soort.fill(i-1,o,o+=d.attributes.position.count);});g.setAttribute('aDeel',new THREE.BufferAttribute(soort,1));return g;}

export function maakKerken({tekst,plek,schaal,aan,bezet,stand}){
 const CAP=260,KERK={DAK:[4.7,3.8],/* hoogte van tentdak en zadeldak als factor op de breedte van de toren: nooit meer een naald (Christian 1 jan) */list:leesKerken(tekst),grp:new THREE.Group(),at:null,R:11,CAP,u:{uKK:{value:.01},uKB:{value:3}}},
  mat=terr(new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide})),ob=mat.onBeforeCompile;
 /* op afstand iets groter dan echt (hooguit 1,8 keer), anders is een toren van 8 m breed na 3 km een halve pixel */
 mat.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,KERK.u);sh.vertexShader='uniform float uKK;uniform float uKB;\nattribute float aDeel;attribute float aSoort;\n'+sh.vertexShader.replace('#include <begin_vertex>','float kS=clamp(uKK*distance(cameraPosition,instanceMatrix[3].xyz),1.0,1.8);vec3 transformed=position*vec3(kS,kS*uKB,kS);if(aDeel>=0.0&&aDeel<1.5)transformed.y=kS*(0.7645*uKB+max(0.0,position.y-0.7645)*length(instanceMatrix[0].xyz)/length(instanceMatrix[1].xyz)*(aDeel<0.5?'+KERK.DAK[0].toFixed(2)+':'+KERK.DAK[1].toFixed(2)+'));if(aDeel>=0.0&&abs(aDeel-aSoort)>0.5)transformed=vec3(0.0,0.5*kS*uKB,0.0);/* de daken die deze toren niet heeft */');};
 mat.customProgramCacheKey=()=>'kerk';
 const maak=(g,nm)=>{const o=new THREE.InstancedMesh(g,mat,KERK.CAP);o.frustumCulled=false;o.count=0;o.name=nm;KERK.grp.add(o);return o;},S=maak(vcGeo(SCHIP()),'kerkschip'),T=maak(torenGeo(),'kerktoren'),DK=new THREE.InstancedBufferAttribute(new Float32Array(CAP),1),M=new THREE.Matrix4(),Q=new THREE.Matrix4(),V=new THREE.Vector3();
 KERK.S=S;KERK.T=T;S.geometry.setAttribute('aDeel',new THREE.BufferAttribute(new Float32Array(S.geometry.attributes.position.count).fill(-1),1));T.geometry.setAttribute('aSoort',DK);
 function zet(q,i,x,n,r,l,h,b){q.setMatrixAt(i,M.makeTranslation(x,0,-n).multiply(Q.makeRotationY(r)).scale(V.set(l,h,b)));}
 function tick(hoek,hoogte){KERK.grp.visible=aan();if(!KERK.grp.visible)return;
  KERK.u.uKB.value=Math.max(1,schaal()/3);KERK.u.uKK.value=5*2*Math.tan(hoek*Math.PI/360)/(.009*hoogte);/* 9 m breed is nooit smaller dan 5 pixels, tot de grens van 1,8 */
  const [x,n,z]=plek(),st=stand();if(KERK.at&&KERK.at[3]===st&&Math.hypot(KERK.at[0]-x,KERK.at[1]-n)<1.5&&Math.abs(KERK.at[2]-z)<.3*z)return;KERK.at=[x,n,z,st];
  const R=KERK.R*Math.min(z,2.5),B=[];for(const k of KERK.list){const dx=k.x-x,dn=k.n-n;if(dx<R&&dx>-R&&dn<R&&dn>-R&&!bezet(k.x,k.n))B.push([dx*dx+dn*dn,k]);}
  B.sort((a,b)=>a[0]-b[0]);let t=0,s=0;const N=Math.min(B.length,KERK.CAP);
  for(let i=0;i<N;i++){const k=B[i][1];if(k.l)zet(S,s++,k.x,k.n,k.r,k.l,k.h,k.b);if(k.t){DK.setX(t,k.t.d);zet(T,t++,k.t.x,k.t.n,k.r,k.t.b*DIK,k.t.h,k.t.b*DIK);}}
  S.count=s;T.count=t;DK.needsUpdate=S.instanceMatrix.needsUpdate=T.instanceMatrix.needsUpdate=true;}
 return {KERK,tick};}
