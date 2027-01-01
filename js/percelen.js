/* #100 (1 jan 2027): echte percelen uit OpenStreetMap op de grond. Elk kaartblad (0,12 x 0,075 graad, ±8 km) is een plaatje met één tint per perceel en een donkere sloot als rand (tools/osm_percelen.py).
   Waar geen perceel bekend is (of het blad nog onderweg is) blijft de berekende verkaveling staan. Het laden en rondlopen doet js/bladen.js. */
import * as THREE from 'three';
import {TU} from 'app/relief';
import {maakBladen} from 'app/bladen';

export const BLAD={dx:.12,dy:.075,px:680};/* 680 beeldpunten per blad: ±12 m; 3 x 680 = 2040 */
export function maakPercelen({renderer,plek,aan,basis='data/percelen/'}){
 const U={t:{value:null},leeg:{value:0}},sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),q=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms:U,depthTest:false,depthWrite:false,blending:THREE.NoBlending,
  vertexShader:'varying vec2 v;void main(){v=vec2(uv.x,1.0-uv.y);gl_Position=vec4(position.xy,0.0,1.0);}',fragmentShader:'uniform sampler2D t;uniform float leeg;varying vec2 v;void main(){gl_FragColor=leeg>0.5?vec4(0.0):texture2D(t,v);}'}));q.frustumCulled=false;sc.add(q);
 /* één vaste textuur voor het uitpakken, bij het laden al aangemaakt: tijdens het vliegen alleen nog vullen (d_no_new_gpu) */
 const KV=document.createElement('canvas');KV.width=KV.height=1024;/* zo groot zijn de plaatjes (tools/osm_percelen.py) */const T=new THREE.Texture(KV);T.flipY=false;T.generateMipmaps=false;T.minFilter=THREE.LinearFilter;T.premultiplyAlpha=false;T.needsUpdate=true;renderer.initTexture(T);U.t.value=T;
 const B=maakBladen({renderer,plek,aan,basis,ext:'.png',maat:BLAD,U:{A:TU.uKA,C:TU.uKC,P:TU.uKP,F:TU.uKF},pak:b=>createImageBitmap(b,{premultiplyAlpha:'premultiply',colorSpaceConversion:'none'}),
  toon(bm){if(bm){T.image=bm;T.needsUpdate=true;}U.leeg.value=bm?0:1;renderer.render(sc,cam);if(bm)bm.close();}});
 TU.uKT.value=B.PC.rt.texture;return B;}
