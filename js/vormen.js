/* 3D-vormen van het landschap (#54): linten, bomen, huizen, bruggen, herkenningspunten en gebouwen, plus het samenvoegen tot weinig tekenopdrachten. Maakt alleen geometrie en losse groepen; plaatsen, schalen en in de scène zetten doet index.html. */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/* #151 (Christian 21 dec: 'meer of mooiere objecten: realistische bomen, huizen'): twee tekenopdrachten. Dichtbij (± 3 km): naaldboom in drie lagen met stam, loofboom met bolle kroon en stam,
   huizen per twee met muren en zadeldak. Verder weg: dezelfde plekken als eenvoudige vorm (13 hoekpunten: spitse of bolle kroon, huis met muur en schilddak). Elke soort is een andere stand van
   dezelfde hoekpunten; de vertex shader kiest per cel. Licht zit ingebakken (sh), dus geen lichtberekening op de telefoon. */
export const VL=new THREE.Vector3(-.55,.6,.58).normalize();
export const treeSets=(sets)=>{/* sets = 3 × [ [driehoek(3×[x,y,z]), deel(0 stam/muur,1 kroon/dak)] … ] → pA/pB/pC + sh (licht per soort) + pt (deel per soort) */
  const n=Math.max(...sets.map(q=>q.length)),g=new THREE.InstancedBufferGeometry(),SH=new Float32Array(n*9),PT=new Float32Array(n*9),a=new THREE.Vector3(),b=new THREE.Vector3();
  sets.forEach((T,k)=>{const P=new Float32Array(n*9);T.forEach(([t,part,soft],i)=>{a.set(t[1][0]-t[0][0],t[1][1]-t[0][1],t[1][2]-t[0][2]);b.set(t[2][0]-t[0][0],t[2][1]-t[0][1],t[2][2]-t[0][2]);a.cross(b).normalize();
      for(let v=0;v<3;v++){P.set(t[v],i*9+v*3);const N=soft?b.set(t[v][0],t[v][1]-soft,t[v][2]).normalize():a;SH[(i*3+v)*3+k]=.62+.5*Math.max(0,N.dot(VL))+(part&&k<2?.12*(t[v][1]-.5):0);PT[(i*3+v)*3+k]=part;}});
    g.setAttribute(['position','pB','pC'][k],new THREE.BufferAttribute(P,3));});
  g.setAttribute('sh',new THREE.BufferAttribute(SH,3));g.setAttribute('pt',new THREE.BufferAttribute(PT,3));return g;};
/* #198: het raster van N×N bomen ligt in blokken van B×B: instantie = (volgnummer van het blok, plek in het blok). Welk blok dat is, staat in uBl (js/bos.js), dus blokken buiten beeld kosten niets */
export const treeCells=(g,N,B)=>{const M=N/B;g.userData.blok=[N,B,M];g.instanceCount=N*N;const c=new Float32Array(2*N*N);for(let b=0,k=0;b<M*M;b++)for(let i=0;i<B*B;i++){c[k++]=b;c[k++]=i;}g.setAttribute('aCell',new THREE.InstancedBufferAttribute(c,2));return g;};
/* #198: driehoeken van een groot vlak per vak bij elkaar zetten (raster over het vlak, vakken van ±17 km), zodat de boskaart alleen de vakken in de buurt hoeft te tekenen. Zelfde plaatje: één kleur per vlak. userData.vak = [begin, aantal, omtrek] per vak */
export function perVak(g){const p=g.attributes.position,a=p.array,T=p.count/3;if(g.userData.vak||g.index||g.attributes.color||T<800)return g;for(const k of ['uv','normal'])g.deleteAttribute(k)/* egale kleur: niet nodig, scheelt meer dan de helft van het geheugen */;let x0=1e9,z0=1e9,x1=-1e9,z1=-1e9;for(let i=0;i<a.length;i+=3){x0=Math.min(x0,a[i]);x1=Math.max(x1,a[i]);z0=Math.min(z0,a[i+2]);z1=Math.max(z1,a[i+2]);}
  const D=Math.max(2,Math.min(16,Math.round(Math.max(x1-x0,z1-z0)/17)));const q=(v,o,w)=>Math.min(D-1,Math.floor((v-o)/(w||1)*D)),K=new Uint8Array(T),n=new Uint32Array(D*D+1);for(let t=0;t<T;t++){const i=t*9,k=q((a[i]+a[i+3]+a[i+6])/3,x0,x1-x0)+D*q((a[i+2]+a[i+5]+a[i+8])/3,z0,z1-z0);K[t]=k;n[k+1]++;}
  for(let k=0;k<D*D;k++)n[k+1]+=n[k];const at=n.slice(),out=new Float32Array(a.length),box=[...Array(D*D)].map(()=>new THREE.Box3());const V=new THREE.Vector3();
  for(let t=0;t<T;t++){const k=K[t];out.set(a.subarray(t*9,t*9+9),at[k]++*9);for(let v=0;v<9;v+=3)box[k].expandByPoint(V.set(a[t*9+v],a[t*9+v+1],a[t*9+v+2]));}
  g.setAttribute('position',new THREE.BufferAttribute(out,3));g.userData.vak=box.map((b,k)=>[n[k]*3,(n[k+1]-n[k])*3,b]).filter(v=>v[1]);return g;}
export const ringP=(n,r,y,o=0)=>[...Array(n)].map((_,i)=>[Math.cos((i+o)/n*2*Math.PI)*r,y,-Math.sin((i+o)/n*2*Math.PI)*r]);
export const coneT=(n,r,y0,y1,part,o=0,soft)=>{const R=ringP(n,r,y0,o);return R.map((p,i)=>[[p,R[(i+1)%n],[0,y1,0]],part,soft]);};
export const tubeT=(n,r0,r1,y0,y1,part,soft,o=0)=>{const A=ringP(n,r0,y0,o),B=ringP(n,r1,y1,o),T=[];for(let i=0;i<n;i++){const k=(i+1)%n;T.push([[A[i],A[k],B[k]],part,soft],[[A[i],B[k],B[i]],part,soft]);}return T;};
export const houseT=(ox,oz,w,l)=>{const x0=ox-w/2,x1=ox+w/2,z0=oz-l/2,z1=oz+l/2,h=.52,T=[],q=(a,b,c,d,p)=>T.push([[a,b,c],p],[[a,c,d],p]);/* nok langs z */
  q([x0,0,z0],[x0,0,z1],[x0,h,z1],[x0,h,z0],0);q([x1,0,z1],[x1,0,z0],[x1,h,z0],[x1,h,z1],0);q([x0,0,z1],[x1,0,z1],[x1,h,z1],[x0,h,z1],0);q([x1,0,z0],[x0,0,z0],[x0,h,z0],[x1,h,z0],0);
  T.push([[[x0,h,z1],[x1,h,z1],[ox,1,z1]],0],[[[x1,h,z0],[x0,h,z0],[ox,1,z0]],0]);q([x0,h,z0],[x0,h,z1],[ox,1,z1],[ox,1,z0],1);q([x1,h,z1],[x1,h,z0],[ox,1,z0],[ox,1,z1],1);return T;};
export const blobT=n=>{const y=.55,R=[[.3,.27],[.5,.5],[.4,.79]].map(([r,h],q)=>ringP(n,r,h,q*.5).map(([x,w,z],i)=>{const k=1+.13*Math.sin(i*2.4+q*1.7);return [x*k,w+.03*Math.sin(i*3.1+q),z*k];})),T=[];
  for(let q=0;q<2;q++)for(let i=0;i<n;i++){const k=(i+1)%n,A=R[q],B=R[q+1];T.push([[A[i],A[k],B[i]],1,y],[[A[k],B[k],B[i]],1,y]);}for(let i=0;i<n;i++)T.push([[R[2][i],R[2][(i+1)%n],[0,1,0]],1,y]);return T;};/* 22 dec (Christian: 'bomen wat blokkerig'): drie licht onregelmatige ringen, zacht belicht */
/* #74 (Christian 5 dec: 'ik mis de Noordzee en Waddenzee'): zee als water, één mesh onder het binnenwater (data/zee.txt, Natural Earth 10m, tools/build_sea.py) */
/* #153: grote driehoeken (zee) opdelen tot zijden ≤ max km, anders buigt het midden niet mee */
export function cvSplit(g,max){g=g.index?g.toNonIndexed():g;const p=g.attributes.position.array,out=[],st=[];for(let i=0;i<p.length;i+=9)st.push([p[i],p[i+2],p[i+3],p[i+5],p[i+6],p[i+8]]);
 while(st.length){const t=st.pop(),d=[[0,1],[1,2],[2,0]].map(([a,b])=>Math.hypot(t[a*2]-t[b*2],t[a*2+1]-t[b*2+1])),m=d.indexOf(Math.max(...d));if(d[m]<=max){out.push(t[0],0,t[1],t[2],0,t[3],t[4],0,t[5]);continue;}
  const a=m,b=(m+1)%3,c=(m+2)%3,x=(t[a*2]+t[b*2])/2,z=(t[a*2+1]+t[b*2+1])/2;st.push([t[a*2],t[a*2+1],x,z,t[c*2],t[c*2+1]],[x,z,t[b*2],t[b*2+1],t[c*2],t[c*2+1]]);}
 const q=new THREE.BufferGeometry();q.setAttribute('position',new THREE.Float32BufferAttribute(out,3));return q;}
export function ribbonGeo(P,w,y){const pos=[],idx=[];for(let i=0;i<P.length;i++){const a=P[Math.max(0,i-1)],b=P[Math.min(P.length-1,i+1)];let dx=b[0]-a[0],dy=b[1]-a[1];const L=Math.hypot(dx,dy)||1;dx/=L;dy/=L;
  const nx=-dy*w/2,ny=dx*w/2;pos.push(P[i][0]+nx,y,-(P[i][1]+ny),P[i][0]-nx,y,-(P[i][1]-ny));if(i)idx.push(2*i-2,2*i-1,2*i,2*i-1,2*i+1,2*i);}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);return g;}
/* 4 dec (#5, stotter A55): ±1800 draw calls per frame (desktop, regio). Vaste stukken landschap zonder eigen gedrag (vlakken, spoor, hoogspanning, wegen/water, bovenrand ENR 5.5)
   per materiaal en renderOrder samenvoegen tot één object: zelfde beeld, veel minder draw calls. Alleen zichtbare Mesh/Line zonder userData, zonder kinderen, niet instanced, zonder textuur
   (userData = pickbaar of getest per stuk). Vangnet d_draw_calls. */
export function mergeStatic(par){const B=new Map();
  for(const o of par.children){if(!o.visible||o.children.length||o.isInstancedMesh||Object.keys(o.userData).length||!(o.isMesh||o.isLine)||Array.isArray(o.material)||o.material.map)continue;
    const k=(o.isMesh?'M':'L')+'|'+o.material.uuid+'|'+o.renderOrder;o.updateMatrix();if(!B.has(k))B.set(k,[]);B.get(k).push([o,o.matrix]);}
  for(const it of B.values()){if(it.length<2)continue;for(const [o] of it)par.remove(o);par.add(mergedObj(it));}}
export function mergedObj(it){const o0=it[0][0],V=new THREE.Vector3();let obj;/* it = [[object, matrix t.o.v. de nieuwe ouder]], allemaal zelfde soort, materiaal en renderOrder */
  if(o0.isMesh){const gs=it.map(([o,M])=>{let g=new THREE.BufferGeometry();g.setAttribute('position',o.geometry.attributes.position);if(o.material.vertexColors&&o.geometry.attributes.color)g.setAttribute('color',o.geometry.attributes.color);if(o.geometry.index)g.setIndex(o.geometry.index);g=g.index?g.toNonIndexed():g.clone();return g.applyMatrix4(M);});
    obj=new THREE.Mesh(mergeGeometries(gs),o0.material);}
  else{const P=[];for(const [o,M] of it){const a=o.geometry.attributes.position,ix=o.geometry.index,n=ix?ix.count:a.count,pt=i=>V.fromBufferAttribute(a,ix?ix.getX(i):i).applyMatrix4(M).clone();
      if(o.isLineSegments)for(let i=0;i+1<n;i+=2)P.push(pt(i),pt(i+1));else{for(let i=0;i+1<n;i++)P.push(pt(i),pt(i+1));if(o.isLineLoop&&n>2)P.push(pt(n-1),pt(0));}}
    obj=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(P),o0.material);if(o0.material.isLineDashedMaterial)obj.computeLineDistances();}
  obj.renderOrder=o0.renderOrder;obj.userData.merged=it.length;return obj;}
/* 4 dec (#5): een 3D-herkenningspunt (gebouw, brug) bestond uit 5–15 losse meshes + randlijnen (elk een draw call). Plat slaan tot één object per materiaal binnen de groep;
   de groep zelf (positie, schaal per afstand in lmMinSize) blijft. Alleen als niets erin eigen gedrag heeft (userData) of onzichtbaar is. */
export function flattenGroup(g){g.updateMatrixWorld(true);const inv=g.matrixWorld.clone().invert(),B=new Map();let ok=true;
  g.traverse(o=>{if(o===g||(!o.isMesh&&!o.isLine)){if(o!==g&&(Object.keys(o.userData).length||!o.visible))ok=false;return;}
    if(!o.visible||o.isInstancedMesh||Object.keys(o.userData).length||Array.isArray(o.material)||o.material.map){ok=false;return;}
    const k=(o.isMesh?'M':'L')+'|'+o.material.uuid+'|'+o.renderOrder;if(!B.has(k))B.set(k,[]);B.get(k).push([o,new THREE.Matrix4().multiplyMatrices(inv,o.matrixWorld)]);});
  if(!ok)return;const out=[...B.values()].map(mergedObj);g.clear();for(const o of out)g.add(o);}
export function vcGeo(parts){return mergeGeometries(parts.map(([g,c])=>{g=g.index?g.toNonIndexed():g;g.computeVertexNormals();const N=g.attributes.normal,n=N.count,C=new Float32Array(n*3),k=new THREE.Color(c);for(let i=0;i<n;i++){const s=.66+.42*Math.max(0,-.55*N.getX(i)*.99+.6*N.getY(i)+.58*N.getZ(i));C.set([k.r*s,k.g*s,k.b*s],i*3);}for(const a of Object.keys(g.attributes))if(a!=='position')g.deleteAttribute(a);g.setAttribute('color',new THREE.BufferAttribute(C,3));return g;}));}
export const lmCyl=(r0,r1,y0,y1,c,n=8,x=0,z=0)=>[new THREE.CylinderGeometry(r0,r1,y1-y0,n,1,false).translate(x,(y0+y1)/2,z),c],lmBox=(w,h,l,x,y,z,c)=>[new THREE.BoxGeometry(w,h,l).translate(x,y+h/2,z),c];
/* vormen: y in delen van de hoogte (0–1), x/z in km (stadion: x/z in delen van breedte/lengte) */
export const LMK_VORM={
  M:()=>{const P=[lmCyl(.0031,.0056,0,.74,0x8a6248),lmCyl(.0066,.0066,.26,.29,0xd9d4c8),lmCyl(.0008,.0036,.74,.92,0x3c4a3f)];for(let k=0;k<4;k++){const g=new THREE.BoxGeometry(.0026,.0135,.0005).translate(.0008,.0072,0).rotateZ(k*Math.PI/2+.5);g.scale(1,36,1).translate(0,.8,.0046);P.push([g,0xf0ebdf]);}return P;},
  W:()=>[lmCyl(.004,.0055,0,.66,0xb08a6a),lmCyl(.0085,.006,.62,.7,0x9a7355),lmCyl(.0085,.0085,.7,.9,0xc4a07e),lmCyl(.0005,.0095,.9,1,0x55636a)],
  V:()=>[lmCyl(.0052,.0066,0,.3,0xc0392b),lmCyl(.0045,.0052,.3,.58,0xf2f2ee),lmCyl(.0038,.0045,.58,.82,0xc0392b),lmCyl(.0055,.0055,.82,.84,0x3a3f45),lmCyl(.003,.003,.84,.94,0xffe9a8),lmCyl(.0004,.004,.94,1,0x3a3f45)],
  C:()=>[lmCyl(.0055,.008,0,.82,0xd8d6d0),lmCyl(.005,.0055,.82,.88,0xc0453a),lmCyl(.0048,.005,.88,.94,0xf2f2ee),lmCyl(.0045,.0048,.94,1,0xc0453a)],
  K:()=>{const p=[];for(let i=0;i<=6;i++){const t=i/6;p.push(new THREE.Vector2(.03+.022*Math.pow(2*t-1,2)*(t<.5?1.1:.45),t));}return [[new THREE.LatheGeometry(p,14),0xc9c8c2],[new THREE.CylinderGeometry(.03,.03,.02,14).translate(0,.93,0),0x7d807e]];},
  S:()=>{const P=[lmBox(.52,.05,.62,0,0,0,0x4f9d4f)];for(const q of [-1,1]){P.push(lmBox(.2,.75,1,q*.4,0,0,0xaab0b6),lmBox(.6,.75,.17,0,0,q*.415,0xaab0b6),lmBox(.24,.12,1.02,q*.39,.88,0,0xe6e9ec),lmBox(.56,.12,.2,0,.88,q*.41,0xe6e9ec),lmBox(.05,.6,.62,q*.28,.1,0,0x7f8890));}return P;},
  H:()=>[lmBox(.03,.93,.024,0,0,0,0xaeb7bf),lmBox(.0305,.02,.0245,0,.3,0,0x6d7a86),lmBox(.0305,.02,.0245,0,.5,0,0x6d7a86),lmBox(.0305,.02,.0245,0,.7,0,0x6d7a86),lmBox(.016,.07,.013,0,.93,0,0x7d8790)],
  T:()=>[lmBox(.016,.62,.016,0,0,0,0xa98767),lmBox(.0175,.03,.0175,0,.6,0,0xcbb294),lmCyl(.0055,.007,.63,.76,0xa98767),lmCyl(.0003,.0065,.76,1,0x5d6f6c),lmBox(.02,.2,.05,0,0,-.032,0xa98767),[new THREE.CylinderGeometry(.012,.012,.05,3).rotateX(Math.PI/2).scale(1,8,1).translate(0,.24,-.032),0x6a6f73]]};
/* #179 (Christian 26 dec: 'geen bruine lijnen meer, ieder obstakel een mooie visual'): één vorm per soort obstakel uit ENR 5.4. Hoogte 1 = de top; breedte in km, net als LMK_VORM. De vorm is een illustratie, plek en hoogte komen uit de AIP. */
const RW=[0xc0392b,0xf2f2ee],band=(r0,r1,y0,y1,n,z=6)=>Array.from({length:n},(_,i)=>{const a=i/n,b=(i+1)/n,R=t=>r0+(r1-r0)*t;return lmCyl(R(b),R(a),y0+(y1-y0)*a,y0+(y1-y0)*b,RW[i%2],z);});
export const OB_VORM={
  schoorsteen:LMK_VORM.C,gebouw:LMK_VORM.H,kerk:LMK_VORM.T,
  mast:()=>[...band(.0075,.0045,0,1,9),lmCyl(.011,.011,.62,.645,0xe6e9ec),lmCyl(.0095,.0095,.8,.825,0xe6e9ec),lmBox(.022,.02,.018,0,0,0,0xaab0b6)],/* #181 (Christian 28 dec, Antenne Venlo): met .0022 was een mast van ver 1 pixel breed, rood en wit liepen dan samen tot een bruine streep */
  toren:()=>[lmCyl(.0045,.0075,0,.6,0xc9c8c2,10),lmCyl(.0125,.0095,.6,.63,0x9aa3ab,12),lmCyl(.0125,.0125,.63,.66,0xe6e9ec,12),lmCyl(.0085,.0085,.66,.7,0x7d8790,12),...band(.0028,.001,.7,1,5)],
  verkeerstoren:()=>[lmCyl(.0045,.006,0,.8,0xe6e9ec,10),lmCyl(.012,.007,.8,.85,0xaab0b6,12),lmCyl(.0125,.012,.85,.91,0x3f5566,12),lmCyl(.009,.0115,.91,.94,0xe6e9ec,12),lmCyl(.0005,.001,.94,1,0xc0392b,5)],
  kraan:()=>{const g=0xe0a91b;return [lmCyl(.0022,.0022,0,.9,g,4),lmBox(.012,.02,.012,0,0,0,0x8f959b),lmBox(.055,.022,.003,.0185,.86,0,g),lmBox(.009,.05,.005,-.012,.82,0,0x6d7a86),lmCyl(.0004,.0022,.88,1,g,4),lmCyl(.0004,.0004,.5,.86,0x3a3f45,4,.034),lmBox(.005,.03,.005,.034,.47,0,0x6d7a86)];},
  hoogspanningslijn:()=>[...[-1,1].flatMap(a=>[-1,1].map(b=>{const [g,c]=lmCyl(.0006,.0009,0,.8,0x7c8894,4),P=g.attributes.position;for(let i=0;i<P.count;i++){const t=1-P.getY(i)/.8*.85;P.setX(i,P.getX(i)+a*.007*t);P.setZ(i,P.getZ(i)+b*.007*t);}return [g,c];})),lmCyl(.0004,.0014,.8,1,0x7c8894,4),lmBox(.034,.014,.0016,0,.72,0,0x7c8894),lmBox(.024,.014,.0016,0,.86,0,0x7c8894)],
  platform:()=>[...[[-1,-1],[1,-1],[0,1]].map(([a,b])=>lmCyl(.0022,.0022,0,1,0xd8b23a,6,a*.015,b*.013)),lmBox(.04,.09,.036,0,.24,0,0x9aa3ab),lmBox(.018,.1,.014,-.006,.33,-.004,0xe6e9ec)],
  brug:()=>[lmBox(.006,.75,.004,0,0,-.012,0x9fc4d8),lmBox(.006,.75,.004,0,0,.012,0x9fc4d8),lmBox(.006,.03,.028,0,.72,0,0x9fc4d8),lmBox(.005,.27,.01,0,.73,0,0x9fc4d8)]};
// herkenningspunten als kleine 3D-modellen (breedte aangedikt, hoogte op ware schaal × overdrijving)
export const LM={
  'Evoluon':{icon:'🛸',build:g=>{// Ø 77 m, schotel op betonnen V-poten (ware maat; wordt gelijkmatig geschaald)
    const m=new THREE.MeshBasicMaterial({color:0xe8e8ea}),c=new THREE.MeshBasicMaterial({color:0xa9adb3});
    const low=new THREE.Mesh(new THREE.CylinderGeometry(.0385,.02,.008,40),m);low.position.y=.012;g.add(low);
    const d=new THREE.Mesh(new THREE.SphereGeometry(.0385,32,10,0,Math.PI*2,0,Math.PI/2),m);d.scale.y=.32;d.position.y=.016;g.add(d);
    for(let k=0;k<3;k++){const a=k*2*Math.PI/3,l=new THREE.Mesh(new THREE.BoxGeometry(.004,.012,.004),c);l.position.set(Math.cos(a)*.018,.006,Math.sin(a)*.018);g.add(l);}}},
  'Amercentrale':{icon:'🏭',build:g=>{const W=new THREE.MeshBasicMaterial({color:0xe6e6e2}),R=new THREE.MeshBasicMaterial({color:0xc0453a}),G=new THREE.MeshBasicMaterial({color:0x8f969e}),K=new THREE.MeshBasicMaterial({color:0x9a9e98,side:THREE.DoubleSide});
    // fabriekshal 85 m
    const b=new THREE.Mesh(new THREE.BoxGeometry(.26,.085,.13),G);b.position.set(-.02,.0425,0);g.add(b);
    // koeltoren 130 m (hyperboloïde, open boven)
    const pts=[];for(let i=0;i<=10;i++){const t=i/10;pts.push(new THREE.Vector2(.06+.04*Math.pow(2*t-1,2)*(t<.5?1.1:.55),.13*t));}
    const k=new THREE.Mesh(new THREE.LatheGeometry(pts,28),K);k.position.set(.1,0,-.09);g.add(k);
    // schoorsteen 176 m met rood-witte toptekening
    const c=new THREE.Mesh(new THREE.CylinderGeometry(.011,.016,.176,14),W);c.position.set(.16,.088,.035);g.add(c);
    for(const y of [.150,.168]){const r=new THREE.Mesh(new THREE.CylinderGeometry(.0115,.0125,.008,14),R);r.position.set(.16,y,.035);g.add(r);}}},
  'Sint-Janskathedraal':{icon:'⛪',build:g=>{// ±115 m lang, toren 73 m aan de westkant, kruisvorm met vieringtoren
    const w=new THREE.MeshBasicMaterial({color:0xc2a27a}),r=new THREE.MeshBasicMaterial({color:0x5f7378});
    const prism=(len,wd,h)=>{const p=new THREE.CylinderGeometry(wd/Math.sqrt(3),wd/Math.sqrt(3),len,3);p.rotateX(Math.PI/2);p.rotateZ(Math.PI/2);p.scale(1,h/(wd*.5),1);return p;};
    const nave=new THREE.Mesh(new THREE.BoxGeometry(.03,.024,.115),w);nave.position.y=.012;g.add(nave);
    const nr=new THREE.Mesh(prism(.115,.03,.014),r);nr.position.y=.024+.0035;g.add(nr);
    const tr=new THREE.Mesh(new THREE.BoxGeometry(.062,.024,.024),w);tr.position.set(0,.012,-.01);g.add(tr);
    const trr=new THREE.Mesh(prism(.062,.024,.012),r);trr.rotation.y=Math.PI/2;trr.position.set(0,.024+.003,-.01);g.add(trr);
    const t=new THREE.Mesh(new THREE.BoxGeometry(.016,.058,.016),w);t.position.set(0,.029,.06);g.add(t);
    const sp=new THREE.Mesh(new THREE.ConeGeometry(.011,.015,4),r);sp.rotation.y=Math.PI/4;sp.position.set(0,.0655,.06);g.add(sp);
    const ct=new THREE.Mesh(new THREE.ConeGeometry(.005,.02,6),r);ct.position.set(0,.04,-.01);g.add(ct);}},
  'Philips Stadion':{icon:'🏟️',build:g=>{// #114 (Christian 9 dec: 'herkenbaar als bijzonder gebouw'): ±210 × 160 m, gesloten rechthoekige kom, vier tribunes met rode stoelen,
    // licht overkapping rondom, grijze buitengevel, groen veld met witte lijnen; ±30 m hoog. Lowpoly, MeshBasic (geen licht nodig)
    const R=new THREE.MeshBasicMaterial({color:0xc8102e}),G=new THREE.MeshBasicMaterial({color:0x8d949b}),W=new THREE.MeshBasicMaterial({color:0xd5d9de}),F=new THREE.MeshBasicMaterial({color:0x3f9b46}),L=new THREE.MeshBasicMaterial({color:0xffffff});
    const B=(m,sx,sy,sz,x,y,z,rx=0,rz=0)=>{const o=new THREE.Mesh(new THREE.BoxGeometry(sx,sy,sz),m);o.position.set(x,y,z);o.rotation.set(rx,0,rz);g.add(o);return o;};
    B(F,.105,.002,.068,0,.001,0);for(const z of [-.033,.033])B(L,.105,.0025,.0015,0,.0015,z);for(const x of [-.052,0,.052])B(L,.0015,.0025,.068,x,.0015,0);
    // tribunes: schuin oplopend (rood) + buitengevel (grijs) + dak (licht)
    for(const s of [-1,1]){B(R,.2,.003,.05,0,.014,s*.06,s*.55);B(G,.21,.03,.006,0,.015,s*.082);B(W,.21,.003,.022,0,.031,s*.074);
      B(R,.05,.003,.13,s*.083,.014,0,0,-s*.55);B(G,.006,.03,.17,s*.106,.015,0);B(W,.022,.003,.17,s*.098,.031,0);}}},
  'Efteling':{icon:'🏰',build:()=>{}},/* #117: het park zelf staat in eftGroup, op ware grootte */
  'Stuw en brug Grave':{icon:'🌉',build:g=>{// brug N324 (N-Z) over de Maas met stuw (20 jukken) en sluis ernaast
    const d=new THREE.MeshBasicMaterial({color:0x5b6168}),p=new THREE.MeshBasicMaterial({color:0x9aa1a8});
    const deck=new THREE.Mesh(new THREE.BoxGeometry(.06,.012,.42),d);deck.position.y=.02;g.add(deck);
    for(let i=0;i<7;i++){const q=new THREE.Mesh(new THREE.BoxGeometry(.09,.02,.016),p);q.position.set(0,.01,-.18+i*.06);g.add(q);}
    const s=new THREE.Mesh(new THREE.BoxGeometry(.05,.006,.16),new THREE.MeshBasicMaterial({color:0xd8dde2}));s.position.set(.1,.003,.12);g.add(s);}},
  'Westpoint':{icon:'🏢',build:g=>{// woontoren 142 m, hoogste van Brabant
    const t=new THREE.Mesh(new THREE.BoxGeometry(.035,.142,.035),new THREE.MeshBasicMaterial({color:0x7d8c99}));t.position.y=.071;g.add(t);}},
  'Eusebiuskerk':{icon:'⛪',build:g=>LM['Grote Kerk Breda'].build(g)},// Arnhem, toren ±93 m (Wikipedia); silhouet van de Grote Kerk Breda (±97 m)
  'Grote Kerk Breda':{icon:'⛪',build:g=>{// toren 97 m
    const m=new THREE.MeshBasicMaterial({color:0xb79b78}),r=new THREE.MeshBasicMaterial({color:0x6d7f7a});
    const nave=new THREE.Mesh(new THREE.BoxGeometry(.03,.025,.09),m);nave.position.set(0,.0125,.06);g.add(nave);
    const t=new THREE.Mesh(new THREE.BoxGeometry(.022,.065,.022),m);t.position.y=.0325;g.add(t);
    const sp=new THREE.Mesh(new THREE.ConeGeometry(.014,.032,8),r);sp.position.y=.081;g.add(sp);}},
  'ASML Veldhoven':{icon:'🔬',build:g=>{// campus De Run: grote witte/blauwe hallen ±400×300 m, ±30 m hoog
    const w=new THREE.MeshBasicMaterial({color:0xf1f3f6}),b=new THREE.MeshBasicMaterial({color:0x2b5fa8}),gl=new THREE.MeshBasicMaterial({color:0x8fb3d9}),dg=new THREE.MeshBasicMaterial({color:0x1d3f73})/* #114: toren donkerblauw glas */;
    for(const [x,z,sx,sz,h,m] of [[-.12,-.06,.16,.1,.028,w],[.06,-.08,.18,.09,.032,w],[-.1,.08,.12,.12,.024,w],[.08,.07,.14,.11,.03,w],[0,0,.05,.05,.045,gl]]){const k=new THREE.Mesh(new THREE.BoxGeometry(sx,h,sz),m);k.position.set(x,h/2,z);g.add(k);}
    const band=new THREE.Mesh(new THREE.BoxGeometry(.181,.006,.091),b);band.position.set(.06,.026,-.08);g.add(band);
    // ASML-toren (gebouw 8), 82,6 m, 20 verdiepingen (Skyscraper Center), ±70 m O / 55 m Z van het campusmidden
    const tw=new THREE.Mesh(new THREE.BoxGeometry(.03,.0826,.03),dg);tw.position.set(.069,.0413,.056);g.add(tw);for(const [x,z,sx,sz] of [[-.12,-.06,.161,.101],[-.1,.08,.121,.121],[.08,.07,.141,.111]]){const bb=new THREE.Mesh(new THREE.BoxGeometry(sx,.005,sz),b);bb.position.set(x,.02,z);g.add(bb);}/* #114: blauwe band op elke hal (huisstijl) */const tb=new THREE.Mesh(new THREE.BoxGeometry(.031,.006,.031),b);tb.position.set(.069,.078,.056);g.add(tb);}},
};
/* #196: doorschijnend, maar getekend bij het landschap en niet bij het luchtruim, anders dimt de nacht het niet mee (hemel.js) en blijven kabels en randen daglichtwit */
const DOOR={transparent:false,blending:THREE.CustomBlending,blendSrc:THREE.SrcAlphaFactor,blendDst:THREE.OneMinusSrcAlphaFactor,blendSrcAlpha:THREE.ZeroFactor,blendDstAlpha:THREE.OneFactor};
export const LM_EDGE=new THREE.LineBasicMaterial({...DOOR,color:0x3a3f45,opacity:.6});/* 4 dec (#5): gedeeld randmateriaal → flattenGroup voegt samen */
/* #196 (Christian 30 dec: 'poeplelijk'): elke brug was dezelfde zwarte plank van 700 m. Nu zes soorten met lichte kleuren en schaduw, en een lengte die bij het water past.
   De soort van de bekende bruggen staat in BRUG; de rest krijgt een rustige liggerbrug (over het Amsterdam-Rijnkanaal een kleine boog, daar staan geen pijlers in de vaargeul).
   Illustratie: plek en richting komen uit OSM, vorm en maten zijn vereenvoudigd. Per brug één gekleurde vorm en één lijnobject (tuien, hangers). */
export const BRM={vc:new THREE.MeshBasicMaterial({vertexColors:true}),kabel:new THREE.LineBasicMaterial({...DOOR,color:0xdfe5ea,opacity:.85})};
/* naam → [soort, lengte, grootste overspanning, breedte (km), kleur of aantal pylonen] */
const BRUG=[[/^Waalbrug/,'boog',.6,.244,.026],[/^De Oversteek/,'boog',.6,.285,.026,0xf0f3f5],[/Brienenoord/,'boog',.8,.3,.07,0xc3ced6],[/^Brug over de Noord|^Verkeersbrug Dordrecht/,'boog',.4,.18,.026],[/^Hogeweidebrug/,'boog',.2,.15,.03,0xe3b93c],
  [/^Erasmusbrug/,'tui',.6,.28,.034,1,.139],[/^Prins Clausbrug/,'tui',.24,.15,.03,1,.09],[/^Martinus Nijhoff|^A2 Waal/,'tui',.8,.256,.045,2,.075],[/^Tacitus|^A50 Waal/,'tui',.8,.27,.045,2,.08],[/^Galecopper/,'tui',.32,.18,.06,2,.05],[/^Muiderbrug/,'tui',.32,.16,.06,2,.05],[/^Molenbrug|^Eilandbrug/,'tui',.5,.194,.024,2,.07],[/^Dafne/,'tui',.2,.11,.008,2,.03],
  [/^Botlekbrug|^Spijkenisserbrug/,'hef',.6,.1,.04],[/^Pijler/,'pijler'],[/^Sint Servaas/,'steen',.2,0,.012],[/^Moerdijkbrug/,'ligger',1,.1,.04],
  [/[Ss]poorbrug|^John S\. Thompson/,'vakwerk',.5,.13,.013]];
const WATER={'Amsterdam-Rijnkanaal':.17,Noordzeekanaal:.32,Waal:.7,'Hollandsch Diep':1,'Nieuwe Maas':.5,Lek:.45,Nederrijn:.4,IJssel:.36};
export function brugSoort(b){const nm=b.ref||'',r=BRUG.find(q=>q[0].test(nm)||q[0].test(nm+' '+b.river));if(r){const q=r.slice(1);if(/^[A-Z]/.test(b.river)&&b.river==='Amsterdam-Rijnkanaal'&&q[0]==='vakwerk'){q[1]=.2;q[2]=.16;}return q;}
  const w=/^A\s?\d/.test(b.road||nm)?.042:.02,L=WATER[b.river]||.36;return b.river==='Amsterdam-Rijnkanaal'?['boog',L,.12,w]:['ligger',L,.09,w];}
export function bridgeGroup(b){const g=new THREE.Group();g.rotation.y=-b.dir;/* three.js: lokale z wijst naar het zuiden; met +dir stond een NNO-brug bijna dwars (A50, Christian 22 nov) */
  const [soort,L=.4,S=.1,w=.02,x1,x2]=brugSoort(b),P=[],K=[],Y=.018,beton=0xc6cacc,asfalt=0x8b9298,bx=(a,h,l,x,y,z,c)=>P.push([new THREE.BoxGeometry(a,h,l).translate(x,y+h/2,z),c]),lijn=(...p)=>K.push(...p);
  /* balk tussen twee punten in het vlak langs de brug */const balk=(x,z0,y0,z1,y1,d,c)=>{const l=Math.hypot(z1-z0,y1-y0);P.push([new THREE.BoxGeometry(d,d,l+d*.5).rotateX(-Math.atan2(y1-y0,z1-z0)).translate(x,(y0+y1)/2,(z0+z1)/2),c]);};
  if(soort==='pijler'){bx(.012,.03,.02,0,0,0,0xa58a72);}
  else{bx(w,.004,L,0,Y-.004,0,soort==='steen'?0xb79c80:beton);bx(w*.86,.0008,L,0,Y,0,asfalt);if(soort!=='steen')for(const q of[-1,1])bx(.0008,.0016,L,q*w*.48,Y,0,0xe8ebed);
    const pijl=z=>bx(w*.8,Y-.004,.006,0,0,z,beton);
    if(soort==='steen'){for(let z=-L/2+.012;z<=L/2;z+=.025)bx(w,Y-.004,.008,0,0,z,0xb79c80);}
    else if(soort==='ligger'){const n=Math.max(2,Math.round(L/S));for(let i=1;i<n;i++)pijl(-L/2+L*i/n);bx(w*.6,.004,L*.98,0,Y-.008,0,0xaeb4b8);}
    else{for(const q of[-1,1]){pijl(q*S/2);for(let z=S/2+.07;z<L/2-.02;z+=.07)pijl(q*z);}}
    if(soort==='boog'){const H=S*.19,n=12,c=x1||0xd5dce1,d=Math.max(.0028,S*.017),y=t=>Y+H*(1-t*t);for(const q of[-1,1]){const x=q*w*.52;for(let i=0;i<n;i++){const a=-1+2*i/n,e=-1+2*(i+1)/n;balk(x,a*S/2,y(a),e*S/2,y(e),d,c);if(i)lijn(x,y(a),a*S/2,x,Y,a*S/2);}}
      for(let i=4;i<=8;i+=2){const a=-1+2*i/n;bx(w*1.04,d*.7,d*.7,0,y(a),a*S/2,c);}}
    if(soort==='tui'){const h=x2||.07,c=0xeef1f3,m=x1===1?[-S*.36]:[-S/2,S/2];for(const z of m){for(const q of[-1,1])P.push([new THREE.BoxGeometry(.0042,h,.0075).rotateZ(q*.5*w*.7/h).translate(q*w*.36,h/2,z),c]);bx(w*.5,.0025,.004,0,h*.8,z,c);
        for(const q of[-1,1])for(const e of[-1,1])for(let i=1;i<=7;i++){const r=i/7*(x1===1?(e>0?S*.95:S*.4):S*.47);lijn(q*w*.12,h*(.72+.26*i/7),z,q*w*.46,Y+.001,z+e*r);}}}
    if(soort==='vakwerk'){const c=0x8fa79b,n=Math.max(1,Math.round(L*.8/S)),h=S*.13,m=6;for(let k=0;k<n;k++){const z0=(k-n/2)*S;for(const q of[-1,1]){const x=q*w*.6;balk(x,z0+S/m,Y+h,z0+S-S/m,Y+h,.0026,c);for(let i=0;i<m;i++){const a=z0+S*i/m,e=z0+S*(i+1)/m,op=i%2===0;balk(x,a,Y+(op?0:h),e,Y+(op?h:0),.0022,c);}}for(let i=1;i<m;i+=2)bx(w*1.2,.001,.001,0,Y+h,z0+S*i/m,c);}}
    if(soort==='hef'){const c=0xb9c2c9;for(const z of[-S/2,S/2]){for(const q of[-1,1])bx(.005,.06,.006,q*w*.55,0,z,c);bx(w*1.25,.005,.008,0,.058,z,c);}}}
  /* gebouwen en masten staan in de app ook vergroot; op ware hoogte viel een brug daar volledig bij weg */const VB=1.9,VH=2.6;for(const [q] of P)q.scale(VB,VH,1);
  g.add(new THREE.Mesh(vcGeo(P),BRM.vc));if(K.length){const k=new THREE.BufferGeometry();k.setAttribute('position',new THREE.Float32BufferAttribute(K,3));k.scale(VB,VH,1);g.add(new THREE.LineSegments(k,BRM.kabel));}
  g.position.set(b.x,0,-b.n);return g;}
/* 1 dec (BACKLOG 0h): computeLineDistances() maakt elke keer een nieuw attribuut → per frame een nieuwe GL-buffer die nooit vrijkomt (GPU-lek, ballon). Tweepuntslijn: afstand in de bestaande buffer zetten. Vangnet d_no_new_gpu */
export function lineDist2(l){const g=l.geometry,p=g.attributes.position,d=g.attributes.lineDistance;if(!d){l.computeLineDistances();return;}d.setX(0,0);d.setX(1,Math.hypot(p.getX(1)-p.getX(0),p.getY(1)-p.getY(0),p.getZ(1)-p.getZ(0)));d.needsUpdate=true;}
