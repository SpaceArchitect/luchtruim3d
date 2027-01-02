/* Dag en nacht: zon, maan (met de echte fase) en sterren op de klok van de app (idee Christian 9 dec, Maxwell 17 dec).
   Het rekenwerk (stand, lucht) kent geen scène. maakHemel({scene, renderer, rustig}) zet vier dingen in de scène:
   (1) lucht met zon en maan, (2) sterren, (3) één vlak dat het LANDSCHAP dimt, (4) stadslichten.
   Volgorde per beeld: landschap (alles wat niet doorzichtig is) → dimvlak → stadslichten → lucht en sterren → luchtruim (doorzichtig). Zo dimt de nacht alleen het landschap
   en houdt het luchtruim zijn eigen kleur: kleur = betekenis, ook 's nachts. Overdag staan dimvlak, sterren en stadslichten uit en kosten ze niets. */
import * as THREE from 'three';
import {STERREN} from 'app/sterren';
import {CV,terr,LMU} from 'app/relief';

const R=Math.PI/180,sin=x=>Math.sin(x*R),cos=x=>Math.cos(x*R);
/* zelfde plek als de UDP in GEN 2.7, zodat de zon in beeld ondergaat op de tijd die het tijdmenu noemt */
export const PLEK={lat:52,lon:5};
/* richting in de scène: x = oost, y = omhoog, z = zuid */
const richting=(up,no,ea)=>[ea,up,-no];
export function draaiing(ms){const L=280.46061837+360.98564736629*(ms/864e5-10957.5)+PLEK.lon,s=sin(PLEK.lat),c=cos(PLEK.lat),sl=sin(L),cl=cos(L);
  return e=>richting(c*(e[0]*cl+e[1]*sl)+s*e[2],c*e[2]-s*(e[0]*cl+e[1]*sl),e[1]*cl-e[0]*sl);}
const eq=(l,b,ep)=>[cos(b)*cos(l),cos(ep)*cos(b)*sin(l)-sin(ep)*sin(b),sin(ep)*cos(b)*sin(l)+cos(ep)*sin(b)];
/* de dampkring tilt zon en maan bij de horizon ruim een halve graad op (Sæmundsson); de maan staat dichtbij genoeg om vanaf de grond tot 1° lager te staan */
const til=(v,par=0)=>{let h=Math.asin(Math.max(-1,Math.min(1,v[1])))/R;h-=par*cos(h);if(h>-2)h+=1.02/Math.tan((h+10.3/(h+5.11))*R)/60;const k=cos(h)/(Math.hypot(v[0],v[2])||1);return {h,v:[v[0]*k,sin(h),v[2]*k]};};
/* Astronomical Almanac, korte reeksen: zon ±0,01°, maan ±0,3° */
export function stand(ms){const d=ms/864e5-10957.5,T=d/36525,ep=23.439-4e-7*d,g=357.528+.9856003*d,zl=280.46+.9856474*d+1.915*sin(g)+.02*sin(2*g),D=draaiing(ms);
  const ml=218.32+481267.881*T+6.29*sin(135+477198.87*T)-1.27*sin(259.3-413335.36*T)+.66*sin(235.7+890534.22*T)+.21*sin(269.9+954397.74*T)-.19*sin(357.5+35999.05*T)-.11*sin(186.5+966404.03*T);
  const mb=5.13*sin(93.3+483202.02*T)+.28*sin(228.2+960400.89*T)-.28*sin(318.3+6003.15*T)-.17*sin(217.6-407332.21*T);
  const zon=til(D(eq(zl,0,ep))),maan=til(D(eq(ml,mb,ep)),.95);maan.deel=(1-cos(mb)*cos(ml-zl))/2;/* verlicht deel, 0-1 */return {zon,maan};}

/* Lucht en licht per zonshoogte (graden): top, midden, dim (waarmee het landschap vermenigvuldigd wordt), gloed bij de zon, sterkte gloed, sterren, stadslicht.
   Vanaf 5° is alles 'dag' en verandert er niets aan het landschap. 's Nachts blijft het bewust lichter dan in het echt: je moet het land onder het luchtruim kunnen lezen. */
const L=[[-18,[7,11,26],[16,23,46],[.27,.33,.48],[60,50,70],0,1,1],[-12,[11,17,38],[26,35,66],[.31,.37,.54],[120,70,80],.22,.8,1],[-8,[21,32,66],[52,63,106],[.41,.46,.62],[205,105,80],.55,.35,1],
  [-4,[42,62,110],[108,114,152],[.62,.61,.72],[250,140,80],.85,.04,.7],[0,[78,108,160],[168,172,196],[.86,.8,.79],[255,172,96],.9,0,.12],[5,[104,152,206],[180,204,228],[1,1,1],[255,226,180],.4,0,0],[20,[90,146,208],[168,201,232],[1,1,1],[255,244,220],.2,0,0],[91,[90,146,208],[168,201,232],[1,1,1],[255,244,220],.2,0,0]];
const mengel=(a,b,k)=>Array.isArray(a)?a.map((x,i)=>x+(b[i]-x)*k):a+(b-a)*k;
export function licht(h){let i=1;while(i<L.length-1&&h>L[i][0])i++;const a=L[i-1],b=L[i],k=Math.max(0,Math.min(1,(h-a[0])/(b[0]-a[0]))),q=j=>mengel(a[j],b[j],k);
  return {top:q(1),mid:q(2),dim:q(3),gloed:q(4),gl:q(5),ster:q(6),stad:q(7)};}

/* waar de getekende horizon ligt (rad onder waterpas), per kijkrichting. Vliegend door de bolling (relief.js: voorbij de raaklijn een rechte met helling 2·√(h·k)); door de hoogteschaal is dat graden, geen
   tienden. Op de kaart is de aarde plat en is de rand van het grondvlak (600 × 600 km) de horizon. De hele hemel schuift mee (recht boven je verandert niets), anders zie je twee horizons: het land en
   daarboven de streep waar de gloed ophoudt (Christian 28 dec). op() = van beeld naar hemel, neer() = terug, voor de sterren. */
const KIM=`uniform float uCv[1];
float kim(vec2 a){float h=max(cameraPosition.y,0.01);if(uCv[0]>0.0)return atan(2.0*sqrt(h*uCv[0]));vec2 t=(sign(a)*300.0-cameraPosition.xz)/(a+sign(a)*1e-5+1e-9);return atan((h+0.2)/max(min(t.x,t.y),1.0));}
vec3 el(vec3 d,float e){return vec3(normalize(d.xz+1e-6)*cos(e),sin(e)).xzy;}
vec3 op(vec3 d){float k=kim(normalize(d.xz+1e-6));return el(d,(asin(clamp(d.y,-1.0,1.0))+k)*1.5707963/(1.5707963+k));}
vec3 neer(vec3 d){float k=kim(normalize(d.xz+1e-6));return el(d,asin(clamp(d.y,-1.0,1.0))*(1.5707963+k)/1.5707963-k);}
`;
const VOL='void main(){gl_Position=vec4(position.xy,1.0,1.0);}';
const vlak=()=>new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,3,-1,0,-1,3,0],3));
const NEVEL=[230,237,244];/* = scene.fog overdag */
/* #107 wolken (Christian 1 jan: 'leuk', en graag ook stapelwolken). ?wolken=uit zet ze uit. Hoge bewolking als achtergrond, in de lucht zelf gerekend (geen driehoeken). Ze staan alleen waar niets voor staat, dus nooit voor het luchtruim of het landschap,
   en ze schuiven mee met waar je bent. Ze zeggen niets over het echte weer. Zonder de schakelaar staat er geen regel extra in de shader. */
const WOLKEN=typeof location!=='undefined'&&!/[?&]wolken=uit\b/.test(location.search);
const WOLKFN=WOLKEN?'uniform sampler2D uWk;float wolk(vec2 p){return texture2D(uWk,p).r;}\n':'';
/* één plaatje van 256 × 256 grijswaarden dat naadloos herhaalt, één keer gemaakt bij het laden: per beeldpunt twee keer opzoeken in plaats van 32 keer rekenen (op een telefoon zijn de beeldpunten het knelpunt, #198) */
function wolkPlaat(){const N=256,d=new Uint8Array(N*N),laag=(P,k)=>{const h=new Float32Array(P*P).map((_,i)=>{const x=Math.sin(i*127.1+P*311.7)*43758.5453;return x-Math.floor(x);});
    return (x,y)=>{const a=x*P/N,b=y*P/N,i=Math.floor(a),j=Math.floor(b),s=t=>t*t*(3-2*t),u=s(a-i),v=s(b-j),q=(m,n)=>h[(n%P)*P+m%P];return k*((q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v);};},
    L=[laag(7,.5),laag(15,.27),laag(31,.15),laag(64,.08)];for(let y=0;y<N;y++)for(let x=0;x<N;x++)d[y*N+x]=255*L.reduce((t,f)=>t+f(x,y),0);
  const t=new THREE.DataTexture(d,N,N,THREE.RedFormat);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return t;}
const WOLKMAIN=WOLKEN?`
  if(d.y>0.015){vec2 q=(cameraPosition.xz+d.xz/(d.y+0.05)*9.0)*0.0229;float w=wolk(q),m=smoothstep(0.54,0.70,w)*smoothstep(0.015,0.10,d.y)*0.65;
    if(m>0.0){float l=clamp(0.5+(w-wolk(q+normalize(uZon.xz+1e-5)*0.03))*3.0,0.0,1.0);/* lichte kant naar de zon */
      vec3 wit=mix(uHor,vec3(1.0),0.75*smoothstep(-0.05,0.25,uZon.y))+uGk*uGl*0.18;c=mix(c,mix(mix(uMid,wit,0.55),wit,l),m);}}`:'';

/* stapelwolken: één tekenopdracht met 169 staande vlakken op een vast raster van 6,5 km, alles in de shader (geen rekenwerk per beeld op de processor). Basis ±3800 ft, top tot ±6000 ft.
   Nooit in de weg van een missie: ze worden met diepte 'oneindig' getekend, dus alleen waar niets voor staat, en onder het luchtruim. Binnen 10 km van je toestel lossen ze op, zodat je er nooit in vliegt
   en je nooit hoeft te denken dat je ervoor moet uitwijken. Alleen vliegend (uCv > 0), want boven de kaart zouden ze het land afdekken. */
function stapelVorm(){const K=6,P=[],I=[];let n=0;for(let i=-K;i<=K;i++)for(let j=-K;j<=K;j++){for(const q of [[-1,0],[1,0],[1,1],[-1,1]])P.push(i,j,q[0]+4*q[1]);I.push(n,n+1,n+2,n,n+2,n+3);n+=4;}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setIndex(I);return g;}
const STAPELV=`uniform float uCv[1],uSch;varying vec2 vP;varying vec3 vS;varying float vA;
float h1(vec2 p){p=fract(p*vec2(0.1031,0.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*7.13+p.y);}
void main(){vec2 C=vec2(6.5),c=floor(cameraPosition.xz/C)+position.xy;float ty=step(2.0,position.z),tx=position.z-4.0*ty;/* tx -1..1, ty 0..1 */
  float a=h1(c),b=h1(c+17.3),e=h1(c+41.7);vec2 m=(c+0.5+(vec2(b,e)-0.5)*0.8)*C;vec3 w=vec3(m.x,(3800.0+300.0*(e-0.5))*0.0003048*uSch,m.y);vec2 q=w.xz-cameraPosition.xz;float d=length(q);
  float br=mix(1.5,3.0,b),ho=mix(900.0,2100.0,b*0.7+e*0.3)*0.0003048*uSch;vA=step(0.58,a)*smoothstep(10.0,15.0,d)*(1.0-smoothstep(29.0,37.0,d))*step(1e-9,uCv[0]);vP=vec2(tx,ty);vS=vec3(a*37.0,b*11.0,d);
  if(vA<=0.0){gl_Position=vec4(2.0,2.0,2.0,1.0);return;}
  vec2 rt=vec2(-q.y,q.x)/d;w.xz+=rt*tx*br;w.y+=ty*ho;float k=sqrt(max(cameraPosition.y,0.01)/uCv[0]);w.y-=uCv[0]*(d<k?d*d:k*(2.0*d-k));/* bolling, zelfde regel als relief.js */
  gl_Position=projectionMatrix*viewMatrix*vec4(w,1.0);gl_Position.z=gl_Position.w;}`;
const STAPELF=`uniform sampler2D uWk;uniform vec3 uMid,uHor,uGk,uZon;uniform float uGl;varying vec2 vP;varying vec3 vS;varying float vA;
void main(){vec2 w=vS.xy;float n=texture2D(uWk,vP*vec2(0.16,0.09)+w).r-0.5,n2=texture2D(uWk,vP*vec2(0.45,0.25)+w).r-0.5;vec2 p=vP+vec2(n*0.22+n2*0.10,n*0.30+n2*0.22);float t=-1.0,li=0.0;
  for(int i=0;i<8;i++){float f=float(i),u=fract(sin(f*12.9+vS.x*7.1)*437.5),v=fract(sin(f*78.2+vS.y*3.7)*437.5),hg=step(4.5,f),x=mix((f-2.0)*0.33,(f-6.0)*0.30,hg)+(u-0.5)*0.20,r=mix(0.30,0.42,v)*(1.0-0.45*abs(x))*mix(1.0,0.85,hg);
    vec2 o=(p-vec2(x,mix(0.14+r*0.35,0.44+0.14*u-0.35*abs(x),hg)))/vec2(r,r*0.92);float k=1.0-length(o);if(k>t){t=k;li=o.y*0.6+o.x*0.3;}}
  float m=smoothstep(0.0,0.20,t)*smoothstep(0.03,0.13,p.y)*vA;if(m<0.004)discard;
  float l=clamp(0.34+0.42*li+0.55*vP.y+n2*0.5,0.0,1.0);vec3 wit=mix(uHor,vec3(1.0),0.85*smoothstep(-0.05,0.25,uZon.y))+uGk*uGl*0.18,c=mix(mix(uMid,uHor,0.35)*0.90,wit,l);
  gl_FragColor=vec4(mix(c,uHor,smoothstep(12.0,40.0,vS.z)*0.45),m*0.94);}`;

export function maakHemel({scene,renderer,rustig,grond}){
  const V=()=>({value:new THREE.Vector3()}),U={uCv:{value:CV},uTop:V(),uMid:V(),uHor:V(),uGk:V(),uGl:{value:0},uZon:V(),uMaan:V(),uMs:{value:0}};if(WOLKEN)U.uWk={value:wolkPlaat()};
  const S={aan:true,ms:NaN,st:null,l:null,vast:null,nacht:false};
  const erin=(o,order,nm)=>{o.frustumCulled=false;o.renderOrder=order;o.name=nm;o.raycast=()=>{};scene.add(o);return o;};
  /* de lucht: alleen de beeldpunten waar niets voor staat (diepte = oneindig) */
  const lucht=erin(new THREE.Mesh(vlak(),new THREE.ShaderMaterial({uniforms:U,depthWrite:false,depthFunc:THREE.LessEqualDepth,toneMapped:false,
    vertexShader:'varying vec3 vD;void main(){vD=vec3(position.x/projectionMatrix[0][0],position.y/projectionMatrix[1][1],-1.0)*mat3(viewMatrix);gl_Position=vec4(position.xy,1.0,1.0);}',
    fragmentShader:KIM+WOLKFN+`varying vec3 vD;uniform vec3 uTop,uMid,uHor,uGk,uZon,uMaan;uniform float uGl,uMs;
void main(){vec3 d=op(normalize(vD));float e=max(d.y,0.0);vec3 c=mix(uHor,uMid,smoothstep(0.0,0.2,e));c=mix(c,uTop,smoothstep(0.12,0.75,e));${WOLKMAIN}
  /* gloed: breed langs de horizon aan de kant van de zon, en een krans om de zon zelf */
  float a=max(dot(normalize(d.xz+1e-5),normalize(uZon.xz+1e-5)),0.0),z=dot(d,uZon);c=mix(c,uGk,clamp(uGl*pow(a,3.0)*exp(-e*6.5),0.0,1.0));
  float boven=smoothstep(-0.003,0.003,d.y);c+=vec3(1.0,0.85,0.6)*(0.35*pow(max(z,0.0),220.0)+0.12*pow(max(z,0.0),24.0))*boven*smoothstep(-0.12,0.02,uZon.y);
  /* schijven twee keer zo groot als in het echt (0,5°), anders is de maan op een telefoon een stipje */
  float px=fwidth(z)*0.0+length(fwidth(d));c=mix(c,mix(vec3(1.0,0.72,0.42),vec3(1.0,0.99,0.93),smoothstep(0.0,0.2,uZon.y)),(1.0-smoothstep(0.0092-px,0.0092+px,length(d-uZon)))*boven);
  if(uMs>0.0&&dot(d,uMaan)>0.9){vec3 mx=normalize(cross(vec3(0.0,1.0,0.0),uMaan)),my=cross(uMaan,mx);vec2 p=vec2(dot(d,mx),dot(d,my))/0.0095;float r=length(p),w=px/0.0095;
    c+=vec3(0.75,0.82,1.0)*0.10*uMs*exp(-max(r-1.0,0.0)*0.22)*boven;
    if(r<1.0+w){vec3 n=p.x*mx+p.y*my-sqrt(max(0.0,1.0-r*r))*uMaan;/* de zon verlicht de bol: fase en stand van de sikkel volgen vanzelf */
      float l=smoothstep(-0.06,0.22,dot(n,uZon)),v=0.0;v+=0.22*exp(-9.0*dot(p-vec2(-0.3,0.35),p-vec2(-0.3,0.35)));v+=0.2*exp(-12.0*dot(p-vec2(0.32,0.3),p-vec2(0.32,0.3)));v+=0.17*exp(-7.0*dot(p-vec2(-0.45,-0.1),p-vec2(-0.45,-0.1)));v+=0.13*exp(-20.0*dot(p-vec2(0.55,-0.02),p-vec2(0.55,-0.02)));
      vec3 mc=vec3(0.97,0.96,0.9)*(1.0-v);c=mix(c,max(c,mc*max(l,0.07*uMs)),(1.0-smoothstep(1.0-w,1.0+w,r))*boven*mix(0.7,1.0,uMs));}}
  /* een heel lichte korrel tegen banden in het donker */
  c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-0.5)/200.0;gl_FragColor=vec4(c,1.0);}`})),52,'lucht');
  /* sterren: vaste bol in het hemelstelsel; de draaiing van de aarde is één matrix */
  const n=STERREN.length/6,A='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_',P=new Float32Array(n*3),Q=new Float32Array(n*2);
  for(let i=0;i<n;i++){const c=k=>A.indexOf(STERREN[i*6+k]),ra=(c(0)*64+c(1))/4096*360,de=(c(2)*64+c(3))/4095*180-90;P.set([cos(de)*cos(ra),cos(de)*sin(ra),sin(de)],i*3);Q.set([c(4)/10-1.5,c(5)],i*2);}
  const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(P,3));sg.setAttribute('aM',new THREE.BufferAttribute(Q,2));
  const SU={uCv:U.uCv,uH:{value:new THREE.Matrix3()},uSt:{value:0},uPx:{value:1},uMaan:U.uMaan};
  const sterren=erin(new THREE.Points(sg,new THREE.ShaderMaterial({uniforms:SU,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor,toneMapped:false,
    vertexShader:KIM+`attribute vec2 aM;uniform mat3 uH;uniform float uSt,uPx;uniform vec3 uMaan;varying vec4 vC;
void main(){vec3 d=uH*position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*neer(d),1.0);gl_Position.z=gl_Position.w;
  /* helder genoeg voor hoe donker het al is; laag boven de horizon zwakker; niet door de maan heen */
  float a=clamp(uSt*7.5-1.6-aM.x,0.0,1.0)*smoothstep(0.0,0.22,d.y)*step(dot(d,uMaan),0.99993);
  gl_PointSize=clamp(4.2-0.62*aM.x,1.5,5.2)*uPx;a*=clamp(1.15-0.17*aM.x,0.3,1.0);
  vC=vec4(aM.y<0.5?vec3(0.78,0.86,1.0):aM.y<1.5?vec3(0.9,0.94,1.0):aM.y<2.5?vec3(1.0,0.98,0.92):aM.y<3.5?vec3(1.0,0.88,0.7):vec3(1.0,0.76,0.55),a);if(a<=0.0)gl_Position=vec4(2.0,2.0,2.0,1.0);}`,
    fragmentShader:'varying vec4 vC;void main(){float r=length(gl_PointCoord-0.5)*2.0;gl_FragColor=vec4(vC.rgb*vC.a*(1.0-smoothstep(0.25,1.0,r)),0.0);}'})),53,'sterren');
  if(WOLKEN)U.uSch={value:6};
  const stapel=WOLKEN?erin(new THREE.Mesh(stapelVorm(),new THREE.ShaderMaterial({uniforms:U,depthWrite:false,depthFunc:THREE.LessEqualDepth,toneMapped:false,side:THREE.DoubleSide,blending:THREE.CustomBlending,blendSrc:THREE.SrcAlphaFactor,blendDst:THREE.OneMinusSrcAlphaFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor,
    vertexShader:STAPELV,fragmentShader:STAPELF})),54,'stapelwolken'):null;
  /* het dimvlak: vermenigvuldigt alles wat er al staat. De nevel hoort daarna bij het gedimde landschap, anders zou ver luchtruim 's nachts naar wit vervagen */
  const DU={uDim:V()},dim=erin(new THREE.Mesh(vlak(),new THREE.ShaderMaterial({uniforms:DU,depthTest:false,depthWrite:false,toneMapped:false,blending:THREE.CustomBlending,blendSrc:THREE.ZeroFactor,blendDst:THREE.SrcColorFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor,
    vertexShader:VOL,fragmentShader:'uniform vec3 uDim;void main(){gl_FragColor=vec4(uDim,1.0);}'})),50,'dimvlak');
  const FD=scene.fog.color.clone(),FN=FD.clone();dim.onAfterRender=()=>{scene.fog.color.copy(FN);};
  /* stadslichten: op de bebouwde kom, per 30 m een lampje; verder weg een egale gloed (geen geflikker van losse puntjes). Bleek geel en niet oranje: oranje betekent 'let op' */
  /* #220 (Christian 31 dec, Beuningen op 450 ft: huizen zweven): de stadsvorm volgt het reliëf alleen op zijn eigen hoekpunten en lag dus meters naast de grond. Dichtbij, waar huizen staan, hangen de lichten
     daarom aan het fijne grondraster zelf (grond), op de bebouwing uit het bodemmasker; de stadsvorm doet alleen de rest. Dezelfde verdeling als overdag (uLMD). */
  const LU={uStad:{value:0},uVer:{value:new THREE.Vector2(160,340)}},maakLamp=(dicht,kas=false)=>{const lamp=terr(new THREE.MeshBasicMaterial({color:0xffffff,vertexColors:kas,side:THREE.DoubleSide,depthWrite:false,fog:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor}),false),ob=lamp.onBeforeCompile;
  lamp.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,LU,LMU);if(!/varying vec2 vTW;/.test(sh.vertexShader))sh.vertexShader='varying vec2 vTW;\n'+sh.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nvTW=(modelMatrix*vec4(transformed,1.0)).xz;');
    /* 4% dichter bij de camera: de stadsvorm heeft weinig hoekpunten, anders steekt een heuvel erdoorheen; een toestel ervoor blijft ervoor */
    if(!dicht)sh.vertexShader=sh.vertexShader.replace('#include <logdepthbuf_vertex>','#include <logdepthbuf_vertex>\n#if defined(USE_LOGDEPTHBUF)&&defined(USE_LOGDEPTHBUF_EXT)\nvFragDepth=1.0+gl_Position.w*0.96;\n#else\ngl_Position.z=-projectionMatrix[2][2]*gl_Position.w+projectionMatrix[3][2]/0.96;\n#endif');
    sh.fragmentShader=`varying vec2 vTW;uniform float uStad;uniform vec2 uVer;uniform vec4 uLMD;uniform vec3 uLMB;uniform sampler2D uLMT;
float lpH(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 lpLaag(vec2 p,float s,float vol,float r0){vec2 q=p*s,i=floor(q),f=fract(q)-0.5;float w=max(fwidth(q.x),fwidth(q.y)),h=lpH(i),k=lpH(i+17.0);vec2 o=(vec2(lpH(i+3.1),lpH(i+9.7))-0.5)*0.5;
  float r=max(r0,w*0.55),st=step(1.0-vol,h)*(1.0-smoothstep(r*0.35,r,length(f-o)))*mix(0.55,1.0,k),uit=smoothstep(0.35,0.8,w);vec3 kl=mix(vec3(1.0,0.8,0.55),vec3(1.0,0.95,0.84),step(0.6,k));return mix(kl*st,vec3(1.0,0.86,0.66)*vol*0.3,uit);}
`+sh.fragmentShader.replace('void main() {','void main() {\nvec2 lpP=vec2(vTW.x,-vTW.y);bool lpB=lpP.x>uLMD.x&&lpP.x<uLMD.z&&lpP.y>uLMD.y&&lpP.y<uLMD.w;\n'+(dicht?`if(!lpB)discard;/* het masker heeft vakjes van 17,6 m; een rand per vakje gaf 's nachts een zaagtand langs elke kas (Christian 1 jan). Nu telt elk punt zijn 3×3 vakjes zacht mee, dus de gloed loopt vloeiend langs de rand */
  vec2 lpU=lpP/uLMB.z*float(textureSize(uLMT,0).x),lpI=floor(lpU),lpF=lpU-lpI;vec3 lpX=vec3(0.5*(1.0-lpF.x)*(1.0-lpF.x),0.75-(lpF.x-0.5)*(lpF.x-0.5),0.5*lpF.x*lpF.x),lpY=vec3(0.5*(1.0-lpF.y)*(1.0-lpF.y),0.75-(lpF.y-0.5)*(lpF.y-0.5),0.5*lpF.y*lpF.y);
  float lpS=0.0,lpG=0.0,lpT=0.0;ivec2 lpN=textureSize(uLMT,0);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec4 m=texelFetch(uLMT,((ivec2(lpI)+ivec2(i,j))%lpN+lpN)%lpN,0);float w=lpX[i+1]*lpY[j+1];int k=int(m.a*8.0+0.5);if(k==5)lpS+=w;else if(k==7){lpG+=w;lpT+=w*m.g;}}
  if(lpS+lpG<0.2)discard;int lpC=lpG>lpS?7:5;if(lpG>0.0)lpT/=lpG;float lpZ=smoothstep(0.2,0.8,lpS+lpG);`:'if(lpB)discard;float lpZ=1.0;int lpC='+(kas?'7;float lpT=vColor.g;':'5;float lpT=0.0;'))).replace('#include <opaque_fragment>','float lpD=1.0/gl_FragCoord.w;float lpK=lpZ*uStad*(1.0-smoothstep(uVer.x*0.6,uVer.y,lpD));outgoingLight=(lpC==7?vec3(1.0,0.82,0.6)*(0.16+0.34*lpT*lpT):lpLaag(vTW,30.0,0.42,0.17)*1.1+lpLaag(vTW+3.7,7.0,0.4,0.08)*0.8+vec3(0.115,0.1,0.08))*lpK;\n#include <opaque_fragment>\ngl_FragColor.a=0.6*lpK;/* kassen (#107): egaal groeilicht, per kas een eigen sterkte (schermen open of dicht) *//* het koele nachtblauw van de grond wijkt voor warm licht; optellen gaf grijs */').replace('#include <colorspace_fragment>','');};
  lamp.customProgramCacheKey=()=>'stadslicht'+(dicht?'d':kas?'k':'');lamp.userData.dicht=dicht;return lamp;},lamp=maakLamp(false),kasLamp=maakLamp(false,true);
  const steden=[];
  const hang=(m,ouder)=>{m.renderOrder=51;m.name='stadslicht';m.raycast=()=>{};m.visible=S.nacht;ouder.add(m);steden.push(m);};
  if(grond){const m=new THREE.Mesh(grond.geometry,maakLamp(true));m.frustumCulled=false;hang(m,grond);}
  /* geeft elke stadsvorm in een groep zijn lichten (zelfde vorm, geen extra geheugen) */
  function stad(groep,is,kas){const L=[];groep.traverse(o=>{if(o.isMesh&&!o.userData.lamp&&is(o.material)){o.userData.lamp=true;L.push(o);}});
    for(const o of L){const m=new THREE.Mesh(o.geometry,kas?kasLamp:lamp);m.position.copy(o.position);m.rotation.copy(o.rotation);m.frustumCulled=o.frustumCulled;hang(m,o.parent);}}
  function zet(ms){S.ms=ms;const s=S.st=stand(ms),l=S.l=licht(s.zon.h),c=(u,v)=>u.value.set(v[0]/255,v[1]/255,v[2]/255);
    /* een hoge, volle maan geeft wat licht op het land */
    const mh=s.maan.h>0&&s.zon.h<0?s.maan.deel**2*Math.min(1,s.maan.h/25)*Math.min(1,-s.zon.h/12):0,D=l.dim.map((x,i)=>Math.min(1,x+[.06,.07,.08][i]*mh));S.dim=D;S.nacht=l.stad>0;
    c(U.uTop,l.top);c(U.uMid,l.mid);c(U.uGk,l.gloed);c(U.uHor,NEVEL.map((x,i)=>x*D[i]));U.uGl.value=l.gl;U.uZon.value.set(...s.zon.v);U.uMaan.value.set(...s.maan.v);U.uMs.value=Math.max(0,Math.min(1,(4-s.zon.h)/12));
    DU.uDim.value.set(...D);dim.visible=D.some(x=>x<.999);FN.setRGB(...NEVEL.map((x,i)=>x/255*D[i]),THREE.SRGBColorSpace);
    SU.uSt.value=l.ster*(1-.25*mh);sterren.visible=l.ster>0;if(l.ster>0){const d=draaiing(ms),a=d([1,0,0]),b=d([0,1,0]),e=d([0,0,1]);SU.uH.value.set(a[0],b[0],e[0],a[1],b[1],e[1],a[2],b[2],e[2]);}
    LU.uStad.value=l.stad;for(const m of steden)m.visible=S.nacht;}
  /* elk beeld. Zet je de klok om, dan loopt de zon in ±1 s naar zijn nieuwe plek; staat de tijd stil, dan gebeurt hier niets. dag = altijd daglicht (Landschap op Rustig, of hoog contrast) */
  function tick(dt,doel,dag,schaal=6){if(stapel){stapel.visible=S.aan&&!dag;U.uSch.value=schaal;}scene.fog.color.copy(FD);SU.uPx.value=renderer.getPixelRatio();LU.uVer.value.set(scene.fog.near,scene.fog.far);
    lucht.visible=S.aan&&!dag;/* achter het landschap altijd een dekkende kleur (na het dimvlak = de horizon). Zonder dat bleef het canvas doorzichtig waar een kabel of rand voor de lucht staat, en scheen de lichte pagina erdoor: spierwitte gebouwen in de nacht (Christian 1 jan) */renderer.setClearColor(FD,lucht.visible?1:0);if(!lucht.visible){dim.visible=sterren.visible=false;if(S.ms===S.ms){for(const m of steden)m.visible=false;S.ms=NaN;}return;}
    const t=S.vast===null?doel:S.vast;if(t===S.ms)return;const v=t-S.ms;if(!(Math.abs(v)>4*6e4)||rustig()||!(dt>0))zet(t);else zet(S.ms+v*Math.min(1,dt*4));}
  return {S,U,tick,stad,zet,lucht,dim,sterren,steden,lamp};}
/* het moment van vandaag dat bij de tijd in de app hoort (min = minuten lokale tijd, off = verschil met UTC): zelfde dag als de UDP in het tijdmenu */
export const moment=(min,off,nu=Date.now())=>Math.floor((nu+off*6e4)/864e5)*864e5+(min-off)*6e4;
