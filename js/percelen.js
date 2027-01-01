/* #100 (1 jan 2027): echte percelen uit OpenStreetMap op de grond. Elk kaartblad (0,12 x 0,075 graad, ±8 km) is een plaatje met één tint per perceel en een donkere sloot als rand (tools/osm_percelen.py).
   De 3 x 3 bladen rond je liggen samen in één textuur, die rondloopt: blad i staat altijd op plek i mod 3. Vlieg je een blad verder, dan komen er drie nieuwe bij, één per beeld. Ophalen en uitpakken gebeurt buiten de hoofdlus.
   Waar geen perceel bekend is (of het blad nog onderweg is) blijft de berekende verkaveling staan. maakPercelen({renderer, plek, aan}) geeft {PC, tick, klaar}: plek() = [x,n] waar je bent. */
import * as THREE from 'three';
import {proj} from 'app/geo';
import {TU} from 'app/relief';

export const BLAD={dx:.12,dy:.075,px:680};/* 680 beeldpunten per blad: ±12 m; 3 x 680 = 2040 */
export function maakPercelen({renderer,plek,aan,basis='data/percelen/'}){
 const PC={rt:new THREE.WebGLRenderTarget(BLAD.px*3,BLAD.px*3,{depthBuffer:false,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,magFilter:THREE.LinearFilter,wrapS:THREE.RepeatWrapping,wrapT:THREE.RepeatWrapping}),slot:Array(9).fill(''),wacht:new Map(),rij:[],ij:null,geladen:0,bytes:0},[x0,n0]=proj(0,0),[x1,n1]=proj(1,1),sx=(x1-x0)*BLAD.dx,sn=(n1-n0)*BLAD.dy,md=i=>((i%3)+3)%3;
 PC.rt.texture.anisotropy=2;TU.uKT.value=PC.rt.texture;TU.uKA.value.set(1/sx,-x0/sx,1/sn,-n0/sn);
 const U={t:{value:null},leeg:{value:0}},sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),q=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms:U,depthTest:false,depthWrite:false,blending:THREE.NoBlending,
  vertexShader:'varying vec2 v;void main(){v=vec2(uv.x,1.0-uv.y);gl_Position=vec4(position.xy,0.0,1.0);}',fragmentShader:'uniform sampler2D t;uniform float leeg;varying vec2 v;void main(){gl_FragColor=leeg>0.5?vec4(0.0):texture2D(t,v);}'}));q.frustumCulled=false;sc.add(q);
 /* één vaste textuur voor het uitpakken, bij het laden al aangemaakt: tijdens het vliegen alleen nog vullen (d_no_new_gpu) */
 const KV=document.createElement('canvas');KV.width=KV.height=1024;/* zo groot zijn de plaatjes (tools/osm_percelen.py) */const T=new THREE.Texture(KV);T.flipY=false;T.generateMipmaps=false;T.minFilter=THREE.LinearFilter;T.premultiplyAlpha=false;T.needsUpdate=true;renderer.initTexture(T);
 const KL=new THREE.Color();
 function teken(i,j,bm){const rt=PC.rt,P=BLAD.px,oud=renderer.getRenderTarget(),a=renderer.getClearAlpha();renderer.getClearColor(KL);if(bm){T.image=bm;T.needsUpdate=true;}
  U.t.value=T;U.leeg.value=bm?0:1;rt.viewport.set(md(i)*P,md(j)*P,P,P);rt.scissor.copy(rt.viewport);rt.scissorTest=true;const ac=renderer.autoClear;renderer.autoClear=false;renderer.setRenderTarget(rt);renderer.render(sc,cam);renderer.setRenderTarget(oud);renderer.autoClear=ac;renderer.setClearColor(KL,a);
  if(bm)bm.close();const s=md(j)*3+md(i);PC.slot[s]=i+'_'+j;TU.uKF.value[s]=0;}
 async function haal(i,j){const k=i+'_'+j;if(PC.wacht.has(k))return;PC.wacht.set(k,1);let bm=null;try{if(!PC.lijst)PC.lijst=fetch(basis+'bladen.txt').then(r=>r.ok?r.text():'').then(t=>new Set(t.trim().split(/\s+/)));const r=(await PC.lijst).has(k)?await fetch(basis+k+'.png'):null;if(r&&r.ok){const b=await r.blob();PC.bytes+=b.size;bm=await createImageBitmap(b,{premultiplyAlpha:'premultiply',colorSpaceConversion:'none'});}}catch(_){}PC.wacht.delete(k);PC.geladen++;PC.rij.push([i,j,bm]);}
 /* hooguit één blad per beeld tekenen */
 function tick(alles,dt=1){const on=aan();TU.uKC.value.z=on&&PC.ij?1:0;if(!on)return false;const [x,n]=plek(),i=Math.floor((x-x0)/sx),j=Math.floor((n-n0)/sn);TU.uKP.value.set((x-x0)/sx,(n-n0)/sn);for(let s=0;s<9;s++)if(PC.slot[s])TU.uKF.value[s]=Math.min(1,TU.uKF.value[s]+(alles?1:dt));
  if(!PC.ij||PC.ij[0]!==i||PC.ij[1]!==j){PC.ij=[i,j];TU.uKC.value.set(i-1,j-1,1);for(let b=-1;b<2;b++)for(let a=-1;a<2;a++)if(PC.slot[md(j+b)*3+md(i+a)]!==(i+a)+'_'+(j+b)){PC.slot[md(j+b)*3+md(i+a)]='';PC.rij.unshift([i+a,j+b,null,1]);haal(i+a,j+b);}}
  while(PC.rij.length){const [a,b,bm,wis]=PC.rij.shift();if(Math.abs(a-i)>1||Math.abs(b-j)>1){if(bm)bm.close();continue;}teken(a,b,bm);if(wis)PC.slot[md(b)*3+md(a)]='';if(!alles)break;}
  return true;}
 return {PC,tick,klaar:()=>!PC.wacht.size&&!PC.rij.length};}
