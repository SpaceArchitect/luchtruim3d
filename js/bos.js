/* Bos, struiken en huizen (#54): de kaart waar bomen en huizen mogen staan (FOREST), het bodemmasker (LCM) en de vier bomenlagen.
   terrTree(groep) meldt nieuwe vlakken aan. maakBos({renderer, scene, camera, controls, toestel, vliegt, relief, schaal}) geeft de lagen en tick() terug; in de scène zetten doet index.html.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus · relief() = reliëf aan · schaal() = hoogteschaal. */
import * as THREE from 'three';
import {TGLSL,LCGLSL,TREE_LOD} from 'app/grondglsl';
import {treeSets,treeCells,coneT,tubeT,houseT,blobT} from 'app/vormen';
import {TERR,TU,LMU,terr,CV_GLSL} from 'app/relief';

/* #20 bomen (Christian 7 dec, 'MSFS 2004'): autogen-bos rond het toestel. Eén vaste InstancedMesh (N×N kegelboompjes op een raster van 70 m) schuift met
   de camera mee; de vertex shader kiest per rastercel een vaste plek (hash, dus bomen 'zwemmen' niet), zoekt in de boskaart of daar bos is (anders grootte 0)
   en zet de boom op het reliëf. De boskaart = de bospolygonen van bovenaf in een render target van 1024² over 12×12 km; die wordt alleen opnieuw getekend
   als je > 2 km verplaatst of er een tegel bij komt (één kleine render, geen nieuwe buffers). Geen werk op de CPU per boom. Hoogte × EXAG zoals al het andere. */
export const FOREST={on:true,dirty:true,N:90,sp:.13,size:18/* #158: 9 km − 3 km verschuiving ≥ bomenveld (5,75 km), anders miste de voorste rand bomen tot de volgende boskaart */,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),
  cam:new THREE.OrthographicCamera(-6,6,6,-6,.1,40),white:new THREE.MeshBasicMaterial({color:0xffffff,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),black:new THREE.MeshBasicMaterial({color:0x000000,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),heath:new THREE.MeshBasicMaterial({color:0x00ff00,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),urb:new THREE.MeshBasicMaterial({color:0x0000ff,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false})};
FOREST.cam.up.set(0,0,-1);FOREST.scene=new THREE.Scene();FOREST.seen=new WeakSet();FOREST.black.userData.k=1;
/* #124 A2 bodemmasker: zelfde mini-scène-aanpak en camera als de boskaart, maar met de echte kleur en de klasse in alfa (k/8: 1 bos, 2 heide, 3 zand, 5 bebouwing, 6 water).
   Het fijne grondraster kleurt zich hiermee (met het detail per klasse); de losse vlakken tekenen daar niets (uLMD). Eén extra kleine render per 3 km (niet in hetzelfde beeld als de boskaart, #198), geen nieuwe buffers. */
export const LCM={c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter})/* nearest: lineair mengt klasse en kleur met leeg → donkere randen */,scene:new THREE.Scene(),seen:new WeakSet(),mats:{},box:null};LMU.uLMT.value=LCM.rt.texture;
export const lcmClass=o=>{for(const m of [].concat(o.material||[]))if(m&&m.userData){const k=m.userData.lcm||([1,2,3,5].includes(m.userData.lc)&&m.depthWrite===false?m.userData.lc:0);if(k)return [k,m];}return [0,null];};
export function lcmAdd(o){if(!o.isMesh||!o.geometry||LCM.seen.has(o))return;const [k,src]=lcmClass(o);if(!k)return;LCM.seen.add(o);o.updateWorldMatrix(true,false);
  const key=k+':'+src.color.getHexString(),mat=LCM.mats[key]||(LCM.mats[key]=new THREE.MeshBasicMaterial({color:src.color,transparent:true,opacity:k/8,blending:THREE.NoBlending,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}));
  const m=new THREE.Mesh(o.geometry,mat);m.matrixAutoUpdate=false;m.matrix.copy(o.matrixWorld);m.matrixWorld.copy(o.matrixWorld);m.renderOrder=k;/* volgorde = klasse (bos < heide < zand < bebouwing < water, zoals in de scène); o.renderOrder is bij maskAdd nog niet gezet */LCM.scene.add(m)/* wat buiten de kaart ligt, slaat three.js over (#198) */;FOREST.dirty=true;}
/* boskaart in een eigen mini-scène: per bos-/heide-/watervlak een tweede Mesh met dezelfde geometrie (geen nieuwe buffer), wit = bos, zwart (erna) = uitgummen.
   Zo loopt een boskaart alleen deze vlakken langs, niet de hele scène (8 dec: d_missions_flown werd te traag op hoog tempo) */
export function maskAdd(o,forest){lcmAdd(o);if(!o.geometry||FOREST.seen.has(o))return;FOREST.seen.add(o);o.updateWorldMatrix(true,false);const hz=!forest&&[].concat(o.material).some(x=>x.userData.lc===2),ub=!forest&&[].concat(o.material).some(x=>x.userData.lc===5);/* #20: heide = groen kanaal (struikjes), bebouwing = blauw (daken) */const m=new THREE.Mesh(o.geometry,forest?FOREST.white:hz?FOREST.heath:ub?FOREST.urb:FOREST.black);
  m.matrixAutoUpdate=false;m.matrix.copy(o.matrixWorld);m.matrixWorld.copy(o.matrixWorld);m.renderOrder=forest?0:hz?2:ub?3:[].concat(o.material).some(x=>x.userData.noTree===2)?4:1;FOREST.scene.add(m);FOREST.dirty=true;}
export const FU={uTC:{value:new THREE.Vector2()},uTN:{value:FOREST.N},uTSp:{value:FOREST.sp},uTSc:{value:new THREE.Vector2(.045,.09)},uFM:{value:FOREST.rt.texture},uFB:{value:new THREE.Vector3(0,0,FOREST.size)},uTL:{value:new THREE.Vector4(0,0,7.4,10.2)}};

export const TREE_NEAR=48,treeGeo=treeCells(treeSets([[...coneT(5,.5,0,1,1,0,.1)],tubeT(5,.3,.52,.08,.55,1,.5).concat(coneT(5,.52,.55,1,1,0,.5)),tubeT(4,.62,.62,0,.5,0,0,.5).concat(coneT(4,.68,.5,1,1,.5))]),FOREST.N);
export const treeGeoN=treeCells(treeSets([[...tubeT(3,.07,.06,0,.2,0),...coneT(8,.5,.14,.62,1,0,.1),...coneT(8,.4,.42,.82,1,.5,.38),...coneT(8,.27,.66,1,1,0,.62)],[...tubeT(3,.06,.05,0,.38,0),...blobT(8)],[...houseT(-.55,-.1,.62,.95),...houseT(.55,.25,.62,.85)]]),TREE_NEAR);
/* #113 (22 dec): derde laag: verre bossen en dorpen van ±4,5 tot 17 km, één vorm per 390 m (staat voor een groepje), uit een eigen grovere boskaart (48 km, zelfde vlakken, alleen als het midden
   > 4 km verschuift). Loopt in elkaar over met de laag ervoor; daarna is het bos alleen nog kleur. */
export const FAR3={N:80,sp:.39,K:3,size:48,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),u:{value:new THREE.Vector3(0,0,48)},w:1.6,h:1.6,far:4};
/* 22 dec (Christian: 'objecten tot aan de horizon tekenen'): vierde laag van 12 tot 45 km, één brede vorm per 1,2 km uit een kaart van 100 km. Eén draw call. */
export const FAR4={N:72,sp:1.17,K:9,size:100,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),u:{value:new THREE.Vector3(0,0,100)},w:4,h:1.35,far:9};
export const treeMk=(near,far3)=>{const m=new THREE.MeshBasicMaterial({side:near?THREE.FrontSide:THREE.DoubleSide});m.userData.terr=1;
 m.onBeforeCompile=sh=>{Object.assign(sh.uniforms,TU,FU,far3?{uTSp:{value:far3.sp},uTN:{value:far3.N},uFM:{value:far3.rt.texture},uFB:far3.u}:{});
  sh.vertexShader=TGLSL+'\n'+LCGLSL.replace(/\nvec3 lcDetail[\s\S]*$/,'')+`\n#define TN ${near?TREE_NEAR:far3?far3.N:FOREST.N}.0\n#define RN ${(TREE_NEAR*.5*.96).toFixed(2)}
attribute vec3 pB,pC,sh,pt;attribute vec2 aCell;uniform vec4 uTL;uniform vec2 uTC;uniform float uTN;uniform float uTSp;uniform vec2 uTSc;uniform sampler2D uFM;uniform vec3 uFB;varying vec3 vTr;\n`+TREE_LOD+
   sh.vertexShader.replace('#include <project_vertex>',`vec2 base=floor(uTC/uTSp)-floor(TN*0.5);vec2 cell=base+mod(aCell-mod(base,TN)+TN,TN);${far3?'cell=pick(cell);'.repeat(far3.K===9?2:1):''}
float h1=lcH(cell),h2=lcH(cell+17.31),h3=lcH(cell+3.17);vec2 pn=(cell+0.5+vec2(h1-0.5,h2-0.5)*0.85)*${FOREST.sp};float dc=length(pn-uTC),rn=RN*uTSp;float s=${!far3?'sF(pn)':far3===FAR3?'(1.0-sF(pn))*sX(pn)':'(1.0-sX(pn))*sH(pn)'};
vec2 muv=(pn-uFB.xy)/uFB.z;vec3 mk=(muv.x>0.0&&muv.x<1.0&&muv.y>0.0&&muv.y<1.0)?texture(uFM,muv).rgb:vec3(0.0);float m=max(max(mk.r,mk.g),mk.b);
if(m<0.5||s<0.004${near?'||dc>=rn':far3?'':'||dc<rn'}){gl_Position=vec4(2.0,2.0,2.0,1.0);vTr=vec3(0.0);return;}
float hz=step(0.5,mk.g)*step(mk.r,0.5),ub=step(0.5,mk.b)*step(mk.r,0.5)*step(mk.g,0.5),dec=step(0.55,lcH(cell+9.7))*(1.0-hz)*(1.0-ub),con=(1.0-dec)*(1.0-hz)*(1.0-ub),sm=1.0;{float q=lcH(cell+41.3)+0.12*step(0.6,lcH(floor(cell/7.0)+1.9));if(hz>0.5&&q>0.95){hz=0.0;sm=0.6;if(h2>0.45)dec=1.0;else con=1.0;}}float lo=dec+hz;/* #110: hier en daar een berk of jeneverbes op de heide, liefst in groepjes *//* #20: ±45% loofbomen */
vec3 P=position*con+pB*lo+pC*ub;float shd=dot(sh,vec3(con,lo,ub)),part=dot(pt,vec3(con,lo,ub));
float an=ub>0.5?floor(lcH(floor(cell/5.0)+2.7)*4.0)*0.7854+(h3-0.5)*0.12:h2*6.2832;/* huizen in een buurt staan evenwijdig */P.xz=mat2(cos(an),sin(an),-sin(an),cos(an))*P.xz;
vec3 sc=vec3(0.75+0.5*h3,0.7+0.6*h1,0.75+0.5*h3)*con+vec3(1.2+0.6*h3,0.55+0.3*h1,1.2+0.6*h3)*dec+vec3(0.75+0.35*h3,0.17+0.08*h1,0.75+0.35*h3)*hz/* lage struikjes in elke heidecel (Christian 8 dec) */+vec3(0.72+0.35*h3,0.2+0.16*h1,0.72+0.35*h3)*ub;
vec3 tp=vec3(pn.x,terrH(vec2(pn.x,-pn.y)),-pn.y)+P*vec3(uTSc.x,uTSc.y,uTSc.x)*sc*s*sm${far3?`*vec3(${far3.w.toFixed(1)},${far3.h.toFixed(1)},${far3.w.toFixed(1)})`:''};
float hv=lcH(cell+31.7);vec3 cf=mix(vec3(0.11,0.24,0.14),vec3(0.17,0.31,0.16),hv)*con+mix(vec3(0.24,0.36,0.13),vec3(0.33,0.42,0.16),hv)*dec+mix(vec3(0.42,0.31,0.36),vec3(0.55,0.47,0.36),hv)*hz+(hv>0.45?vec3(0.6,0.35,0.28):vec3(0.45,0.46,0.5))*ub;
vec3 cs=vec3(0.36,0.28,0.21)*(1.0-ub)+(h2>0.4?vec3(0.78,0.62,0.52):vec3(0.9,0.87,0.8))*ub;vTr=mix(cs,cf,part)*shd*(0.92+0.16*h3);
vec4 mvPosition=viewMatrix*vec4(tp,1.0);${CV_GLSL}gl_Position=projectionMatrix*mvPosition;`);
  sh.fragmentShader='varying vec3 vTr;\n'+sh.fragmentShader.replace('#include <opaque_fragment>','outgoingLight=vTr;\n#include <opaque_fragment>');};
 m.customProgramCacheKey=()=>'trees'+(near?'N':far3?'X'+far3.N:'F');return m;};
/* alles in een groep volgt het reliëf en komt op de boskaart en in het bodemmasker */
export function terrTree(root){if(!TERR||!root)return;root.traverse(o=>{if(!(o.isMesh||o.isLine))return;if(o.isMesh)lcmAdd(o);if(o.isMesh&&[].concat(o.material).some(m=>m.userData.noTree))maskAdd(o,false);for(const m of [].concat(o.material))terr(m,!o.isLine);});}

export function maakBos({renderer,scene,camera,controls,toestel,vliegt,relief,schaal}){
const treeMat=treeMk(false),treesN=new THREE.Mesh(treeGeoN,treeMk(true));treesN.frustumCulled=false;treesN.name='treesN';
const farMesh=(F,nm)=>{const m=new THREE.Mesh(treeCells(treeSets([[...coneT(4,.5,0,1,1,0,.1)],tubeT(4,.3,.52,.08,.55,1,.5).concat(coneT(4,.52,.55,1,1,0,.5)),tubeT(4,.62,.62,0,.5,0,0,.5).concat(coneT(4,.68,.5,1,1,.5))]),F.N),treeMk(false,F));m.frustumCulled=false;m.name=nm;return m;};
const treesX=farMesh(FAR3,'treesX'),treesH=farMesh(FAR4,'treesH');
const trees=new THREE.Mesh(treeGeo,treeMat);trees.frustumCulled=false;trees.name='trees';
/* één kaart: scène sc van bovenaf, vierkant van 2h km rond c, in render target rt */
const CC=new THREE.Color();function kaart(rt,sc,c,h,alfa){const oc=FOREST.cam;oc.left=-h;oc.right=h;oc.top=h;oc.bottom=-h;oc.updateProjectionMatrix();oc.position.set(c[0],20,-c[1]);oc.lookAt(c[0],0,-c[1]);oc.updateMatrixWorld();
  const rt0=renderer.getRenderTarget(),ca=renderer.getClearAlpha();renderer.getClearColor(CC);renderer.setRenderTarget(rt);renderer.setClearColor(0x000000,alfa);renderer.render(sc,oc);renderer.setRenderTarget(rt0);renderer.setClearColor(CC,ca);}
/* #198: elke kaart heeft zijn eigen midden en is aan de beurt als hij te ver verschoven is of als er een tegel bij kwam (oud). Eén kaart per beeld: samen kostten ze bijna evenveel als het hele scherm, en dat gaf om de paar kilometer een hapering. */
const verKaart=F=>c=>{F.c.set(c[0],c[1]);F.u.value.set(c[0]-F.size/2,c[1]-F.size/2,F.size);kaart(F.rt,FOREST.scene,c,F.size/2,1);};
const bosKaart=(c,h=FOREST.size/2)=>{FOREST.c.set(c[0],c[1]);FU.uFB.value.set(c[0]-h,c[1]-h,2*h);kaart(FOREST.rt,FOREST.scene,c,h,1);};
const bodem=(c,h=FOREST.size/2,al)=>{LCM.c.set(c[0],c[1]);kaart(LCM.rt,LCM.scene,c,h,0);LCM.box=al?null:[c[0]-h,c[1]-h,2*h];LMU.uLMB.value.set(c[0]-h,c[1]-h,al?-1:2*h);};
const RIJ=[{F:FOREST,ver:3,doe:bosKaart},{F:LCM,ver:3,doe:bodem},{F:FAR3,ver:FAR3.far,doe:verKaart(FAR3)},{F:FAR4,ver:FAR4.far,doe:verKaart(FAR4),vlucht:true}];
function tick(force){const PLANE=toestel();if(!TERR){trees.visible=treesN.visible=treesX.visible=treesH.visible=false;return;}const fly=vliegt();let c;if(fly){/* 22 dec (Christian: 'bomen blokkerig'): het midden lag 2 km vóór het toestel, terwijl de camera er ±6 km achter hangt; onderin beeld stonden daardoor de grove verre bomen. Nu 4,8 km vóór de camera. */
    const dx=PLANE.x-camera.position.x,dn=PLANE.n+camera.position.z,D=Math.hypot(dx,dn),far=D>25||D<.01,q=far?0:Math.min(4.8,D+2)/D;c=far?[PLANE.x,PLANE.n]:[camera.position.x+dx*q,-camera.position.z+dn*q];}else c=[controls.target.x,-controls.target.z];/* vliegend: veld vóór het toestel, daar kijk je */
  const near=fly||camera.position.distanceTo(controls.target)<22;trees.visible=treesN.visible=treesX.visible=FOREST.on&&relief()&&near;treesH.visible=trees.visible&&fly;if(!trees.visible&&!force)return;
  FU.uTC.value.set(c[0],c[1]);{const l=fly&&Math.hypot(PLANE.x-camera.position.x,PLANE.n+camera.position.z)<=25;if(l)FU.uTL.value.set(camera.position.x,-camera.position.z,7.4,10.2);else FU.uTL.value.set(c[0],c[1],3.8,5.7);}FU.uTSc.value.set(.045,.015*schaal());
  if(FOREST.dirty){FOREST.dirty=false;for(const k of RIJ)k.oud=true;}
  /* onder het laadscherm (force) eerst één keer alles wat geladen is tekenen (±400 km): dan bestaan de GPU-objecten (VAO) van elke bos-/heidetegel al en
     maakt een latere boskaart tijdens het vliegen niets nieuws (d_no_new_gpu); daarna meteen alle kaarten voor deze plek */
  if(force){scene.traverse(o=>{if(o.isMesh)lcmAdd(o);});/* #124 A2: ook vlakken die niet via terrTree/maskAdd kwamen (regio) in het bodemmasker; eenmalig onder het laadscherm */FOREST.dirty=false;for(const k of RIJ)k.oud=true;bosKaart(c,400);bodem(c,400,true);}
  for(const k of RIJ){if(k.vlucht&&!fly)continue;if(!k.oud&&Math.hypot(c[0]-k.F.c.x,c[1]-k.F.c.y)<=k.ver)continue;k.oud=false;k.doe(c);if(!force)break;}}
return {trees,treesN,treesX,treesH,tick};}
