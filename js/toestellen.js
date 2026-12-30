/* De modellen van zweefvliegtuig, motorvliegtuig en ballon, en de sombrero (#54). maakToestellen() geeft drie losse groepen terug; in de scène zetten en bewegen doet index.html. */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/* #28 toestelmodellen (Christian 5 dec, via claude_chris op PR 19): variant A voor alle drie (zweef 'verfijnd', motor gladder, ballon gladder), zonder accenten.
   Port van tools/models_preview.html. Eén mesh met vertexkleuren per toestel (vaste 'zon' ingebakken, geen lampen) = 1 draw call + lijnen/propellerschijf;
   alles eenmalig bij het laden gebouwd, niets per frame (d_no_new_gpu, d_smooth_flight). Assen als voorheen: −z = neus, +y = boven; zelfde spanwijdte (d_chase_landscape). */
export function maakToestellen(){const models={};/* gereedschap (uit tools/models_preview.html) */
/* Geen lampen in de app → we bakken een vaste 'zon' in vertexkleuren (eenmalig bij het bouwen, 0 kosten per frame).
   Eén MeshBasicMaterial({vertexColors}) per toestel = 1 draw call (+ propellerschijf / kabels). */
const SUN=new THREE.Vector3(.3,1,.2).normalize();
const VMAT=new THREE.MeshBasicMaterial({vertexColors:true});
const LMAT=new THREE.LineBasicMaterial({color:0x3a3f46});
const _c={};const col=h=>_c[h]||(_c[h]=new THREE.Color(h));
function paint(geo,spec,flat){
  const pair=!!geo.userData.pair;// loft/wing/envelope: driehoeken komen per vierhoek in paren → kleur per vierhoek (strakke ramen/strepen, geen zaagtand)
  for(const k of Object.keys(geo.attributes))if(k!=='position'&&k!=='normal')geo.deleteAttribute(k);
  if(flat){geo=geo.index?geo.toNonIndexed():geo;geo.computeVertexNormals();}
  else{if(!geo.attributes.normal)geo.computeVertexNormals();if(geo.index)geo=geo.toNonIndexed();}
  const p=geo.attributes.position,n=geo.attributes.normal,c=new Float32Array(p.count*3);
  const a=new THREE.Vector3(),b=new THREE.Vector3(),d=new THREE.Vector3(),fn=new THREE.Vector3();
  const step=pair?6:3;
  for(let i=0;i<p.count;i+=step){
    let h=spec;if(typeof spec==='function'){const m=new THREE.Vector3();for(let v=i;v<i+step&&v<p.count;v++)m.add(a.fromBufferAttribute(p,v));m.divideScalar(Math.min(step,p.count-i));
      a.fromBufferAttribute(p,i);b.fromBufferAttribute(p,i+1);d.fromBufferAttribute(p,i+2);
      fn.copy(b).sub(a).cross(d.clone().sub(a)).normalize();h=spec(m.x,m.y,m.z,fn,i/step);}
    const C=col(h);
    for(let v=i;v<Math.min(i+step,p.count);v++){const k=.5+.5*Math.max(0,n.getX(v)*SUN.x+n.getY(v)*SUN.y+n.getZ(v)*SUN.z);c[v*3]=C.r*k;c[v*3+1]=C.g*k;c[v*3+2]=C.b*k;}}
  geo.setAttribute('color',new THREE.BufferAttribute(c,3));return geo;}
/* romp-kleur per vierhoek: f(i = vak tussen doorsnede i en i+1, j = vak rondom; j=0 begint bovenop en loopt via rechts) */
const byQuad=(n,N,f,base)=>(x,y,z,fn,q)=>q<(N-1)*n?(f(Math.floor(q/n),q%n)??base):base;
class Kit{
  constructor(flat){this.flat=flat;this.geos=[];this.lines=[];this.extra=[];}
  add(geo,spec,flat=this.flat){this.geos.push(paint(geo,spec,flat));return this;}
  line(a,b){this.lines.push(...a,...b);return this;}
  build(){const g=new THREE.Group();g.rotation.order='YXZ';g.add(new THREE.Mesh(mergeGeometries(this.geos),VMAT));
    if(this.lines.length){const lg=new THREE.BufferGeometry();lg.setAttribute('position',new THREE.Float32BufferAttribute(this.lines,3));g.add(new THREE.LineSegments(lg,LMAT));}
    for(const e of this.extra)g.add(e);return g;}}
/* romp: doorsneden langs z. s=[z, yMidden, halveBreedte, hoogteBoven, hoogteOnder]; n punten rondom; p=superellips (2 rond, groter = hoekiger) */
function loft(secs,n,p=2,rot=0,capF=true,capB=true){
  const pos=[],idx=[],e=2/p,sg=v=>v<0?-1:1;
  for(const [z,yc,w,ht,hb] of secs)for(let j=0;j<n;j++){const a=rot+j/n*Math.PI*2,s=Math.sin(a),c=Math.cos(a);
    pos.push(w*sg(s)*Math.pow(Math.abs(s),e),yc+(c>=0?ht:hb)*sg(c)*Math.pow(Math.abs(c),e),z);}
  const N=secs.length;
  for(let i=0;i<N-1;i++)for(let j=0;j<n;j++){const a=i*n+j,b=i*n+(j+1)%n,c=(i+1)*n+j,d=(i+1)*n+(j+1)%n;idx.push(a,c,b,b,c,d);}
  const fan=(i,front)=>{const [z,yc]=secs[i];const ci=pos.length/3;pos.push(0,yc,z);for(let j=0;j<n;j++){const a=i*n+j,b=i*n+(j+1)%n;front?idx.push(ci,a,b):idx.push(ci,b,a);}};
  if(capF)fan(0,true);if(capB)fan(N-1,false);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.userData.pair=true;return g;}
/* vleugel/vlak over de volle spanwijdte. st=[x, y, zVoorrand, koorde, dikte(fractie)]; prof = rondgang LE→boven→TE→onder als [u,v] */
const PROF={
  smooth:[[0,0],[.02,.45],[.1,.85],[.3,1],[.55,.8],[.8,.4],[1,0],[.8,-.15],[.55,-.3],[.3,-.38],[.1,-.3],[.02,-.18]],
  thin:[[0,0],[.08,.7],[.35,1],[.7,.55],[1,0],[.7,-.35],[.35,-.55],[.08,-.4]],
  low:[[0,0],[.3,1],[1,0],[.3,-.6]]};
function wing(st,prof,capL=true,capR=true){
  const pos=[],idx=[],m=prof.length;
  for(const [x,y,zl,c,t] of st)for(const [u,v] of prof)pos.push(x,y+v*t*c*.5,zl+u*c);
  for(let i=0;i<st.length-1;i++)for(let k=0;k<m;k++){const a=i*m+k,b=i*m+(k+1)%m,c=(i+1)*m+k,d=(i+1)*m+(k+1)%m;idx.push(a,b,c,b,d,c);}
  const cap=(i,right)=>{const [x,y,zl,c]=st[i];const ci=pos.length/3;pos.push(x,y,zl+.35*c);for(let k=0;k<m;k++){const a=i*m+k,b=i*m+(k+1)%m;right?idx.push(ci,a,b):idx.push(ci,b,a);}};
  if(capL)cap(0,false);if(capR)cap(st.length-1,true);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.userData.pair=true;return g;}
/* verticaal vlak: zelfde als wing, spanwijdte langs +y (stations [y, x, zVoorrand, koorde, dikte]) */
function fin(st,prof){const g=wing(st.map(([y,x,zl,c,t])=>[y,-x,zl,c,t]),prof,true,true);g.rotateZ(Math.PI/2);return g;}
/* staaf tussen twee punten */
function rod(p1,p2,r,sides=6){const a=new THREE.Vector3(...p1),b=new THREE.Vector3(...p2),d=b.clone().sub(a),L=d.length();
  const g=new THREE.CylinderGeometry(r,r,L,sides,1,false);g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize()));
  const m=a.add(b).multiplyScalar(.5);g.translate(m.x,m.y,m.z);return g;}
function wheel(x,y,z,r,w,seg=10){const g=new THREE.CylinderGeometry(r,r,w,seg);g.rotateZ(Math.PI/2);g.translate(x,y,z);return g;}
function blob(x,y,z,sx,sy,sz,ws=10,hs=6){const g=new THREE.SphereGeometry(1,ws,hs);g.scale(sx,sy,sz);g.translate(x,y,z);return g;}
function propDisc(z,r,seg){const d=new THREE.Mesh(new THREE.CircleGeometry(r,seg),new THREE.MeshBasicMaterial({color:0x60646c,transparent:true,opacity:.35,side:THREE.DoubleSide,depthWrite:false}));d.position.z=z;d.renderOrder=40;/* #183: de schijf is doorzichtig en schrijft geen diepte; de lichtbundel van het doel (3) en de gebieden (tot ±10) werden er daarna overheen getekend, alsof ze vóór de propeller stonden. Na die twee, vóór de nacht (hemel.js) */return d;}
/* ballonhuls: profiel [[r,y]] van keel naar kroon; G banen, S segmenten per baan, bolling tussen de naden */
function envelope(prof,G,S,bulge){
  const pos=[],idx=[],K=G*S;
  for(const [r,y] of prof)for(let k=0;k<K;k++){const ph=k/K*Math.PI*2,f=(k%S)/S,R=r*(1+bulge*Math.sin(Math.PI*f));pos.push(R*Math.sin(ph),y,R*Math.cos(ph));}
  for(let i=0;i<prof.length-1;i++)for(let k=0;k<K;k++){const a=i*K+k,b=i*K+(k+1)%K,c=(i+1)*K+k,d=(i+1)*K+(k+1)%K;idx.push(a,b,c,b,d,c);}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setIndex(idx);g.userData.pair=true;return g;}
const gore=(x,z,G)=>{let a=Math.atan2(x,z);if(a<0)a+=Math.PI*2;return Math.floor(a/(Math.PI*2/G))%G;};

const WHITE=0xf4f5f2,GLASS=0x2a3a4a,RED=0xe5484d,GRN=0x30a46c,BLK=0x1c2024,GREY=0xc4c9cf,BLUE=0x0072b2,VERM=0xd55e00;

function balProf(rows,mouth=.09,eq=.62,R=.45,y0=.42,H=1){const p=[];for(let i=0;i<=rows;i++){const t=i/rows;
  const r=t<eq?mouth+(R-mouth)*Math.sin(t/eq*Math.PI/2):R*Math.sqrt(Math.max(0,1-Math.pow((t-eq)/(1-eq),2)));p.push([Math.max(r,.002),y0+t*H]);}return p;}
function basket(k,w,h,y,wick,rim,flat){k.add(new THREE.BoxGeometry(w,h,w).translate(0,y,0),wick,flat);
  for(const [x,z,lx,lz] of [[0,w/2,w+.012,.012],[0,-w/2,w+.012,.012],[w/2,0,.012,w],[-w/2,0,.012,w]])k.add(new THREE.BoxGeometry(lx,.014,lz).translate(x,y+h/2,z),rim,flat);}

 const mk=g=>{g.rotation.order='YXZ';g.visible=false;return g;};
 /* #132 (Christian 10 dec): draaipunt = aangrijpingspunt van lift/zwaartekracht, ±25% van de vleugelkoorde (wortel). Was z = 0, achter de vleugel → het toestel
    draaide om zijn staart heen. Geometrie schuift zo dat dat punt in de oorsprong ligt; ballon niet (kantelt niet, hangpunt = mand). */
 const cg25=(g,le,c)=>{const dz=-(le+.25*c);g.traverse(o=>{if(o.geometry)o.geometry.translate(0,0,dz);});g.userData.cgDz=dz;return g;};
 models.glider=mk((()=>{/* huidige vorm verfijnd: één gladde romp, druppelkap, vleugel met profiel, dubbele tapsheid, V-stelling, winglets */
  const k=new Kit(false);
  k.add(loft([[-.655,0,.004,.004,.004],[-.62,-.004,.042,.044,.042],[-.55,0,.074,.078,.074],[-.44,.002,.087,.09,.086],[-.3,.004,.082,.086,.08],[-.16,.01,.06,.064,.06],[.05,.02,.04,.04,.038],[.4,.025,.025,.025,.024],[.78,.03,.014,.016,.014],[.87,.034,.005,.008,.005]],14,2),WHITE);
  k.add(loft([[-.585,.03,.008,.006,.006],[-.54,.05,.048,.035,.01],[-.47,.063,.062,.05,.01],[-.39,.064,.06,.048,.01],[-.31,.055,.044,.032,.01],[-.255,.045,.008,.006,.006]],12,2),GLASS);
  const W=(x)=>[x,.05+Math.abs(x)*.05,-.27+Math.max(0,Math.abs(x)-.45)/.8*.04+(Math.abs(x)>.45?0:0),0,0];
  const st=[[-1.25,.05+1.25*.05,-.195,.065,.11],[-.85,.05+.85*.05,-.235,.13,.13],[-.45,.05+.45*.05,-.265,.18,.14],[0,.05,-.27,.2,.14],[.45,.05+.45*.05,-.265,.18,.14],[.85,.05+.85*.05,-.235,.13,.13],[1.25,.05+1.25*.05,-.195,.065,.11]];
  k.add(wing(st,PROF.smooth),WHITE);
  for(const s of [-1,1])k.add(fin([[.112,s*1.25,-.19,.06,.1],[.17,s*1.27,-.17,.03,.1]],PROF.thin),WHITE);
  k.add(fin([[.02,0,.66,.21,.1],[.29,0,.765,.1,.1]],PROF.thin),WHITE);
  k.add(wing([[-.275,.29,.8,.055,.1],[0,.29,.775,.095,.11],[.275,.29,.8,.055,.1]],PROF.thin),WHITE);
  k.add(blob(-1.255,.115,-.16,.012,.01,.018,6,4),RED).add(blob(1.255,.115,-.16,.012,.01,.018,6,4),GRN);
  return cg25(k.build(),-.27,.2);})());
 models.motor=mk((()=>{/* huidige indeling verfijnd: afgeronde romp (geen kist), ramen en sierlijn in de huid, profielvleugel met ronde tip, wielkappen, 2 bladen in de schijf */
  const k=new Kit(false);
  const S=[[-.405,-.005,.05,.05,.05],[-.37,0,.085,.085,.09],[-.31,.01,.1,.105,.11],[-.2,.02,.104,.115,.115],[-.02,.02,.104,.115,.11],[.12,.03,.085,.09,.08],[.35,.045,.05,.055,.045],[.6,.055,.028,.035,.025],[.74,.06,.006,.012,.006]];
  k.add(loft(S,16,2.6),byQuad(16,S.length,(i,j)=>{if(i===2&&[0,1,2,13,14,15].includes(j))return GLASS;if(i===3&&[2,3,12,13].includes(j))return GLASS;if(i>=1&&i<=6&&(j===4||j===11))return BLUE;},WHITE));
  const st=[[-.85,.15,-.235,.2,.13],[-.8,.15,-.25,.25,.15],[-.6,.15,-.25,.26,.15],[0,.15,-.25,.26,.15],[.6,.15,-.25,.26,.15],[.8,.15,-.25,.25,.15],[.85,.15,-.235,.2,.13]];
  k.add(wing(st,PROF.smooth),WHITE);
  for(const s of [-1,1])k.add(rod([s*.09,-.06,-.1],[s*.5,.14,-.14],.008,5),GREY);
  k.add(fin([[.06,0,.47,.3,.1],[.12,0,.55,.22,.1],[.31,0,.64,.12,.1]],PROF.thin),WHITE);
  k.add(wing([[-.31,.06,.62,.1,.1],[0,.06,.6,.15,.11],[.31,.06,.62,.1,.1]],PROF.thin),WHITE);
  {const c=new THREE.ConeGeometry(.05,.1,12);c.rotateX(-Math.PI/2);c.translate(0,-.005,-.455);k.add(c,GREY);}
  k.add(rod([0,-.06,-.3],[0,-.18,-.3],.01,5),GREY).add(wheel(0,-.2,-.3,.035,.025),BLK).add(blob(0,-.2,-.3,.022,.042,.06,8,5),WHITE);
  for(const s of [-1,1])k.add(rod([s*.06,-.1,0],[s*.17,-.18,0],.01,5),GREY).add(wheel(s*.17,-.2,0,.04,.03),BLK).add(blob(s*.17,-.195,0,.026,.045,.07,8,5),WHITE);
  for(const s of [-1,1]){const b=new THREE.BoxGeometry(.016,.21,.004);b.translate(0,s*.105,-.41);k.add(b,0x3a3f46);}
  k.add(blob(-.855,.15,-.13,.01,.012,.02,6,4),RED).add(blob(.855,.15,-.13,.01,.012,.02,6,4),GRN);
  const g=k.build();g.add(propDisc(-.41,.22,24));return cg25(g,-.25,.26);})());
 /* #176: paraglider: 11 banen in een boog, lijnen naar de piloot. Delta: pijlvleugel met kielbuis en stuurbeugel, de piloot ligt */
 const scherm=()=>{const k=new Kit(false),n=11,R=.62,hoek=1.02,kl=[0x0072b2,0xffffff],st=[];
  for(let i=0;i<=n;i++){const a=(i/n*2-1)*hoek,t=Math.abs(i/n*2-1);st.push([Math.sin(a)*R*1.35,.3+Math.cos(a)*R,-.13+t*t*.07,.27*(1-.45*t*t*t),.13]);}
  k.add(wing(st,PROF.smooth),(x)=>{const t=Math.min(n-1,Math.floor((Math.asin(Math.max(-1,Math.min(1,x/(R*1.35))))/hoek+1)/2*n));return kl[Math.abs(t-5)%2?1:0];});
  for(let i=1;i<n;i+=2)for(const z of[0,.14])k.line([st[i][0],st[i][1]-.01,st[i][2]+z],[Math.sign(st[i][0])*.045,.13,0]);
  k.add(blob(0,.03,0,.05,.085,.06,10,7),0x3b4a5a).add(blob(0,.145,0,.034,.036,.036,10,7),0xffd23f);for(const s of[-1,1])k.add(rod([s*.025,-.03,-.02],[s*.03,-.07,-.13],.016,6),0x3b4a5a).add(rod([s*.045,.08,0],[s*.05,.17,-.02],.01,5),0x3b4a5a);
  return k.build();};
 const delta=()=>{const k=new Kit(false),n=12,B=.86,st=[];for(let i=0;i<=n;i++){const x=(i/n*2-1)*B,q=Math.abs(i/n*2-1);st.push([x,.3+q*.03,-.34+q*.46,.4*(1-q)+.07,.09]);}
  k.add(wing(st,PROF.smooth),x=>Math.abs(x)<.2?0xffffff:Math.abs(x)<.55?0xd62828:0xffd23f);k.add(rod([0,.28,-.34],[0,.28,.2],.009,6),BLK);
  for(const s of[-1,1])k.add(rod([0,.28,-.06],[s*.13,.0,-.1],.006,5),BLK);k.add(rod([-.13,0,-.1],[.13,0,-.1],.006,5),BLK);k.line([0,.28,-.02],[0,.09,.02]);
  k.add(blob(0,.06,.06,.045,.04,.17,10,7),0x3b4a5a).add(blob(0,.075,-.13,.034,.034,.036,10,7),0xffffff);return k.build();};
 /* #176 (Christian 30 dec): helikopter: ronde cabine met ruiten, staartboom, hoofd- en staartrotor, landingssleden */
 const heli=()=>{const k=new Kit(false),S=[[-.4,-.02,.03,.03,.03],[-.36,-.01,.09,.09,.09],[-.26,.01,.135,.14,.13],[-.1,.02,.145,.15,.14],[.06,.03,.125,.13,.12],[.18,.06,.06,.07,.06]];
  k.add(loft(S,16,2.4),byQuad(16,S.length,(i,j)=>i<=2&&![6,7,8,9].includes(j)?GLASS:0xb3261e,0xb3261e)).add(rod([0,.07,.12],[0,.11,.72],.028,8),WHITE).add(fin([[.04,0,.66,.14,.1],[.3,0,.74,.08,.1]],PROF.thin),0xb3261e).add(wing([[-.14,.11,.6,.07,.1],[.14,.11,.6,.07,.1]],PROF.thin),WHITE);
  k.add(rod([0,.14,-.05],[0,.29,-.05],.018,8),GREY);for(const s of[-1,1]){k.add(rod([s*.15,-.2,-.3],[s*.15,-.2,.2],.012,6),GREY);for(const z of[-.18,.08])k.add(rod([s*.08,-.08,z],[s*.15,-.2,z],.009,5),GREY);}
  k.add(rod([-.78,.295,-.12],[.78,.295,.02],.012,5),0x3a3f46).add(rod([.035,.02,.74],[.035,.24,.74],.008,5),0x3a3f46);const g=k.build(),h=propDisc(0,.8,32);h.rotation.x=-Math.PI/2;h.position.set(0,.295,-.05);g.add(h);return g;};
 models.para=mk(scherm());models.delta=mk(delta());models.heli=mk(heli());
 models.balloon=mk((()=>{/* huidige vorm verfijnd: zelfde silhouet en kleuren, bolle banen tussen de naden, kroonkap, mand met rand, brander met frame */
  const k=new Kit(false),G=12,cols=[0xf76b15,0xffd23f,0xf76b15,0xffffff];
  k.add(envelope(balProf(18),G,3,.035),(x,y,z)=>y>1.38?0xf76b15:cols[gore(x,z,G)%4]);
  {const s=new THREE.CylinderGeometry(.09,.072,.08,12,1,true);s.translate(0,.39,0);const s2=s.clone();s2.scale(.97,1,.97);s2.index.array.reverse();k.add(s,0xd0d0d0).add(s2,0xa8a8a8);}
  basket(k,.14,.1,.06,0x8d6e4c,0x4a3424,false);
  k.add(new THREE.CylinderGeometry(.022,.026,.05,8).translate(0,.25,0),GREY).add(new THREE.BoxGeometry(.1,.008,.1).translate(0,.225,0),0x60646c);
  for(const [x,z] of [[-.06,-.06],[.06,-.06],[-.06,.06],[.06,.06]])k.line([x,.11,z],[x*1.4,.36,z*1.4]);
  return k.build();})());
return models;}
/* vorm en materiaal van de sombrero */
export function maakSombrero(){const T=THREE,L=new T.Vector3(.45,1,.3).normalize(),n=new T.Vector3(),c=new T.Color(),pos=[],col=[];
 const lathe=(pts,cl,seg=20)=>{const g=new T.LatheGeometry(pts.map(([x,y])=>new T.Vector2(x,y)),seg).toNonIndexed();g.computeVertexNormals();const a=g.attributes.position,nm=g.attributes.normal;
   for(let i=0;i<a.count;i++){pos.push(a.getX(i),a.getY(i),a.getZ(i));n.fromBufferAttribute(nm,i);c.set(cl).multiplyScalar(.6+.4*Math.abs(n.dot(L)));col.push(c.r,c.g,c.b);}g.dispose();};
 /* rand omhoog gekruld, brede vlakke rand, hoge punt-kroon met afgeronde top; rode band en groene randversiering */
 lathe([[.05,.016],[.1,.01],[.16,.012],[.2,.024],[.222,.046],[.226,.058]],0xe2bc58);
 lathe([[.226,.058],[.218,.05],[.2,.036],[.16,.024],[.1,.022],[.06,.028]],0xd2a646);
 lathe([[.212,.04],[.226,.06],[.23,.064]],0x009e73,20);
 lathe([[.064,.02],[.062,.05],[.056,.09],[.046,.12],[.03,.14],[.012,.148],[0,.149]],0xe2bc58);
 lathe([[.0635,.024],[.062,.044]],0xd62f3a);
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(col,3));geo.computeBoundingSphere();
 return {geo,mat:new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})};}
