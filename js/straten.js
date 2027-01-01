/* #107 (1 jan 2027, Christian: 'is het mogelijk om de straten van OSM te halen?'): echte straten in de bebouwde kom, uit OpenStreetMap (tools/osm_straten.py). Een bestand is een lijst lijnen, klein genoeg om onderweg op te halen.
   Elk blad (0,12 x 0,075 graad, ±8 km, 6 m per beeldpunt: de camera hangt kilometers achter je toestel, dus het moet ver genoeg reiken) wordt op de grafische kaart een afstandskaart: 1 = midden op straat, 0 = 40 m of verder ervandaan. De grond (js/grondglsl.js) tekent daar straat, tuin en dak mee
   en de huizen (js/bos.js) schuiven erlangs: bergop is naar de straat toe. Hoofdwegen tellen 3 m breder. */
import * as THREE from 'three';
import {proj} from 'app/geo';
import {TU} from 'app/relief';
import {maakBladen} from 'app/bladen';

export const SBLAD={dx:.12,dy:.075,px:1360,deel:1},SMAX=12000;/* lijnstukken per keer tekenen; een vol stadsblad gaat in meer keren */
/* een bestand uitpakken: per lijn [soort, aantal, x, y, dx, dy, ...], zigzag-varint, 4096 stappen per bestand, y vanaf het noorden. Geeft [x0,y0,x1,y1,soort] per lijnstuk in bladmaat (0-1, y naar het noorden) voor het deel (a,b) */
export function lijnstukken(u8,a,b,K=SBLAD.deel){const Q=4096/K,uit=[],m=.0063;/* ±50 m rand */let p=0;const v=()=>{let r=0,s=0,c;do{c=u8[p++];r+=(c&127)*2**s;s+=7;}while(c>127);return r%2?-(r+1)/2:r/2;};
 while(p<u8.length){const soort=v();let n=v(),x=0,y=0,ox,oy;for(let i=0;i<n;i++){x+=v();y+=v();const X=x/Q-a,Y=K-y/Q-b;if(i&&Math.max(X,ox)>-m&&Math.min(X,ox)<1+m&&Math.max(Y,oy)>-m&&Math.min(Y,oy)<1+m)uit.push(ox,oy,X,Y,soort);ox=X;oy=Y;}}
 return new Float32Array(uit);}
export function maakStraten({renderer,plek,aan,basis='data/straten/'}){
 const [x0,n0]=proj(0,0),[x1,n1]=proj(1,1),KM=[(x1-x0)*SBLAD.dx,(n1-n0)*SBLAD.dy].map(v=>v.toFixed(4)),LEEG=new Float32Array([-9,-9,-9,-9,0])/* ook een leeg blad tekent iets: dan is de shader al klaar als je later bij een dorp komt (d_no_new_gpu) */,g=new THREE.InstancedBufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([0,-1,0,1,-1,0,1,1,0,0,-1,0,1,1,0,0,1,0]),3));
 const ib=new THREE.InstancedInterleavedBuffer(new Float32Array(SMAX*5),5).setUsage(THREE.DynamicDrawUsage);g.setAttribute('ab',new THREE.InterleavedBufferAttribute(ib,4,0));g.setAttribute('soort',new THREE.InterleavedBufferAttribute(ib,1,4));g.instanceCount=0;
 const sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),q=new THREE.Mesh(g,new THREE.ShaderMaterial({depthTest:false,depthWrite:false,transparent:true,side:THREE.DoubleSide,blending:THREE.CustomBlending,blendEquation:THREE.MaxEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,
  vertexShader:`attribute vec4 ab;attribute float soort;varying vec2 v;varying float L,br;const vec2 K=vec2(${KM});void main(){vec2 a=ab.xy*K,b=ab.zw*K,d=b-a;L=length(d);d/=max(L,1e-5);br=soort>1.5?0.003:soort>0.5?0.0015:0.0;
   float R=0.04+br;v=vec2(mix(-R,L+R,position.x),position.y*R);vec2 p=a+d*v.x+vec2(-d.y,d.x)*v.y;gl_Position=vec4(p/K*2.0-1.0,0.0,1.0);}`,
  fragmentShader:'varying vec2 v;varying float L,br;void main(){gl_FragColor=vec4(1.0-max(0.0,length(vec2(max(0.0,max(-v.x,v.x-L)),v.y))-br)/0.04,0.0,0.0,1.0);}'}));q.frustumCulled=false;sc.add(q);
 const B=maakBladen({renderer,plek,aan,basis,ext:'.bin',maat:SBLAD,format:THREE.RedFormat,U:{A:TU.uSA,C:TU.uSC,P:TU.uSP,F:TU.uSF},
  pak:async(b,i,j)=>{const K=SBLAD.deel;return lijnstukken(new Uint8Array(await b.arrayBuffer()),i-Math.floor(i/K)*K,j-Math.floor(j/K)*K);},
  toon(S){renderer.clear(true,false,false);if(!S||!S.length)S=LEEG;for(let o=0;o<S.length;o+=SMAX*5){const d=S.subarray(o,o+SMAX*5);ib.array.set(d);ib.clearUpdateRanges();ib.addUpdateRange(0,d.length);ib.needsUpdate=true;g.instanceCount=d.length/5;renderer.render(sc,cam);}}});
 TU.uST.value=B.PC.rt.texture;return B;}
