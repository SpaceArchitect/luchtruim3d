/* Hoogspanningslijnen en windmolens van de eerste regio, en de zichtafstand van obstakels (OBZ, #182). Uit index.html gehaald met #54.
   maakObstakelbeeld(app) geeft de groepen, de uniforms van de windmolens (WTB) en OBZ terug. */
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {proj,BBOX} from 'app/geo';
import {mergeStatic} from 'app/vormen';
import {terr} from 'app/relief';

export function maakObstakelbeeld(app){
const {DATA,scene,camera,PWM}=app;
const pwGroup=new THREE.Group();pwGroup.add(PWM.mesh);pwGroup.visible=true;scene.add(pwGroup);const windGroup=new THREE.Group();scene.add(windGroup);/* los van pwGroup: een windmolen is een obstakel en blijft ook bij Landschap Rustig staan */const WTB={list:[],u:{uWS:{value:1},uWR:{value:0}}};
/* #182 (idee Christian 28 dec): obstakels staan EXAG× (6×) zo hoog, dus zijn ze ook 6× zo dichtbij pas te zien: in het echt ±40 km, hier 6,7 km, vanaf 6 km helemaal, met naam (#172: een obstakel op jouw hoogte binnen 6 km heeft een naam, zoals de Gerbrandytoren). Vliegend gemeten vanaf het toestel, op de kaart vanaf de camera (die staat verder weg: 3×).
   Zacht in- en uitfaden met een puntjespatroon: geen doorzichtigheid, dus geen sortering of extra tekenwerk. Buiten bereik krimpt het model tot niets. De waarschuwing (obAhead) staat hier los van. */
const OBZ={u:{uOZ:{value:new THREE.Vector4(0,0,0,5)}},km:()=>40/app.EXAG*(app.MODE==='fly'?1:3),tick(){const p=app.MODE==='fly'?OBZ.u.uOZ.value.set(app.PLANE.x,0,-app.PLANE.n,OBZ.km()):OBZ.u.uOZ.value.set(camera.position.x,camera.position.y,camera.position.z,OBZ.km());return p;},
  patch(sh,plek){Object.assign(sh.uniforms,OBZ.u);sh.vertexShader='uniform vec4 uOZ;varying float vOZ;\n'+sh.vertexShader.replace('/*obz*/',`vOZ=1.0-smoothstep(uOZ.w*0.9,uOZ.w,distance(uOZ.xyz,${plek}));if(vOZ<=0.0)transformed=vec3(0.0);`);
    sh.fragmentShader='varying float vOZ;\n'+sh.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nif(vOZ<fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(0.06711056,0.00583715)))))discard;');}};
{const raw=DATA.pwdata.trim().split('\n');const dec=s=>{let x=0,y=0;return s.split(' ').map(p=>{const v=p.split(',').map(Number);x+=v[0];y+=v[1];return [x/1e4,y/1e4,v[2]||0];});};
 
 for(const l of raw){const [k,body]=l.split('|');const P=dec(body).filter(([lo,la])=>lo>=BBOX.x0&&lo<=BBOX.x1&&la>=BBOX.y0&&la<=BBOX.y1);if(P.length<2&&k[0]==='P')continue;
  if(k[0]==='P'){const H=k==='P3'?.055:.045;const v=P.map(([lo,la])=>{const [x,n]=proj(lo,la);return new THREE.Vector3(x,H,-n);});
   PWM.add(v.map(p=>[p.x,-p.z]),H,pwGroup);}
  else for(const [lo,la,h] of P)WTB.list.push([...proj(lo,la),(h||100)/1000]);}
 /* #179 (Christian 26 dec: 'als het een windpark is, waarom zie ik dan geen windmolens?'): molenmodellen kwamen alleen uit OSM in de eerste regio; elders stond er alleen een bruine streep. Elk punt dat ENR 5.4 voor een windpark of windmolen noemt, krijgt nu een molen (wiektip = AIP-hoogte, zie obModel), en geen streep meer */
 {const A=[];for(const l of (DATA.obstakels||'').trim().split('\n')){const a=l.split('|');if(!/^wind/.test(a[2]||''))continue;for(const q of a[5].split(';')){const [x,n]=proj(...q.split(',').map(Number)),h=+a[4]*.0003048/1.45,d=A.find(w=>Math.hypot(w[0]-x,w[1]-n)<.02);if(d)d[2]=Math.max(d[2],h);else A.push([x,n,h]);}}
  WTB.list=[...WTB.list.filter(w=>!A.some(q=>Math.hypot(w[0]-q[0],w[1]-q[1])<.2)),...A];}/* de AIP gaat voor: een OSM-molen binnen 200 m is dezelfde molen (Dronten: anders kreeg een hoge de hoogte van zijn lage buur) */
 /* 21 dec (#5): elke windmolen was 4 losse meshes (tot 340 draw calls in beeld). Nu 2 InstancedMeshes voor heel de regio; draaien en meeschalen met de hoogteschaal doet de vertex shader (2 uniforms, geen werk per molen). */
 {const N=WTB.list.length,mast=new THREE.CylinderGeometry(.018,.035,1,5,1,true).translate(0,.5,0),bl=[0,1,2].map(b=>new THREE.BoxGeometry(.03,.45,.015).translate(0,.225,0).rotateZ(b*2*Math.PI/3)),mk=(geo,rot)=>{
   const m=terr(new THREE.MeshBasicMaterial({color:0xf2f3f5})),ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,WTB.u);sh.vertexShader='uniform float uWS;uniform float uWR;\n'+sh.vertexShader.replace('#include <begin_vertex>',`vec3 transformed=position;
${rot?'{float c=cos(uWR),s=sin(uWR);transformed.xy=mat2(c,s,-s,c)*transformed.xy;transformed=vec3((transformed.x+transformed.z)*0.7071,transformed.y+1.0,(transformed.z-transformed.x)*0.7071-0.03);}':''}
transformed.xz*=uWS;/*obz*/`);OBZ.patch(sh,'vec3(instanceMatrix[3].x,0.0,instanceMatrix[3].z)');};m.customProgramCacheKey=()=>'wt'+(rot?1:0);
   const o=new THREE.InstancedMesh(geo,m,N),M=new THREE.Matrix4();WTB.list.forEach(([x,n,h],i)=>{o.setMatrixAt(i,M.makeScale(h,h,h).setPosition(x,0,-n));});o.frustumCulled=false;windGroup.add(o);};
  if(N){mk(mast,false);mk(mergeGeometries(bl),true);}}
 mergeStatic(pwGroup);}
return {pwGroup,windGroup,WTB,OBZ};}
