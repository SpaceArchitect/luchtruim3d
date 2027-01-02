/* Het reliëf (#54): het hoogteraster, de hoogte op een plek, de bolling van de aarde, en terr(): laat een materiaal het maaiveld volgen.
   Kent geen scène. Of het reliëf aanstaat en hoe hoog het getekend wordt, zet index.html in TU (terrSet). */
import * as THREE from 'three';
import {gx0,gn0,gx1,gn1,proj} from 'app/geo';
import {TGLSL,LCGLSL} from 'app/grondglsl';

/* #153 bolling van de aarde: CV[0] = hoeveel alles zakt per km² (0 = plat; index.html zet hem per frame), CV_GLSL = het bijbehorende stukje shader. zetBolling(true) één keer, vóór het eerste beeld. */
export const CV=new Float32Array(1);
export let CV_GLSL='';
export function zetBolling(aan){if(!aan)return;CV_GLSL='if(uCv[0]>0.0){vec3 cvU=viewMatrix[1].xyz;float cvY=dot(mvPosition.xyz,cvU),cvD=sqrt(max(0.0,dot(mvPosition.xyz,mvPosition.xyz)-cvY*cvY)),cvH=sqrt(max(cameraPosition.y,0.01)/uCv[0]);mvPosition.xyz-=cvU*uCv[0]*(cvD<cvH?cvD*cvD:cvH*(2.0*cvD-cvH));}'/* voorbij de horizon: raaklijn i.p.v. parabool, anders schuift verre zee (zonder dieptetest) over het land heen */;
THREE.ShaderChunk.common+='\nuniform float uCv[1];\n';THREE.ShaderChunk.project_vertex=THREE.ShaderChunk.project_vertex.replace('gl_Position = projectionMatrix * mvPosition;',CV_GLSL+'gl_Position = projectionMatrix * mvPosition;');
 for(const k in THREE.ShaderLib)THREE.ShaderLib[k].uniforms.uCv={value:CV};}

/* #18/#19 reliëf (epic Procedureel landschap, Christian 7 dec: 'glooiende landschappen'): hoogteraster heel NL uit Copernicus GLO-30 (data/relief.png,
   tools/build_relief.py, 250 m, 1,25 m per grijswaarde). Eén keer laden onder het laadscherm; daarna verschuift de GPU elk grondmateriaal (grond, bos, heide,
   zand, water, wegen, spoor, landingsbanen) in de vertex shader met de hoogte × EXAG, en geeft het een schaduw per pixel (licht uit het NW). Geen extra laag,
   geen extra pass, geen werk tijdens het vliegen. Zelfde raster op de CPU (terrM) voor 'grond raken' en labels. Uit in ⚙ Weergave → uTS = 0 (alles plat, zoals voorheen). */
export let TERR=null;
/* laadt het raster; lukt dat niet, dan blijft TERR leeg en is alles plat */
const punten=async u=>{const r=await fetch(u);if(!r.ok)return null;const bm=await createImageBitmap(await r.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'}),c=document.createElement('canvas');c.width=bm.width;c.height=bm.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(bm,0,0);return {W:c.width,H:c.height,px:x.getImageData(0,0,c.width,c.height).data};};
/* #19 (Christian 2 jan: 'een fijner raster, zodat de hoogte wél goed bepaald wordt'): Zuid-Limburg heeft zijn eigen raster van 90 m (data/relief-zl.png); met 250 m zaten toppen en dalen er tot 200 ft naast.
   FIJN = het vak in lengte en breedte (zelfde getallen in tools/build_relief.py). Het staat onder het landelijke raster in dezelfde textuur, dus geen extra textuur en geen extra lezing. Ontbreekt het, dan geldt overal het landelijke. */
const FIJN=[5.61,50.71,6.13,51.01];
export const laadRelief=async()=>{TERR=await (async()=>{try{const [A,B]=await Promise.all([punten('data/relief.png'),punten('data/relief-zl.png').catch(()=>null)]);if(!A)return null;
  const W=A.W,H=A.H,HT=H+(B?B.H+1:0),h=new Uint8Array(W*H),rgba=new Uint8Array(W*HT*4);rgba.set(A.px);for(let i=0;i<W*H;i++)h[i]=A.px[4*i];/* R = hoogte, G = duin, B = strand (#20) */let f=null;
  if(B){const fh=new Uint8Array(B.W*B.H),[x0,n0]=proj(FIJN[0],FIJN[1]),[x1,n1]=proj(FIJN[2],FIJN[3]),U=x=>(x-gx0)/(gx1-gx0),V=n=>1-(n-gn0)/(gn1-gn0);for(let j=0;j<B.H;j++)for(let i=0;i<B.W;i++)fh[j*B.W+i]=rgba[4*((H+1+j)*W+i)]=B.px[4*(j*B.W+i)];f={W:B.W,H:B.H,h:fh,u0:U(x0),v0:V(n1),u1:U(x1),v1:V(n0)};
    TU.uTP.value.set(f.u0,f.v0,f.u1,f.v1);TU.uTQ.value.set(.5/W,(H+1.5)/HT,(B.W-.5)/W,(H+.5+B.H)/HT);}
  TU.uTV.value=H/HT;for(let i=3;i<rgba.length;i+=4)rgba[i]=255;const tex=new THREE.DataTexture(rgba,W,HT,THREE.RGBAFormat,THREE.UnsignedByteType);
  tex.magFilter=tex.minFilter=THREE.LinearFilter;tex.generateMipmaps=false;tex.unpackAlignment=1;tex.needsUpdate=true;return {W,H,h,tex,step:1.25,f};}catch(e){console.warn('reliëf niet geladen',e);return null;}})();if(TERR){TU.uTH.value=TERR.tex;TU.uTI.value.set(1/TERR.W,1/TERR.H);}};
/* #124 A2: bodemmasker (LCM) → fijn grondraster; uLMD = rechthoek (x0,n0,x1,n1) waar de losse bodemvlakken niets tekenen (masker ∩ fijn raster), uLMB = maskervak (x0,n0,maat) */
export const LMU={uLMD:{value:new THREE.Vector4(0,0,-1,-1)},uLMB:{value:new THREE.Vector3(0,0,-1)},uLMT:{value:null}};
export const TU={uTH:{value:null},uTB:{value:new THREE.Vector4(gx0,gn0,gx1,gn1)},uTS:{value:0},uTK:{value:0},uTI:{value:new THREE.Vector2(1,1)},uTP:{value:new THREE.Vector4(2,2,3,3)},uTQ:{value:new THREE.Vector4()},uTV:{value:1}};
/* hoogte van het echte maaiveld (m), ook als het reliëf in ⚙ uit staat: voor AGL-grenzen uit de AIP (#19) */
export function terrM0(x,n){if(!TERR)return 0;const u=(x-gx0)/(gx1-gx0),v=1-(n-gn0)/(gn1-gn0);if(u<=0||u>=1||v<=0||v>=1)return 0;
  const F=TERR.f,fijn=F&&u>F.u0&&u<F.u1&&v>F.v0&&v<F.v1,T=fijn?F:TERR,fx=fijn?(u-F.u0)/(F.u1-F.u0)*(F.W-1):u*TERR.W-.5,fy=fijn?(v-F.v0)/(F.v1-F.v0)*(F.H-1):v*TERR.H-.5,i=Math.max(0,Math.min(T.W-2,Math.floor(fx))),j=Math.max(0,Math.min(T.H-2,Math.floor(fy))),a=fx-i,b=fy-j,H=T.h,W=T.W;/* zelfde keuze als terrT in grondglsl.js */
  const e=Math.min(1,Math.min(u,1-u,v,1-v)*60);/* rand van het raster zacht naar 0 (geen klif). Zelfde getal als terrE in grondglsl.js. 60 = heel Nederland heeft de echte hoogte; bij 40 zakte Zuid-Limburg mee (Vaalserberg 737 in plaats van 977 ft, #19) */
  return ((H[j*W+i]*(1-a)+H[j*W+i+1]*a)*(1-b)+(H[(j+1)*W+i]*(1-a)+H[(j+1)*W+i+1]*a)*b)*TERR.step*e;}

/* #19: een hoogte in ft AGL telt vanaf de grond. Snijdt lijnstukken (w = 2) of driehoeken (w = 3) door op een vast raster (vlakken 500 m, lijnen 250 m), zodat een grens in ft AGL het maaiveld kan volgen. Het raster ligt voor iedereen
   hetzelfde, dus buren delen dezelfde punten (geen kieren). Waar de grond onder 10 m blijft (lijnen: 3 m), verandert er niets. mee(y) = gaat een punt op die hoogte met de grond mee? Zo niet, dan blijft de vorm heel. K = getallen per hoekpunt: x, y, −noord, de rest wordt meegerekend. */
export function volgGrond(A,K,w,mee){const VG=w===2?.25:.5,uit=[],mix=(p,q,t)=>p.map((v,j)=>v+(q[j]-v)*t);
  const snij=(P,ax)=>{/* één vorm langs alle rasterlijnen van as ax; P blijft bol */let lo=1e9,hi=-1e9;for(const p of P){lo=Math.min(lo,p[ax]);hi=Math.max(hi,p[ax]);}const out=[];let rest=P;
    for(let k=Math.floor(lo/VG+1e-6)+1;k*VG<hi-1e-6;k++){const c=k*VG,L=[],R=[],n=rest.length;if(w===2){const [p,q]=rest,m=mix(p,q,(c-p[ax])/(q[ax]-p[ax]));if(p[ax]<q[ax]){out.push([p,m]);rest=[m,q];}else{out.push([m,q]);rest=[p,m];}continue;}
      for(let i=0;i<n;i++){const p=rest[i],q=rest[(i+1)%n],a=p[ax]<=c,b=q[ax]<=c;(a?L:R).push(p);if(a!==b){const m=mix(p,q,(c-p[ax])/(q[ax]-p[ax]));L.push(m);R.push(m);}}
      if(L.length>2)out.push(L);rest=R;if(R.length<3)break;}
    if(rest.length>=w)out.push(rest);return out;};
  for(let i=0;i<A.length;i+=K*w){const T=[];for(let j=0;j<w;j++)T.push(Array.from(A.subarray(i+j*K,i+j*K+K)));const X=T.map(p=>p[0]),N=T.map(p=>-p[2]);
    const D=!T.some(p=>mee(p[1]))||terrMax(Math.min(...X),Math.min(...N),Math.max(...X),Math.max(...N))<(w===2?3:10)?[T]:snij(T,0).flatMap(P=>snij(P,2));
    for(const P of D)for(let j=w-1;j<P.length;j++)for(const p of w===2?P:[P[0],P[j-1],P[j]])for(const v of p)uit.push(v);}
  return new Float32Array(uit);}

/* hoogste punt (m) in een rechthoek, naar boven afgerond, uit een grof raster (vakken van 16×16 punten); voor het overslaan van bomen buiten beeld (#198) */
let GROF=null;
export function terrMax(x0,n0,x1,n1){if(!TERR)return 0;const W=TERR.W,H=TERR.H,Q=16,w=Math.ceil(W/Q),h=Math.ceil(H/Q);if(!GROF){GROF=new Uint8Array(w*h);for(let j=0;j<H;j++)for(let i=0;i<W;i++){const k=(j/Q|0)*w+(i/Q|0);if(TERR.h[j*W+i]>GROF[k])GROF[k]=TERR.h[j*W+i];}
    const F=TERR.f;if(F)for(let j=0;j<F.H;j++)for(let i=0;i<F.W;i++){const k=Math.floor((F.v0+(F.v1-F.v0)*j/(F.H-1))*H/Q)*w+Math.floor((F.u0+(F.u1-F.u0)*i/(F.W-1))*W/Q);if(F.h[j*F.W+i]>GROF[k])GROF[k]=F.h[j*F.W+i];}}
  const I=x=>(x-gx0)/(gx1-gx0)*W/Q,J=n=>(1-(n-gn0)/(gn1-gn0))*H/Q,c=(v,m)=>Math.max(0,Math.min(m-1,Math.floor(v)));let m=0;for(let j=c(J(n1)-.1,h);j<=c(J(n0)+.1,h);j++)for(let i=c(I(x0)-.1,w);i<=c(I(x1)+.1,w);i++)m=Math.max(m,GROF[j*w+i]);return m*TERR.step;}

export const TERR_MATS=new Set();
export function terr(mat,shade=true,lcSet){if(lcSet&&mat)mat.userData.lc=lcSet;if(!TERR||!mat||mat.userData.terr||mat.isShaderMaterial||mat.isSpriteMaterial||mat.isPointsMaterial)return mat;const lc=shade?(mat.userData.lc||0):0;mat.userData.terr=1;TERR_MATS.add(mat);
  /* landbedekking (bos, heide, zand, water, wegen) schrijft geen diepte en heeft weinig hoekpunten: tussen twee hoekpunten zou de heuvel erdoorheen steken.
     Ze worden direct na de grond getekend (renderOrder < 0), dus zonder dieptetest liggen ze altijd óp het reliëf; alles daarna (toestel, luchtruim) toetst nog wel. */
  if(mat.depthWrite===false&&!mat.transparent&&(mat.userData.lc||mat.userData.noTree))mat.depthTest=false;/* alleen landbedekking; veldiconen e.d. houden hun dieptetest (Christian 8 dec: Malden-cirkel lag over het zweefvliegtuig) */
  const lcm=mat.userData.lcm||([1,2,3,5].includes(mat.userData.lc)&&mat.depthWrite===false?mat.userData.lc:0);/* #124 A2: vlak dat in het bodemmasker staat */
  mat.onBeforeCompile=s=>{Object.assign(s.uniforms,TU);if(lcm&&shade)Object.assign(s.uniforms,LMU);
    s.vertexShader=TGLSL+'\nvarying vec2 vTW;\n'+s.vertexShader.replace('#include <project_vertex>',`vec4 mvPosition=vec4(transformed,1.0);
#ifdef USE_INSTANCING
mvPosition=instanceMatrix*mvPosition;
#endif
vec4 tw4=modelMatrix*mvPosition;vTW=tw4.xz;tw4.y+=terrH(tw4.xz);mvPosition=viewMatrix*tw4;${CV_GLSL}gl_Position=projectionMatrix*mvPosition;`);
    if(shade&&lcm)s.fragmentShader='uniform vec4 uLMD;\n'+s.fragmentShader.replace('void main() {','void main() {\nif(vTW.x>uLMD.x&&vTW.x<uLMD.z&&-vTW.y>uLMD.y&&-vTW.y<uLMD.w)discard;');
    if(shade)s.fragmentShader=TGLSL+(lc?'\n#define LC '+lc+'\n'+LCGLSL:'')+'\nvarying vec2 vTW;\n'+s.fragmentShader.replace('#include <opaque_fragment>',(lc?'outgoingLight=lcDetail(outgoingLight,vTW,1.0/gl_FragCoord.w);\n':'')+'outgoingLight*=terrShade(vTW);\n#include <opaque_fragment>');};
  mat.customProgramCacheKey=()=>'terr'+(shade?1:0)+'lc'+lc+'m'+(shade?lcm:0);mat.needsUpdate=true;return mat;}
