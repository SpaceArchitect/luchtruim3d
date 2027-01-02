/* Bos, struiken en huizen (#54): de kaart waar bomen en huizen mogen staan (FOREST), het bodemmasker (LCM) en de vier bomenlagen.
   terrTree(groep) meldt nieuwe vlakken aan. maakBos({renderer, scene, camera, controls, toestel, vliegt, relief, schaal}) geeft de lagen en tick() terug; in de scène zetten doet index.html.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus · relief() = reliëf aan · schaal() = hoogteschaal. */
import * as THREE from 'three';
import {TGLSL,LCGLSL,TREE_LOD} from 'app/grondglsl';
import {treeSets,treeCells,coneT,tubeT,houseT,blobT,perVak} from 'app/vormen';
import {TERR,TU,LMU,terr,terrMax,CV,CV_GLSL} from 'app/relief';

/* #20 bomen (Christian 7 dec, 'MSFS 2004'): autogen-bos rond het toestel. Eén vaste InstancedMesh (N×N kegelboompjes op een raster van 70 m) schuift met
   de camera mee; de vertex shader kiest per rastercel een vaste plek (hash, dus bomen 'zwemmen' niet), zoekt in de boskaart of daar bos is (anders grootte 0)
   en zet de boom op het reliëf. De boskaart = de bospolygonen van bovenaf in een render target van 1024² over 18×18 km; die schuift in stroken mee
   (zie maakBos, #198; geen nieuwe buffers). Geen werk op de CPU per boom. Hoogte × EXAG zoals al het andere. */
export const FOREST={on:true,heel:false/* true = niets overslaan: de meetstand (?fps=lab) en de test vergelijken daarmee */,dirty:true,N:90,sp:.13,size:18/* #158: halve kaart (9 km) − verschuiving ≥ bomenveld (5,75 km), anders miste de voorste rand bomen */,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),
  cam:new THREE.OrthographicCamera(-6,6,6,-6,.1,40),white:new THREE.MeshBasicMaterial({color:0xffffff,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),black:new THREE.MeshBasicMaterial({color:0x000000,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),heath:new THREE.MeshBasicMaterial({color:0x00ff00,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}),urb:new THREE.MeshBasicMaterial({color:0x0000ff,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false})};
FOREST.cam.up.set(0,0,-1);FOREST.scene=new THREE.Scene();FOREST.scene.matrixWorldAutoUpdate=false;FOREST.seen=new WeakSet();FOREST.black.userData.k=1;
/* #124 A2 bodemmasker: zelfde mini-scène-aanpak en camera als de boskaart, maar met de echte kleur en de klasse in alfa (k/8: 1 bos, 2 heide, 3 zand, 5 bebouwing, 6 water, 7 kassen).
   Het fijne grondraster kleurt zich hiermee (met het detail per klasse); de losse vlakken tekenen daar niets (uLMD). Schuift in stroken mee, nooit in hetzelfde beeld als de boskaart (#198); geen nieuwe buffers. */
export const LCM={c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter})/* nearest: lineair mengt klasse en kleur met leeg → donkere randen */,scene:new THREE.Scene(),seen:new WeakSet(),mats:{},box:null};LMU.uLMT.value=LCM.rt.texture;LCM.scene.matrixWorldAutoUpdate=false;LCM.size=FOREST.size;
export const lcmClass=o=>{for(const m of [].concat(o.material||[]))if(m&&m.userData){const k=m.userData.lcm||([1,2,3,5,7].includes(m.userData.lc)&&m.depthWrite===false?m.userData.lc:0);if(k)return [k,m];}return [0,null];};
export function lcmAdd(o){if(!o.isMesh||!o.geometry||LCM.seen.has(o))return;const [k,src]=lcmClass(o);if(!k)return;LCM.seen.add(o);o.updateWorldMatrix(true,false);
  const key=k+':'+src.color.getHexString()+(src.vertexColors?'v':''),mat=LCM.mats[key]||(LCM.mats[key]=new THREE.MeshBasicMaterial({color:src.color,vertexColors:!!src.vertexColors/* kassen: de richting van het dak zit in de kleur */,transparent:true,opacity:k/8,blending:THREE.NoBlending,forceSinglePass:true/* anders tekent three.js elk vlak twee keer (achter- en voorkant) */,fog:false,side:THREE.DoubleSide,depthTest:false,depthWrite:false}));
  zetIn(LCM.scene,o,mat,k);/* volgorde = klasse (bos < heide < zand < bebouwing < water, zoals in de scène); o.renderOrder is bij maskAdd nog niet gezet */}
/* boskaart in een eigen mini-scène: per bos-/heide-/watervlak een tweede Mesh met dezelfde geometrie (geen nieuwe buffer), wit = bos, zwart (erna) = uitgummen.
   Zo loopt een boskaart alleen deze vlakken langs, niet de hele scène (8 dec: d_missions_flown werd te traag op hoog tempo) */
export function maskAdd(o,forest){lcmAdd(o);if(!o.geometry||FOREST.seen.has(o))return;FOREST.seen.add(o);o.updateWorldMatrix(true,false);const hz=!forest&&[].concat(o.material).some(x=>x.userData.lc===2),ub=!forest&&[].concat(o.material).some(x=>x.userData.lc===5);/* #20: heide = groen kanaal (struikjes), bebouwing = blauw (daken) */zetIn(FOREST.scene,o,forest?FOREST.white:hz?FOREST.heath:ub?FOREST.urb:FOREST.black,forest?0:hz?2:ub?3:[].concat(o.material).some(x=>x.userData.noTree===2)?4:1);}
/* #198: één vlak in een kaartscène, in vakken (perVak) die three.js overslaat als ze buiten het getekende stuk liggen. De vakken delen de geometrie van het vlak zelf (elk zet even zijn eigen tekenbereik): een eigen geometrie per vak gaf pas bij de eerste strook een nieuw GPU-object, dus tijdens het vliegen (d_route_briefing). NIEUW = waar er iets bij kwam: alleen daar gaat de kaart opnieuw */
export const NIEUW=[];
function zetIn(sc,o,mat,order){const g=perVak(o.geometry),box=new THREE.Box3();for(const v of g.userData.vak||[null]){
    const m=new THREE.Mesh(g,mat);if(v){m.boundingSphere=v[2].getBoundingSphere(new THREE.Sphere());m.onBeforeRender=()=>g.setDrawRange(v[0],v[1]);m.onAfterRender=()=>g.setDrawRange(0,Infinity);}
    m.matrixAutoUpdate=false;m.matrix.copy(o.matrixWorld);m.matrixWorld.copy(o.matrixWorld);m.renderOrder=order;sc.add(m);}
  if(!g.boundingBox)g.computeBoundingBox();box.copy(g.boundingBox).applyMatrix4(o.matrixWorld);if(!box.isEmpty())NIEUW.push([sc,box.min.x,-box.max.z,box.max.x,-box.min.z,g,mat]);}
export const FU={uTC:{value:new THREE.Vector2()},uTN:{value:FOREST.N},uTSp:{value:FOREST.sp},uTSc:{value:new THREE.Vector2(.045,.09)},uFM:{value:FOREST.rt.texture},uFB:{value:new THREE.Vector3(0,0,FOREST.size)},uTL:{value:new THREE.Vector4(0,0,7.4,10.2)}};

export const TREE_NEAR=48,treeGeo=treeCells(treeSets([[...coneT(5,.5,0,1,1,0,.1)],tubeT(5,.3,.52,.08,.55,1,.5).concat(coneT(5,.52,.55,1,1,0,.5)),tubeT(4,.62,.62,0,.5,0,0,.5).concat(coneT(4,.68,.5,1,1,.5))]),FOREST.N,9);
export const treeGeoN=treeCells(treeSets([[...tubeT(3,.07,.06,0,.2,0),...coneT(8,.5,.14,.62,1,0,.1),...coneT(8,.4,.42,.82,1,.5,.38),...coneT(8,.27,.66,1,1,0,.62)],[...tubeT(3,.06,.05,0,.38,0),...blobT(8)],[...houseT(-.39,-.06,.4,1.05),...houseT(.39,.08,.4,1),...houseT(-.39,1.05,.4,.8),...houseT(.39,-1.06,.4,.85)]/* rijtjes met de straat ertussen; de laatste twee alleen als de straat daar rechtdoor gaat */]),TREE_NEAR,8);
/* #113 (22 dec): derde laag: verre bossen en dorpen van ±4,5 tot 17 km, één vorm per 390 m (staat voor een groepje), uit een eigen grovere boskaart (48 km, zelfde vlakken). Loopt in elkaar over met de laag ervoor; daarna is het bos alleen nog kleur. */
export const FAR3={N:80,B:10,sp:.39,K:3,size:48,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),u:{value:new THREE.Vector3(0,0,48)},w:1.6,h:1.6};
/* 22 dec (Christian: 'objecten tot aan de horizon tekenen'): vierde laag van 12 tot 45 km, één brede vorm per 1,2 km uit een kaart van 100 km. Eén draw call. */
export const FAR4={N:72,B:9,sp:1.17,K:9,size:100,c:new THREE.Vector2(1e9,1e9),rt:new THREE.WebGLRenderTarget(1024,1024,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),u:{value:new THREE.Vector3(0,0,100)},w:4,h:1.35};
export const treeMk=(near,far3)=>{const m=new THREE.MeshBasicMaterial({side:near?THREE.FrontSide:THREE.DoubleSide});m.userData.terr=1;m.userData.uBl={value:[...Array(25)].map(()=>new THREE.Vector4())};
 m.onBeforeCompile=sh=>{Object.assign(sh.uniforms,TU,FU,{uBl:m.userData.uBl},far3?{uTSp:{value:far3.sp},uTN:{value:far3.N},uFM:{value:far3.rt.texture},uFB:far3.u}:{});
  sh.vertexShader=TGLSL+'\n'+LCGLSL.replace(/\nvec3 lcDetail[\s\S]*$/,'')+`\n#define TN ${near?TREE_NEAR:far3?far3.N:FOREST.N}.0
#define TB ${near?8:far3?far3.B:9}.0\n#define RN ${(TREE_NEAR*.5*.96).toFixed(2)}
attribute vec3 pB,pC,sh,pt;attribute vec2 aCell;uniform vec4 uTL;uniform vec2 uTC;uniform float uTN;uniform float uTSp;uniform vec2 uTSc;uniform sampler2D uFM;uniform vec3 uFB;uniform vec4 uBl[25];varying vec3 vTr;\n`+TREE_LOD+
   sh.vertexShader.replace('#include <project_vertex>',`vec2 base=floor(uTC/uTSp)-floor(TN*0.5);int bs=int(aCell.x+0.5);float bn=uBl[bs>>2][bs&3];vec2 cell=base+TB*vec2(mod(bn,TN/TB),floor(bn/(TN/TB)+0.001))+vec2(mod(aCell.y,TB),floor(aCell.y/TB+0.001));${far3?'cell=pick(cell);'.repeat(far3.K===9?2:1):''}
float h1=lcH(cell),h2=lcH(cell+17.31),h3=lcH(cell+3.17);vec2 pn=(cell+0.5+vec2(h1-0.5,h2-0.5)*0.85)*${FOREST.sp};float dc=length(pn-uTC),rn=RN*uTSp;float s=${!far3?'sF(pn)':far3===FAR3?'(1.0-sF(pn))*sX(pn)':'(1.0-sX(pn))*sH(pn)'};
vec2 muv=(pn-uFB.xy)/uFB.z;vec3 mk=(muv.x>0.0&&muv.x<1.0&&muv.y>0.0&&muv.y<1.0)?texture(uFM,fract(pn/uFB.z)).rgb:vec3(0.0);float m=max(max(mk.r,mk.g),mk.b);
if(m<0.5||s<0.004${near?'||dc>=rn':far3?'':'||dc<rn'}){gl_Position=vec4(2.0,2.0,2.0,1.0);vTr=vec3(0.0);return;}
float wk=0.0,an=h2*6.2832,op=1.0;if(mk.b>=0.5&&mk.r<0.5&&mk.g<0.5){/* #107: huizen in rijtjes aan weerszijden van de echte straat (js/straten.js): loop naar de straat toe (de afstandskaart is daar het hoogst) en draai mee. Weg als er binnen 38 m geen straat is */
  wk=wijk(pn);an=-wk*3.1;vec2 st=straat(pn);op=smoothstep(0.0,0.2,abs(st.y-0.5));if(st.y>0.5){if(st.x>0.7){pn+=vec2(0.017,0.011);st=straat(pn);}
    vec2 g=vec2(straat(pn+vec2(0.005,0.0)).x-straat(pn-vec2(0.005,0.0)).x,straat(pn+vec2(0.0,0.005)).x-straat(pn-vec2(0.0,0.005)).x);float gl=length(g);g/=max(gl,1e-4);pn+=g*(1.0-st.x)*0.04;an=atan(g.y,g.x);an=-an;
    if(st.x<0.05||gl<0.08||straat(pn).x<0.8){gl_Position=vec4(2.0,2.0,2.0,1.0);vTr=vec3(0.0);return;}}
  {float v=abs(pC.z)>0.6?-sign(pC.z)*0.05:0.0;vec2 lg=vec2(sin(an),cos(an)),b=pn+lg*v+vec2(cos(an),-sin(an))*sign(pC.x)*0.0175;/* per huizenblok: weg als het verlengde van de rij niet meer langs de straat ligt, of als een uiteinde op een zijstraat staat */
   if(st.y<=0.5?v!=0.0:(v!=0.0&&straat(pn+lg*v).x<0.85)||max(straat(b+lg*0.017).x,straat(b-lg*0.017).x)>0.72)op=0.0;}
  if(texture(uFM,fract(pn/uFB.z)).b<0.5){gl_Position=vec4(2.0,2.0,2.0,1.0);vTr=vec3(0.0);return;}}
float hz=step(0.5,mk.g)*step(mk.r,0.5),ub=step(0.5,mk.b)*step(mk.r,0.5)*step(mk.g,0.5),dec=step(0.55,lcH(cell+9.7))*(1.0-hz)*(1.0-ub),con=(1.0-dec)*(1.0-hz)*(1.0-ub),sm=op;{float q=lcH(cell+41.3)+0.12*step(0.6,lcH(floor(cell/7.0)+1.9));if(hz>0.5&&q>0.95){hz=0.0;sm=0.6;if(h2>0.45)dec=1.0;else con=1.0;}}float lo=dec+hz;/* #110: hier en daar een berk of jeneverbes op de heide, liefst in groepjes *//* #20: ±45% loofbomen */
vec3 P=position*con+pB*lo+pC*ub;float shd=dot(sh,vec3(con,lo,ub)),part=dot(pt,vec3(con,lo,ub));
P.xz=mat2(cos(an),sin(an),-sin(an),cos(an))*P.xz;
vec3 sc=vec3(0.75+0.5*h3,0.7+0.6*h1,0.75+0.5*h3)*con+vec3(1.2+0.6*h3,0.55+0.3*h1,1.2+0.6*h3)*dec+vec3(0.75+0.35*h3,0.17+0.08*h1,0.75+0.35*h3)*hz/* lage struikjes in elke heidecel (Christian 8 dec) */+vec3(0.86+0.08*h3,0.2+0.12*h1,0.8+0.5*h3)*ub;
vec3 tp=vec3(pn.x,terrH(vec2(pn.x,-pn.y)),-pn.y)+P*vec3(uTSc.x,uTSc.y,uTSc.x)*sc*s*sm${far3?`*vec3(${far3.w.toFixed(1)},${far3.h.toFixed(1)},${far3.w.toFixed(1)})`:''};
float hv=lcH(cell+31.7);vec3 cf=mix(vec3(0.11,0.24,0.14),vec3(0.17,0.31,0.16),hv)*con+mix(vec3(0.24,0.36,0.13),vec3(0.33,0.42,0.16),hv)*dec+mix(vec3(0.42,0.31,0.36),vec3(0.55,0.47,0.36),hv)*hz+(wk<0.55?vec3(0.6,0.35,0.28):vec3(0.45,0.46,0.5))*(0.9+0.2*hv)*ub;
vec3 cs=vec3(0.36,0.28,0.21)*(1.0-ub)+(h2>0.4?vec3(0.78,0.62,0.52):vec3(0.9,0.87,0.8))*ub;vTr=mix(cs,cf,part)*shd*(0.92+0.16*h3);
vec4 mvPosition=viewMatrix*vec4(tp,1.0);${CV_GLSL}gl_Position=projectionMatrix*mvPosition;`);
  sh.fragmentShader='varying vec3 vTr;\n'+sh.fragmentShader.replace('#include <opaque_fragment>','outgoingLight=vTr;\n#include <opaque_fragment>');};
 m.customProgramCacheKey=()=>'trees'+(near?'N':far3?'X'+far3.N:'F');return m;};
/* alles in een groep volgt het reliëf en komt op de boskaart en in het bodemmasker */
export function terrTree(root){if(!TERR||!root)return;root.traverse(o=>{if(!(o.isMesh||o.isLine))return;if(o.isMesh)lcmAdd(o);if(o.isMesh&&[].concat(o.material).some(m=>m.userData.noTree))maskAdd(o,false);for(const m of [].concat(o.material))terr(m,!o.isLine);});}

export function maakBos({renderer,scene,camera,controls,toestel,vliegt,relief,schaal}){
const treeMat=treeMk(false),treesN=new THREE.Mesh(treeGeoN,treeMk(true));treesN.frustumCulled=false;treesN.name='treesN';
const farMesh=(F,nm)=>{const m=new THREE.Mesh(treeCells(treeSets([[...coneT(4,.5,0,1,1,0,.1)],tubeT(4,.3,.52,.08,.55,1,.5).concat(coneT(4,.52,.55,1,1,0,.5)),tubeT(4,.62,.62,0,.5,0,0,.5).concat(coneT(4,.68,.5,1,1,.5))]),F.N,F.B),treeMk(false,F));m.frustumCulled=false;m.name=nm;return m;};
const treesX=farMesh(FAR3,'treesX'),treesH=farMesh(FAR4,'treesH');
const trees=new THREE.Mesh(treeGeo,treeMat);trees.frustumCulled=false;trees.name='trees';
/* #198 kaarten in stroken. Een kaart is een vierkant van 16×16 stappen (64 beeldpunten per stap) dat 'rondloopt': plek p staat altijd op fract(p/maat), dus wat blijft liggen, hoeft niet opnieuw.
   Schuif je een stap op, dan komt er één strook bij over de oudste strook heen. Vroeger werd om de 3 km de hele kaart in één beeld getekend, en dat gaf een hapering.
   F.i, F.j = linksonder in stappen; F.oud = bit per kolom die opnieuw moet (er kwam een tegel bij). Hooguit één kaart per beeld. Vangnet: d_kaart_per_beeld. */
const ST=16,PX=1024/ST,CC=new THREE.Color(),md=(a,b)=>((a%b)+b)%b;
function stuk(F,i,j,w,h){const s=F.size/ST,oc=FOREST.cam,rt=F.rt,x=(i+w/2)*s,n=(j+h/2)*s;oc.left=-w*s/2;oc.right=w*s/2;oc.top=h*s/2;oc.bottom=-h*s/2;oc.updateProjectionMatrix();oc.position.set(x,20,-n);oc.lookAt(x,0,-n);oc.updateMatrixWorld();
  rt.viewport.set(md(i,ST)*PX,md(j,ST)*PX,w*PX,h*PX);rt.scissor.copy(rt.viewport);rt.scissorTest=true;const rt0=renderer.getRenderTarget(),ca=renderer.getClearAlpha();renderer.getClearColor(CC);renderer.setRenderTarget(rt);renderer.setClearColor(0x000000,F===LCM?0:1);renderer.render(F===LCM?LCM.scene:FOREST.scene,oc);renderer.setRenderTarget(rt0);renderer.setClearColor(CC,ca);}
/* een rechthoek in stappen, geknipt waar de kaart rondloopt */
function vak(F,i,j,w,h){for(let a=i;a<i+w;){const e=Math.min(i+w,(Math.floor(a/ST)+1)*ST);for(let b=j;b<j+h;){const f=Math.min(j+h,(Math.floor(b/ST)+1)*ST);stuk(F,a,b,e-a,f-b);b=f;}a=e;}}
function klaarZet(F){const s=F.size/ST,x=F.i*s,n=F.j*s;F.c.set(x+F.size/2,n+F.size/2);if(F===LCM){LCM.box=[x,n,F.size];LMU.uLMB.value.set(x,n,F.size);}else(F===FOREST?FU.uFB:F.u).value.set(x,n,F.size);}
/* doet hooguit één stap werk aan kaart F; geeft terug of er getekend is */
function schuif(F,c,alles){const s=F.size/ST,ti=c[0]/s-ST/2,tj=c[1]/s-ST/2,di=ti-F.i,dj=tj-F.j,G=.75;
  const ver=!(Math.abs(di)<4&&Math.abs(dj)<4);if(alles||F.vol||ver){if(alles||ver){F.i=Math.round(ti);F.j=Math.round(tj);}F.oud=0;F.vol=false;vak(F,F.i,F.j,ST,ST);klaarZet(F);return true;}
  if(Math.max(Math.abs(di),Math.abs(dj))>G){if(Math.abs(di)>=Math.abs(dj)){const k=di>0?F.i+ST:F.i-1;F.i+=Math.sign(di);F.oud&=~(1<<md(k,ST));vak(F,k,F.j,1,ST);}else{const k=dj>0?F.j+ST:F.j-1;F.j+=Math.sign(dj);vak(F,F.i,k,ST,1);}klaarZet(F);return true;}
  if(F.oud){for(let k=0;k<ST;k++){const i=F.i+k,b=1<<md(i,ST);if(F.oud&b){F.oud&=~b;vak(F,i,F.j,1,ST);return true;}}}return false;}
/* er kwam een vlak bij: alleen de kolommen die het raakt */
function nieuw(F){const s=F.size/ST;for(const [sc,x0,n0,x1,n1] of NIEUW){if(sc!==(F===LCM?LCM.scene:FOREST.scene)||n1<F.j*s||n0>(F.j+ST)*s)continue;for(let k=0;k<ST;k++)if(x1>=(F.i+k)*s&&x0<=(F.i+k+1)*s)F.oud|=1<<md(F.i+k,ST);}}
/* elk nieuw vlak meteen één keer met één driehoek tekenen (doel van 1×1): dan bestaat zijn GPU-object (VAO) al en maakt een latere strook tijdens het vliegen niets nieuws, ook niet voor een tegel die na het opwarmen binnenkwam (d_no_new_gpu) */
const WRT=new THREE.WebGLRenderTarget(1,1,{depthBuffer:false,generateMipmaps:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter}),WSC=new THREE.Scene();
function warm(){for(const [,,,,,g,mat] of NIEUW){const m=new THREE.Mesh(g,mat);m.frustumCulled=false;m.onBeforeRender=()=>g.setDrawRange(0,3);m.onAfterRender=()=>g.setDrawRange(0,Infinity);WSC.add(m);}const rt0=renderer.getRenderTarget();renderer.setRenderTarget(WRT);renderer.render(WSC,FOREST.cam);renderer.setRenderTarget(rt0);WSC.clear();}
const RIJ=[FOREST,LCM,FAR3,FAR4];for(const F of RIJ){F.i=F.j=1e9;F.oud=0;F.vol=true;}
/* #198 bomen buiten beeld overslaan: elke laag ligt in blokken; per beeld (vlak vóór het tekenen, dus met de camera van dat beeld) komen alleen de blokken in uBl die in beeld liggen én waar de laag iets tekent (zie TREE_LOD).
   Was: alle vier de lagen altijd helemaal, 42% van alle driehoeken, waarvan staand ruim vier vijfde buiten beeld. Vangnet: d_bomen_in_beeld (zelfde beeld, op de pixel). */
const FR=new THREE.Frustum(),PM=new THREE.Matrix4(),BX=new THREE.Box3(),zak=d=>{const k=CV[0],H=Math.sqrt(Math.max(camera.position.y,.01)/(k||1));return !k?0:d<H?k*d*d:k*H*(2*d-H);};
function snoei(m,laag,sp,h){const [N,B,M]=m.geometry.userData.blok,U=m.material.userData.uBl.value,C=FU.uTC.value,L=FU.uTL.value;m.onBeforeRender=(_,__,cam)=>{FR.setFromProjectionMatrix(PM.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse));const bx=(Math.floor(C.x/sp)-N/2)*sp,bn=(Math.floor(C.y/sp)-N/2)*sp,mg=sp+.3;let k=0;
    for(let b=0;b<M*M;b++){const x0=bx+(b%M)*B*sp-mg,n0=bn+Math.floor(b/M)*B*sp-mg,x1=x0+B*sp+2*mg,n1=n0+B*sp+2*mg;if(!FOREST.alles&&!FOREST.heel){
        const near=(X,Y)=>[Math.max(x0-X,0,X-x1),Math.max(n0-Y,0,Y-n1)],far=(X,Y)=>[Math.max(Math.abs(x0-X),Math.abs(x1-X)),Math.max(Math.abs(n0-Y),Math.abs(n1-Y))],a=near(C.x,C.y),z=far(C.x,C.y),ca=Math.max(...a),cz=Math.max(...z),la=Math.hypot(...near(L.x,L.y)),lz=Math.hypot(...far(L.x,L.y));
        if(laag==='N'?Math.hypot(...a)>=RNK||la>L.w:laag==='F'?Math.hypot(...z)<RNK||la>L.w||ca>5.75:laag==='X'?(lz<L.z&&cz<4.9)||ca>15.3:cz<12.8||ca>40.5)continue;
        const p=cam.position,d0=Math.hypot(...near(p.x,-p.z)),d1=Math.hypot(...far(p.x,-p.z));BX.min.set(x0,-zak(d1)-.05,-n1);BX.max.set(x1,terrMax(x0,n0,x1,n1)*TU.uTS.value/1.25+FU.uTSc.value.y*h+.05-zak(d0),-n0);if(!FR.intersectsBox(BX))continue;}
      U[k>>2].setComponent(k&3,b);k++;}
    m.geometry.instanceCount=k*B*B;};}
const RNK=TREE_NEAR*.5*.96*FOREST.sp;snoei(treesN,'N',FOREST.sp,1.5);snoei(trees,'F',FOREST.sp,1.5);snoei(treesX,'X',FAR3.sp,1.5*FAR3.h);snoei(treesH,'H',FAR4.sp,1.5*FAR4.h);
function tick(force){const PLANE=toestel();if(!TERR){trees.visible=treesN.visible=treesX.visible=treesH.visible=false;return;}const fly=vliegt();let c;if(fly){/* 22 dec (Christian: 'bomen blokkerig'): het midden lag 2 km vóór het toestel, terwijl de camera er ±6 km achter hangt; onderin beeld stonden daardoor de grove verre bomen. Nu 4,8 km vóór de camera. */
    const dx=PLANE.x-camera.position.x,dn=PLANE.n+camera.position.z,D=Math.hypot(dx,dn),far=D>25||D<.01,q=far?0:Math.min(4.8,D+2)/D;c=far?[PLANE.x,PLANE.n]:[camera.position.x+dx*q,-camera.position.z+dn*q];}else c=[controls.target.x,-controls.target.z];/* vliegend: veld vóór het toestel, daar kijk je */
  const near=fly||camera.position.distanceTo(controls.target)<22;trees.visible=treesN.visible=treesX.visible=FOREST.on&&relief()&&near;treesH.visible=trees.visible&&fly;if(!trees.visible&&!force)return;
  FU.uTC.value.set(c[0],c[1]);{const l=fly&&Math.hypot(PLANE.x-camera.position.x,PLANE.n+camera.position.z)<=25;if(l)FU.uTL.value.set(camera.position.x,-camera.position.z,7.4,10.2);else FU.uTL.value.set(c[0],c[1],3.8,5.7);}FU.uTSc.value.set(.045,.015*schaal());
  if(FOREST.dirty){FOREST.dirty=false;for(const F of RIJ)F.vol=true;}
  FOREST.alles=!!force/* het opwarmen (warmGPU) tekent alle bomen */;
  if(force){scene.traverse(o=>{if(o.isMesh)lcmAdd(o);});/* #124 A2: ook vlakken die niet via terrTree/maskAdd kwamen (regio) in het bodemmasker; eenmalig onder het laadscherm */}
  if(NIEUW.length){for(const F of RIJ)nieuw(F);warm();NIEUW.length=0;}
  if(force)for(const F of RIJ)schuif(F,c,true);else for(const F of RIJ)if((F!==FAR4||fly)&&schuif(F,c))break;}
/* grafische kaart kwijt en weer terug (2 jan, bij #233): de vier kaarten zijn dan leeg, dus opnieuw tekenen, één per beeld */
renderer.domElement.addEventListener('webglcontextrestored',()=>{FOREST.dirty=true;});
return {trees,treesN,treesX,treesH,tick};}
