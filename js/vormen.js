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
export const treeCells=(g,N)=>{g.instanceCount=N*N;const c=new Float32Array(2*N*N);for(let j=0,k=0;j<N;j++)for(let i=0;i<N;i++){c[k++]=i;c[k++]=j;}g.setAttribute('aCell',new THREE.InstancedBufferAttribute(c,2));return g;};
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
  if(o0.isMesh){const gs=it.map(([o,M])=>{let g=new THREE.BufferGeometry();g.setAttribute('position',o.geometry.attributes.position);if(o.geometry.index)g.setIndex(o.geometry.index);g=g.index?g.toNonIndexed():g.clone();return g.applyMatrix4(M);});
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
export const LM_EDGE=new THREE.LineBasicMaterial({color:0x3a3f45,transparent:true,opacity:.6});/* 4 dec (#5): gedeeld randmateriaal → flattenGroup voegt samen */
export const BRM={deck:new THREE.MeshBasicMaterial({color:0x5b6168}),pier:new THREE.MeshBasicMaterial({color:0x9aa1a8}),edge:new THREE.LineBasicMaterial({color:0x3a3f45,transparent:true,opacity:.6}),mast:new THREE.LineBasicMaterial({color:0x3a3f45})};
export function bridgeGroup(b){const g=new THREE.Group();g.rotation.y=-b.dir;/* three.js: lokale z wijst naar het zuiden; met +dir stond een NNO-brug bijna dwars (A50, Christian 22 nov) */
   const deck=new THREE.Mesh(new THREE.BoxGeometry(.05,.012,.7),BRM.deck);deck.position.y=.024;g.add(deck);
   for(let i=0;i<6;i++){const q=new THREE.Mesh(new THREE.BoxGeometry(.06,.018,.014),BRM.pier);q.position.set(0,.009,-.3+i*.12);g.add(q);}
   g.traverse(o=>{if(o.isMesh)o.add(new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry,30),BRM.edge));});g.position.set(b.x,0,-b.n);return g;}
export const TOER_VORM={
  tuibrug:(g,t)=>{// Erasmusbrug: lang dek, knikkende witte pyloon ('De Zwaan'), tuikabels naar het dek
    const D=tC(0x8fa3b8),W=tC(0xf4f5f7),H=t.h/1000;tBox(g,D,.045,.014,.8,0,.03,0);for(const z of [-.3,-.1,.32])tBox(g,tC(0x9aa1a8),.05,.03,.02,0,.015,z);
    const p1=tBox(g,W,.016,H*.55,.016,0,H*.27,.12);p1.rotation.x=-.12;const p2=tBox(g,W,.014,H*.5,.014,0,H*.74,.17);p2.rotation.x=.22;
    const pts=[];for(let i=0;i<8;i++){pts.push(new THREE.Vector3(0,H*(.55+i*.05),.12+H*.03+i*.004),new THREE.Vector3(0,.028,.1-.07*(i+1)));}for(let i=0;i<3;i++)pts.push(new THREE.Vector3(0,H*(.7+i*.08),.17),new THREE.Vector3(0,.028,.24+i*.05));
    tLines(g,pts,0xf4f5f7);},
  mast:(g,t)=>{// Euromast / Gerbrandytoren: slanke schacht, kraaiennest, antenne
    const H=t.h/1000,B=tC(0xd9dcdf),R=tC(0xc0453a),bs=t.h>250?.012:.009;tCyl(g,B,bs*.7,bs,H*.55,0,H*.275,0);
    tCyl(g,B,bs*2.6,bs*2.6,H*.03,0,H*.56,0);tCyl(g,B,bs*.45,bs*.6,H*.42,0,H*.79,0);
    if(t.h>250)for(const y of [.86,.93])tCyl(g,R,bs*.5,bs*.5,H*.03,0,H*y,0);else tCyl(g,R,bs*.5,bs*.5,H*.04,0,H*.97,0);},
  kerktoren:(g,t)=>{// Domtoren / Martinitoren: vierkante romp in geledingen, achtkantige lantaarn
    const H=t.h/1000,S=tC(0xb7a07e),T=tC(0x6d7f7a);tBox(g,S,.022,H*.5,.022,0,H*.25,0);tBox(g,S,.018,H*.18,.018,0,H*.59,0);
    tCyl(g,S,.009,.011,H*.17,0,H*.765,0,8);const sp=tCone(g,T,.008,H*.15,0,H*.925,0,8);sp.rotation.y=Math.PI/8;},
  scheef:(g,t)=>{// Oldehove: korte scheve toren
    const H=t.h/1000,S=tC(0xa8694a),k=new THREE.Group();k.rotation.z=.07;g.add(k);tBox(k,S,.016,H,.016,0,H/2,0);tBox(k,S,.019,.002,.019,0,H,0);},
  paleis:(g,t)=>{// Vredespaleis / Het Loo: brede vleugel met zadeldak en hoektorens
    const H=t.h/1000,W=tC(0xc29b77),D=tC(0x55636a);tBox(g,W,.12,.02,.04,0,.01,0);tBox(g,D,.122,.008,.042,0,.024,0);
    for(const x of [-.055,.055])tBox(g,W,.025,.024,.06,x,.012,.01);tBox(g,W,.018,H*.6,.018,-.045,H*.3,-.01);tCone(g,D,.014,H*.4,-.045,H*.8,-.01,4);},
  museum:(g,t)=>{// Rijksmuseum: rechthoek met twee binnenhoven en twee torens in het midden
    const W=tC(0xa8553f),D=tC(0x4d5a5f),H=t.h/1000;tBox(g,W,.14,.025,.012,0,.0125,-.04);tBox(g,W,.14,.025,.012,0,.0125,.04);
    for(const x of [-.065,0,.065])tBox(g,W,.012,.025,.09,x,.0125,0);for(const x of [-.012,.012]){tBox(g,W,.012,H*.75,.012,x,H*.375,.04);tCone(g,D,.01,H*.25,x,H*.875,.04,4);}},
  molens:(g,t)=>{// Zaanse Schans / Kinderdijk: rij molens met wieken
    const B=tC(0x4b5a4f),R=tC(0x7a4a2e),Wk=tC(0xece6da),H=t.h/1000;
    for(let i=0;i<8;i++){const z=-.28+i*.08,x=(i%2)*.04;tCyl(g,B,.006,.011,H*.75,x,H*.375,z,8);tCone(g,R,.008,H*.18,x,H*.84,z,8);
      for(let k=0;k<4;k++){const w=tBox(g,Wk,.002,H*.55,.006,x+.012,H*.82,z);w.rotation.x=k*Math.PI/2+.4;w.translateY(H*.27);}}},
  kering:(g,t)=>{// Oosterscheldekering: rij pijlers met schuiven over ±3 km, dam eromheen
    const P=tC(0x9aa1a8),D=tC(0x5b6168),H=t.h/1000;tBox(g,D,.03,.008,8,0,.004,0);for(let i=0;i<24;i++)tBox(g,P,.05,H,.012,0,H/2,-1.5+i*.13);tBox(g,P,.06,.006,3.1,0,H*.85,0);},
  uitkijktoren:(g,t)=>{// Wilhelminatoren Drielandenpunt: open toren met platform, vlaggen van NL/BE/DE
    const S=tC(0x8c8f93),H=t.h/1000;for(const [x,z] of [[-.004,-.004],[.004,-.004],[.004,.004],[-.004,.004]])tBox(g,S,.0015,H,.0015,x,H/2,z);tBox(g,S,.014,.0015,.014,0,H,0);
    [[0xae1c28,-.01],[0x111111,0],[0xffcc00,.01]].forEach(([c,x])=>tBox(g,tC(c),.006,.004,.0005,x,H+.008,.012));},
};
export function tC(c){return new THREE.MeshBasicMaterial({color:c});}
export function tBox(g,m,sx,sy,sz,x,y,z){const o=new THREE.Mesh(new THREE.BoxGeometry(sx,sy,sz),m);o.position.set(x,y,z);g.add(o);return o;}
export function tCyl(g,m,r0,r1,h,x,y,z,seg=12){const o=new THREE.Mesh(new THREE.CylinderGeometry(r0,r1,h,seg),m);o.position.set(x,y,z);g.add(o);return o;}
export function tCone(g,m,r,h,x,y,z,seg=8){const o=new THREE.Mesh(new THREE.ConeGeometry(r,h,seg),m);o.position.set(x,y,z);g.add(o);return o;}
export function tLines(g,pts,c){const o=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:c}));g.add(o);return o;}
// samenvoegen: per kleur één mesh, alle randen in één lijnenset (lichter op telefoons)
export function toerMerge(src){src.updateMatrixWorld(true);const byC=new Map(),edges=[],ln=[];
  src.traverse(o=>{if(o.isMesh){const ge=o.geometry.clone().applyMatrix4(o.matrixWorld),k=o.material.color.getHex();for(const a of Object.keys(ge.attributes))if(a!=='position')ge.deleteAttribute(a);const gi=ge.index?ge.toNonIndexed():ge;
    (byC.get(k)||byC.set(k,[]).get(k)).push(gi);edges.push(new THREE.EdgesGeometry(o.geometry,30).applyMatrix4(o.matrixWorld));}
    else if(o.isLineSegments)ln.push([o.geometry.clone().applyMatrix4(o.matrixWorld),o.material]);});
  const out=new THREE.Group();for(const [k,gs] of byC)out.add(new THREE.Mesh(mergeGeometries(gs),new THREE.MeshBasicMaterial({color:k})));
  if(edges.length)out.add(new THREE.LineSegments(mergeGeometries(edges),new THREE.LineBasicMaterial({color:0x3a3f45,transparent:true,opacity:.6})));
  for(const [ge,m] of ln)out.add(new THREE.LineSegments(ge,m));return out;}
/* 1 dec (BACKLOG 0h): computeLineDistances() maakt elke keer een nieuw attribuut → per frame een nieuwe GL-buffer die nooit vrijkomt (GPU-lek, ballon). Tweepuntslijn: afstand in de bestaande buffer zetten. Vangnet d_no_new_gpu */
export function lineDist2(l){const g=l.geometry,p=g.attributes.position,d=g.attributes.lineDistance;if(!d){l.computeLineDistances();return;}d.setX(0,0);d.setX(1,Math.hypot(p.getX(1)-p.getX(0),p.getY(1)-p.getY(0),p.getZ(1)-p.getZ(0)));d.needsUpdate=true;}
