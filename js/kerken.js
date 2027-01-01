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
  if(q.length>8)k.t={x:X+q[5]/1e3,n:N+q[6]/1e3,b:Math.min(14,Math.max(5,q[7]))/1e3,h:(q[8]||Math.min(60,Math.max(20,q[7]*5.5)))/1e3};L.push(k);}return L;}

const dak=(l,b,y0,y1,c)=>{const g=new THREE.BufferGeometry(),a=l/2,d=b/2,V=[[-a,y0,d],[a,y0,d],[a,y1,0],[-a,y1,0],[-a,y0,-d],[a,y0,-d]],F=[0,1,2,0,2,3,5,4,3,5,3,2,1,5,2,4,0,3];g.setAttribute('position',new THREE.Float32BufferAttribute(F.flatMap(i=>V[i]),3));return [g,c];};
const SCHIP=()=>[lmBox(1,.55,1,0,0,0,0xb59574),dak(1.02,1.08,.53,1,0x858c8f)];
const TOREN=()=>[lmBox(1,.64,1,0,0,0,0xb8977a),lmBox(1.1,.03,1.1,0,.63,0,0xcbb294),[new THREE.CylinderGeometry(.02,.72,.34,4).rotateY(Math.PI/4).translate(0,.83,0),0x4f5b60]];

export function maakKerken({tekst,plek,schaal,aan,bezet,stand}){
 const KERK={list:leesKerken(tekst),grp:new THREE.Group(),at:null,R:11,CAP:260,u:{uKK:{value:.01},uKB:{value:3}}},
  mat=terr(new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide})),ob=mat.onBeforeCompile;
 /* op afstand iets groter dan echt (hooguit 1,8 keer), anders is een toren van 8 m breed na 3 km een halve pixel */
 mat.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,KERK.u);sh.vertexShader='uniform float uKK;uniform float uKB;\n'+sh.vertexShader.replace('#include <begin_vertex>','float kS=clamp(uKK*distance(cameraPosition,instanceMatrix[3].xyz),1.0,1.8);vec3 transformed=position*vec3(kS,kS*uKB,kS);');};
 mat.customProgramCacheKey=()=>'kerk';
 const maak=(d,nm)=>{const o=new THREE.InstancedMesh(vcGeo(d()),mat,KERK.CAP);o.frustumCulled=false;o.count=0;o.name=nm;KERK.grp.add(o);return o;},S=maak(SCHIP,'kerkschip'),T=maak(TOREN,'kerktoren'),M=new THREE.Matrix4(),Q=new THREE.Matrix4(),V=new THREE.Vector3();
 KERK.S=S;KERK.T=T;
 function zet(q,i,x,n,r,l,h,b){q.setMatrixAt(i,M.makeTranslation(x,0,-n).multiply(Q.makeRotationY(r)).scale(V.set(l,h,b)));}
 function tick(hoek,hoogte){KERK.grp.visible=aan();if(!KERK.grp.visible)return;
  KERK.u.uKB.value=Math.max(1,schaal()/2);KERK.u.uKK.value=5*2*Math.tan(hoek*Math.PI/360)/(.009*hoogte);/* 9 m breed is nooit smaller dan 5 pixels, tot de grens van 1,8 */
  const [x,n,z]=plek(),st=stand();if(KERK.at&&KERK.at[3]===st&&Math.hypot(KERK.at[0]-x,KERK.at[1]-n)<1.5&&Math.abs(KERK.at[2]-z)<.3*z)return;KERK.at=[x,n,z,st];
  const R=KERK.R*Math.min(z,2.5),B=[];for(const k of KERK.list){const dx=k.x-x,dn=k.n-n;if(dx<R&&dx>-R&&dn<R&&dn>-R&&!bezet(k.x,k.n))B.push([dx*dx+dn*dn,k]);}
  B.sort((a,b)=>a[0]-b[0]);let t=0;const N=Math.min(B.length,KERK.CAP);
  for(let i=0;i<N;i++){const k=B[i][1];zet(S,i,k.x,k.n,k.r,k.l,k.h,k.b);if(k.t)zet(T,t++,k.t.x,k.t.n,k.r,k.t.b,k.t.h,k.t.b);}
  S.count=N;T.count=t;S.instanceMatrix.needsUpdate=T.instanceMatrix.needsUpdate=true;}
 return {KERK,tick};}
