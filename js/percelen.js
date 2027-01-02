/* #100 (1 jan 2027): echte percelen uit OpenStreetMap op de grond. Elk kaartblad (0,12 x 0,075 graad, ±8 km) is een plaatje met één tint per perceel en een donkere sloot als rand (tools/osm_percelen.py).
   Waar geen perceel bekend is (of het blad nog onderweg is) blijft de berekende verkaveling staan. Het laden en rondlopen doet js/bladen.js. */
import * as THREE from 'three';
import {TU} from 'app/relief';
import {maakBladen} from 'app/bladen';

export const BLAD={dx:.12,dy:.075,px:680};/* 680 beeldpunten per blad: ±12 m; 3 x 680 = 2040 */
/* #233, #234 (Christian 2 jan: zwarte grond bij Middelharnis, en de pagina herlaadde): een plaatje van de browser kost 4 MB per blad, en een telefoon met te weinig geheugen levert dan een zwart vlak af.
   De bladen hebben maar 16 kleuren, dus wij lezen de PNG zelf: een half MB per blad. Lukt dat niet, dan blijft de berekende verkaveling staan; zwart bestaat niet meer. */
const N=1024,RIJ=N/2;
export async function leesBlad(b){const u=new Uint8Array(await b.arrayBuffer()),D=new DataView(u.buffer),Z=[];let pal=null,i=8;
 if(u.length<40||D.getUint32(16)!==N||D.getUint32(20)!==N||u[24]!==4||u[25]!==3)throw Error('geen kaartblad');
 while(i+8<=u.length){const n=D.getUint32(i),t=String.fromCharCode(...u.subarray(i+4,i+8)),d=u.subarray(i+8,i+8+n);if(t==='PLTE')pal=d.slice();if(t==='IDAT')Z.push(d);i+=12+n;}
 const r=new Uint8Array(await new Response(new Blob(Z).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()),px=new Uint8Array(RIJ*N);if(r.length!==(RIJ+1)*N||!pal)throw Error('kaartblad onvolledig');
 for(let y=0,a=0,o=0;y<N;y++){const f=r[a++],v=o-RIJ;if(!f)px.set(r.subarray(a,a+RIJ),o);else for(let x=0;x<RIJ;x++){const L=x?px[o+x-1]:0,B=y?px[v+x]:0;let w=0;if(f===1)w=L;else if(f===2)w=B;else if(f===3)w=(L+B)>>1;else{const C=x&&y?px[v+x-1]:0,q=L+B-C,l=Math.abs(q-L),m=Math.abs(q-B),c=Math.abs(q-C);w=l<=m&&l<=c?L:m<=c?B:C;}px[o+x]=r[a+x]+w;}a+=RIJ;o+=RIJ;}
 return {px,pal};}
export function maakPercelen({renderer,plek,aan,basis='data/percelen/'}){
 const pal=Array.from({length:16},()=>new THREE.Vector4()),U={t:{value:null},pal:{value:pal},leeg:{value:0}},sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),q=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms:U,depthTest:false,depthWrite:false,blending:THREE.NoBlending,
  vertexShader:'varying vec2 v;void main(){v=vec2(uv.x,1.0-uv.y);gl_Position=vec4(position.xy,0.0,1.0);}',/* twee beeldpunten per byte, kleur 0 = geen perceel; zelf vloeiend maken, want een kleurnummer kun je niet middelen */
  fragmentShader:'uniform highp sampler2D t;uniform vec4 pal[16];uniform float leeg;varying vec2 v;vec4 k(ivec2 p){p=clamp(p,ivec2(0),ivec2(1023));int b=int(texelFetch(t,ivec2(p.x/2,p.y),0).r*255.0+0.5);return pal[p.x%2==0?b/16:b%16];}void main(){if(leeg>0.5){gl_FragColor=vec4(0.0);return;}vec2 q=v*1024.0-0.5,f=fract(q);ivec2 i=ivec2(floor(q));gl_FragColor=mix(mix(k(i),k(i+ivec2(1,0)),f.x),mix(k(i+ivec2(0,1)),k(i+ivec2(1,1)),f.x),f.y);}'}));q.frustumCulled=false;sc.add(q);
 /* één vaste textuur, bij het laden al aangemaakt: tijdens het vliegen alleen nog vullen (d_no_new_gpu) */
 const T=new THREE.DataTexture(new Uint8Array(RIJ*N),RIJ,N,THREE.RedFormat);T.needsUpdate=true;renderer.initTexture(T);U.t.value=T;
 const B=maakBladen({renderer,plek,aan,basis,ext:'.png',maat:BLAD,U:{A:TU.uKA,C:TU.uKC,P:TU.uKP,F:TU.uKF},pak:leesBlad,
  toon(b){if(b){T.image.data.set(b.px);T.needsUpdate=true;for(let n=0;n<16;n++)pal[n].set(b.pal[n*3]/255,b.pal[n*3+1]/255,b.pal[n*3+2]/255,1);pal[0].set(0,0,0,0);}U.leeg.value=b?0:1;renderer.render(sc,cam);}});
 TU.uKT.value=B.PC.rt.texture;return B;}
