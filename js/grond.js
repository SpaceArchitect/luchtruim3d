/* De grond (#54): het grote vlak, het grove raster over de hele kaart en het fijne raster dat met je meeschuift.
   maakGrond({controls, toestel, vliegt, relief, bol}) geeft de drie vlakken, FG en tick() (elk frame) terug; in de scène zetten doet index.html.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus · relief() = reliëf aan · bol = met de bolling van de aarde. */
import * as THREE from 'three';
import {gx0,gn0,gx1,gn1} from 'app/geo';
import {LCGLSL,LUCHT,WTGLSL} from 'app/grondglsl';
import {TERR,TU,LMU,terr} from 'app/relief';
import {LCM,FU} from 'app/bos';

export function maakGrond({controls,toestel,vliegt,relief,bol}){
const ground=new THREE.Mesh(new THREE.PlaneGeometry(600,600,bol?150:1,bol?150:1),new THREE.MeshBasicMaterial({color:0xc9d8b0}));
ground.rotation.x=-Math.PI/2;ground.position.y=-0.2;ground.renderOrder=-3;
const region=new THREE.Mesh(new THREE.PlaneGeometry(gx1-gx0,gn1-gn0,TERR?Math.round((gx1-gx0)/1.6):1,TERR?Math.round((gn1-gn0)/1.6):1),terr(new THREE.MeshBasicMaterial({color:0xd6e3c0}),true,4));
region.rotation.x=-Math.PI/2;region.position.set((gx0+gx1)/2,0,-(gn0+gn1)/2);region.renderOrder=-2;
/* #124 A1 (keuze A, Christian 19 dec; docs/ONTWERP-124.md): meeschuivend fijn grondraster. 16×16 km in cellen van 125 m (reliëf is 250 m) rond het toestel/kaartmidden,
   vastgeklikt op de celmaat (geen 'zwemmende' hoekpunten). Verschuiven = alleen positie + één uniform: geen nieuw GPU-werk tijdens het vliegen (d_no_new_gpu).
   Het grove raster (1,6 km) tekent binnen dit vierkant niets, anders liggen zijn koorden in dalen óver het fijne raster. Zelfde kleur/detail (lc 4) als het grove. */
const FG={S:16,N:128,u:{value:new THREE.Vector3(0,0,-1)}};FG.cell=FG.S/FG.N;
const fineGround=new THREE.Mesh(new THREE.PlaneGeometry(FG.S,FG.S,FG.N,FG.N),terr(new THREE.MeshBasicMaterial({color:0xd6e3c0}),true,4));
fineGround.rotation.x=-Math.PI/2;fineGround.renderOrder=-2;fineGround.frustumCulled=false;fineGround.visible=!!TERR;
if(TERR){const m=fineGround.material,ob=m.onBeforeCompile;/* #124 A2: kleur en detail uit het bodemmasker (lcDetail met de klasse als getal i.p.v. #define) */
  const K=LCGLSL.replace(/^[\s\S]*?\nvec3 lcDetail\(vec3 c,vec2 xz,float d\)\{/,'vec3 lcDetailK(vec3 c,vec2 xz,float d,int k){').replace(/#if LC==(\d)/,'if(k==$1){').replace(/#elif LC==(\d)/g,'}else if(k==$1){').replace(/#endif/,'}');
  m.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,LMU);sh.uniforms.uFG=FG.u;sh.fragmentShader=sh.fragmentShader.replace('varying vec2 vTW;','varying vec2 vTW;\nuniform vec3 uFG;uniform vec3 uLMB;uniform sampler2D uLMT;\n'+(LUCHT?WTGLSL+'\n':'')+K).replace('void main() {','void main() {\nif(uFG.z>0.0&&(abs(vTW.x-uFG.x)>=uFG.z||abs(vTW.y-uFG.y)>=uFG.z))discard;')
    .replace('outgoingLight=lcDetail(outgoingLight,vTW,1.0/gl_FragCoord.w);','{vec2 muv=(vec2(vTW.x,-vTW.y)-uLMB.xy)/uLMB.z;vec4 mk=(uLMB.z>0.0&&muv.x>0.0&&muv.x<1.0&&muv.y>0.0&&muv.y<1.0)?texture(uLMT,fract(vec2(vTW.x,-vTW.y)/uLMB.z)):vec4(0.0);int k=int(mk.a*8.0+0.5);\n'+
      'if(k>0&&k!=6)outgoingLight=lcDetailK(mk.rgb,vTW,1.0/gl_FragCoord.w,k);else if(k==6)outgoingLight='+(LUCHT?'waterK(vTW,1.0/gl_FragCoord.w,0.62)':'mk.rgb')+';else outgoingLight=lcDetail(outgoingLight,vTW,1.0/gl_FragCoord.w);}');};
  m.customProgramCacheKey=()=>'terr1lc4fgm';m.needsUpdate=true;}
if(TERR){const m=region.material,ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);sh.uniforms.uFG=FG.u;sh.fragmentShader='uniform vec3 uFG;\n'+sh.fragmentShader.replace('void main() {','void main() {\nif(uFG.z>0.0&&abs(vTW.x-uFG.x)<uFG.z&&abs(vTW.y-uFG.y)<uFG.z)discard;');};
  m.customProgramCacheKey=()=>'terr1lc4fg';m.needsUpdate=true;}
/* #124 (Christian 20 dec: bomen zweven): de grond lag 0,1 eenheid (17 m) lager tegen z-fighting, dus alles op terrH zweefde. Nu ligt hij op het maaiveld en schuift alleen zijn
   DIEPTE naar achteren: precies de diepte die een vlak 0,1 lager op die pixel had (afstand × (h+0,1)/h, h = camera boven de grond). Banen, spoor en koorden winnen dus nog steeds. */
if(TERR)for(const g of [region,fineGround]){const m=g.material,ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);sh.vertexShader=sh.vertexShader.replace('#include <logdepthbuf_vertex>',`#include <logdepthbuf_vertex>
#if defined(USE_LOGDEPTHBUF)&&defined(USE_LOGDEPTHBUF_EXT)
vFragDepth=1.0+gl_Position.w*(1.0+0.1/max(cameraPosition.y-tw4.y,0.1));
#else
gl_Position.z=-projectionMatrix[2][2]*gl_Position.w+projectionMatrix[3][2]/(1.0+0.1/max(cameraPosition.y-tw4.y,0.1));
#endif`);};m.needsUpdate=true;}
function tick(){if(!TERR)return;const PLANE=toestel();const on=relief()&&!!TU.uTS.value;fineGround.visible=on;if(!on){FG.u.value.z=-1;LMU.uLMD.value.set(0,0,-1,-1);return;}
  const c=vliegt()?[PLANE.x,PLANE.n]:[controls.target.x,-controls.target.z],k=FG.cell*8,R=FG.S/2-FG.cell-k/2;/* per 1 km verspringen: ruim binnen de rand */
  const x=Math.round(c[0]/k)*k,n=Math.round(c[1]/k)*k;fineGround.position.x=x;fineGround.position.z=-n;/* 1 jan (Chris: 'je ziet de nieuwe vlakken verschijnen'): raster en masker verspringen per kilometer, en daarmee versprong op 8 km een hele strook bosranden tegelijk. De grens ligt nu vast om het toestel (R), ruim binnen wat raster en masker altijd dekken, en schuift dus elk beeld een klein stukje op. Vangnet: d_geen_sprong */FG.u.value.set(c[0],-c[1],R);
  /* #124 A2: losse bodemvlakken tekenen niets waar fijn raster én masker liggen (doorsnede, 1 cel marge) */const b=LCM.box,D=LMU.uLMD.value;
  if(!b){D.set(0,0,-1,-1);return;}/* het masker ligt om de bomen (uTC), vliegend ruim een km achter het toestel; Q = wat het daar altijd dekt, ook vlak voor een nieuwe strook */const m=FU.uTC.value,Q=b[2]/2-b[2]/16*.8,x0=Math.max(c[0]-R,m.x-Q,b[0]+.05),n0=Math.max(c[1]-R,m.y-Q,b[1]+.05),x1=Math.min(c[0]+R,m.x+Q,b[0]+b[2]-.05),n1=Math.min(c[1]+R,m.y+Q,b[1]+b[2]-.05);if(x1>x0&&n1>n0)D.set(x0,n0,x1,n1);else D.set(0,0,-1,-1);}
return {ground,region,fineGround,FG,tick};}
