/* Hoogspanning (#54): vakwerkmasten met draden dichtbij, streepjes ver weg, voor heel NL.
   maakStroom({camera, controls, toestel, vliegt}) geeft PWM en tick() (elk frame) terug; PWM.add(lijn, masthoogte, groep) voegt een lijn toe. In de scène zetten doet index.html.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus. */
import * as THREE from 'three';
import {TERR,terr} from 'app/relief';
import {PUNT,maakZicht} from 'app/zicht';

/* #149 (Christian 21 dec: 'hoogspanningsmasten mooier'; buiten de oude regio stonden verticale streepjes). Eén systeem voor heel NL: dichtbij (< 14 km) vakwerkmast met traversen, bliksemdraad en
   doorhangende draden als één instanced lijnobject met vaste capaciteit (elke ±2 km de dichtstbijzijnde overspanningen invullen, nooit nieuwe buffers); verder weg draad + mast als streep, dat deel
   tekent dichtbij niets. Eén kleur voor alle hoogspanning (Christian 7 dec). Mast om de ±400 m langs de OSM-lijn (vereenvoudigd). */
export function maakStroom({camera,controls,toestel,vliegt}){
/* 1 jan (Chris: 'je ziet de nieuwe vlakken verschijnen'): de grens tussen vakwerkmast en streep versprong elke 2 km, dus kwam er een hele rij masten tegelijk bij. Nu schuift hij elk beeld mee en lopen de twee over
   3 km in elkaar over (js/zicht.js) */
const OVER=p=>`float pwq=uPWc.z>0.0?smoothstep(uPWc.z-3.0,uPWc.z,distance(${p},uPWc.xy)):1.0;if(${PUNT}`;
const PWM={R:14.5,N:900,list:[],at:null,dirty:false,u:{uPWc:{value:new THREE.Vector3(1e9,1e9,0)}},col:0x868c94};
{const seg=[],S=(a,b)=>seg.push([...a,0],[...b,0]),w0=.14,w1=.03,arm=.28,c=(a,b,y)=>[a,b,y],bot=[c(-w0,-w0,0),c(w0,-w0,0),c(w0,w0,0),c(-w0,w0,0)],top=[c(-w1,-w1,1),c(w1,-w1,1),c(w1,w1,1),c(-w1,w1,1)];
 for(let k=0;k<4;k++){S(bot[k],top[k]);S(bot[k],top[(k+1)%4]);}
 for(const y of [.62,.82]){const q=w0+(w1-w0)*y;S(c(0,-arm,y),c(0,arm,y));S(c(0,-arm,y),c(0,-q,y+.08));S(c(0,arm,y),c(0,q,y+.08));}S(c(0,-w1,1),c(0,0,1.12));S(c(0,w1,1),c(0,0,1.12));
 for(const [b,y] of [[-arm,.62],[arm,.62],[-arm,.82],[arm,.82],[0,1.12]])for(let t=0;t<5;t++)for(const q of [t/5,(t+1)/5])seg.push([0,b,y-.22*4*q*(1-q)*(b?1:.7),q]);
 const g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(seg.flatMap(p=>[p[0],p[1],p[2]]),3));g.setAttribute('aT',new THREE.Float32BufferAttribute(seg.map(p=>p[3]),1));
 for(const [k,n] of [['iP',4],['iD',4],['iH',1]])g.setAttribute(k,new THREE.InstancedBufferAttribute(new Float32Array(PWM.N*n),n));g.instanceCount=0;
 const m=terr(new THREE.LineBasicMaterial({color:PWM.col}),false),ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);sh.vertexShader='attribute float aT;attribute float iH;attribute vec4 iP;attribute vec4 iD;varying vec2 vPW;\n'+sh.vertexShader.replace('#include <begin_vertex>','vec2 pwd=mix(iD.xy,iD.zw,aT),pwb=mix(iP.xy,iP.zw,aT)+(pwd*position.x+vec2(-pwd.y,pwd.x)*position.y)*iH;vec3 transformed=vec3(pwb.x,position.z*iH,pwb.y);vPW=mix(iP.xy,iP.zw,aT);');Object.assign(sh.uniforms,PWM.u);sh.fragmentShader='uniform vec3 uPWc;varying vec2 vPW;\n'+sh.fragmentShader.replace('void main() {','void main() {\n'+OVER('vPW')+'<=pwq)discard;');};
 m.customProgramCacheKey=()=>'pwm';PWM.mesh=new THREE.LineSegments(g,m);PWM.mesh.frustumCulled=false;PWM.mesh.userData.pwm=true;
 const f=PWM.far=terr(new THREE.LineBasicMaterial({color:PWM.col}),false),of=f.onBeforeCompile;f.onBeforeCompile=sh=>{of(sh);if(!TERR)return;/* zonder reliëf bestaat vTW niet */Object.assign(sh.uniforms,PWM.u);sh.fragmentShader='uniform vec3 uPWc;varying vec2 vTW;\n'+sh.fragmentShader.replace('void main() {','void main() {\n'+OVER('vTW')+'>pwq)discard;');};f.customProgramCacheKey=()=>'pwf';}
/* lijn [[x,n],…] + masthoogte H (km) → overspanningen voor dichtbij, streep voor ver weg (in grp of als losse punten) */
PWM.add=(pts,H,grp)=>{const T=[],S=[];for(let i=0;i<pts.length-1;i++){const [ax,an]=pts[i],[bx,bn]=pts[i+1],nS=Math.max(1,Math.round(Math.hypot(bx-ax,bn-an)/.4));for(let j=0;j<nS;j++)T.push([ax+(bx-ax)*j/nS,an+(bn-an)*j/nS]);}T.push(pts[pts.length-1]);
 const D=T.map((p,i)=>{const o=T[Math.max(0,i-1)],q=T[Math.min(T.length-1,i+1)],dx=q[0]-o[0],dz=-(q[1]-o[1]),l=Math.hypot(dx,dz)||1;return [dx/l,dz/l];});
 for(let i=0;i<T.length;i++){const q=Math.min(T.length-1,i+1);PWM.list.push([T[i][0],T[i][1],T[q][0],T[q][1],H,...D[i],...D[q]]);S.push(new THREE.Vector3(T[i][0],0,-T[i][1]),new THREE.Vector3(T[i][0],H,-T[i][1]));if(q>i)S.push(new THREE.Vector3(T[i][0],H*.9,-T[i][1]),new THREE.Vector3(T[q][0],H*.9,-T[q][1]));}
 PWM.dirty=true;if(grp)grp.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(S),PWM.far));return S;};
const ZI=maakZicht();
function tick(){const c=vliegt()?[toestel().x,toestel().n]:[controls.target.x,-controls.target.z],near=vliegt()||camera.position.distanceTo(controls.target)<30;PWM.mesh.visible=near;if(!near){PWM.u.uPWc.value.z=0;return;}
 const zicht=()=>PWM.u.uPWc.value.set(c[0],-c[1],ZI(c,PWM.at,PWM.r));
 if(!PWM.dirty&&PWM.at&&Math.hypot(PWM.at[0]-c[0],PWM.at[1]-c[1])<2){zicht();return;}PWM.dirty=false;PWM.at=c;const L=[];for(const s of PWM.list){const d=Math.hypot(s[0]-c[0],s[1]-c[1]);if(d<PWM.R+.5)L.push([d,s]);}
 let r=PWM.R;if(L.length>PWM.N){L.sort((a,b)=>a[0]-b[0]);r=Math.min(r,L[PWM.N][0]-.5);L.length=PWM.N;}/* te druk: kleinere straal, geen gat tussen dichtbij en ver */
 const g=PWM.mesh.geometry,P=g.attributes.iP,D=g.attributes.iD,H=g.attributes.iH;L.forEach(([,s],i)=>{P.setXYZW(i,s[0],-s[1],s[2],-s[3]);D.setXYZW(i,s[5],s[6],s[7],s[8]);H.setX(i,s[4]);});P.needsUpdate=D.needsUpdate=H.needsUpdate=true;g.instanceCount=L.length;PWM.r=r;zicht();}
return {PWM,tick};}
