/* Zweefvelden (#108) en de eigen herkenningspunten van de eerste regio (uit index.html gehaald met #54): elk veld dezelfde look uit de echte grasbanen, alles in twee tekenopdrachten.
   maakZweefvelden(app) geeft de groepen terug. */
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {proj} from 'app/geo';
import {flattenGroup,vcGeo,LM,LM_EDGE} from 'app/vormen';

export function maakZweefvelden(app){
const {DATA,scene,addLabel,OSM,lmGroup}=app;
/* #108 (Christian 8 dec: Terlet en Malden zien er heel anders uit): elk zweefveld dezelfde look, uit de échte grasbanen (data/zweef.txt, OSM; tools/build_glidfields.py):
   open gemaaid veld rond de banen (gumt bos uit), lierkabel over de langste baan met lier aan het ene en een rijtje kisten aan het andere eind, hangaar ernaast.
   Alle velden samen 2 draw calls (vertexkleuren). Maten ×3 en banen ×2,5 zoals de andere banen: herkenbaar vanaf 1000 ft. Plaats van lier, kisten en hangaar = illustratie. */
const zweefGroup=new THREE.Group();scene.add(zweefGroup);
{const gras=[],spul=[],kl=(g,c)=>{g=g.index?g.toNonIndexed():g;for(const a of Object.keys(g.attributes))if(a!=='position')g.deleteAttribute(a);const k=new THREE.Color(c),n=g.attributes.position.count,C=new Float32Array(n*3);for(let i=0;i<n;i++)C.set([k.r,k.g,k.b],i*3);g.setAttribute('color',new THREE.BufferAttribute(C,3));return g;};
 const strook=(x0,n0,x1,n1,w,c)=>{/* capsule langs de baan, om de ±60 m een rij hoekpunten: volgt het reliëf */const L=Math.hypot(x1-x0,n1-n0)||1e-6,ux=(x1-x0)/L,un=(n1-n0)/L,N=Math.max(4,Math.ceil((L+2*w)/.06)),P=[];let a=null;
   for(let i=0;i<=N;i++){const t=-w+(L+2*w)*i/N,o=t<0?-t:t>L?t-L:0,h=Math.sqrt(Math.max(0,w*w-o*o)),cx=x0+ux*t,cn=n0+un*t,b=[[cx-un*h,cn+ux*h],[cx,cn],[cx+un*h,cn-ux*h]];
     if(a)for(let k=0;k<2;k++){const q=[a[k],a[k+1],b[k+1],a[k],b[k+1],b[k]];for(const [x,n] of q)P.push(x,.003,-n);}a=b;}
   const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));gras.push(kl(g,c));};
 const doos=(x,n,w,h,l,rot,c,y=.006)=>{const g=new THREE.BoxGeometry(w,h,l);g.translate(0,y+h/2,0);g.rotateY(rot);g.translate(x,0,-n);spul.push(kl(g,c));};
 for(const l of (DATA.zweef||'').split('\n')){if(l[0]!=='Z')continue;const [,,p,bb]=l.split('|'),[fx,fn]=proj(...p.split(',').map(Number)),B=bb?bb.split(';').map(b=>b.split(' ').map(q=>proj(...q.split(',').map(Number)))):[];
  if(!B.length){strook(fx-.25,fn,fx+.25,fn,.16,0xc3dc97);continue;}
  for(const [a,b] of B)strook(a[0],a[1],b[0],b[1],.16,0xc3dc97);
  const [A,Z]=B.reduce((q,b)=>Math.hypot(b[0][0]-b[1][0],b[0][1]-b[1][1])>Math.hypot(q[0][0]-q[1][0],q[0][1]-q[1][1])?b:q),L=Math.hypot(Z[0]-A[0],Z[1]-A[1]),ux=(Z[0]-A[0])/L,un=(Z[1]-A[1])/L,at=(t,q)=>[A[0]+ux*t-un*q,A[1]+un*t+ux*q],rot=Math.atan2(ux,-un);
  const nK=Math.max(2,Math.round(L/.06));for(let i=0;i<nK;i++){const [x,n]=at(.08+(L-.1)*(i+.5)/nK,0);doos(x,n,.0035,.003,(L-.1)/nK,rot,0x3b4046,.014);}/* lierkabel */
  {const [x,n]=at(L+.01,0);doos(x,n,.014,.012,.024,rot,0xf2c230);}
  for(let i=0;i<4;i++){const [x,n]=at(.03+i*.034,.082);/* kist: romp, vleugel, stabilo */doos(x,n,.0035,.004,.022,rot,0xffffff);const [vx,vn]=at(.03+i*.034+.004,.082);doos(vx,vn,.056,.0018,.0042,rot,0xffffff,.009);const [sx,sn]=at(.03+i*.034-.01,.082);doos(sx,sn,.011,.0015,.003,rot,0xffffff,.011);}
  {const [x,n]=at(.09,.15);doos(x,n,.03,.012,.06,rot,0x9aa3ab);doos(x,n,.032,.004,.062,rot,0x8a4a3c,.018);}}
 if(gras.length){const m=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide,depthWrite:false});m.userData.noTree=2;const g=new THREE.Mesh(mergeGeometries(gras),m);g.renderOrder=-.2;g.userData.gras=true;zweefGroup.add(g);}
 if(spul.length)zweefGroup.add(new THREE.Mesh(mergeGeometries(spul),new THREE.MeshBasicMaterial({vertexColors:true})));}
/* #117 (Christian 9 dec: 'Efteling lijkt niet op de Efteling'): het park zoals je het van boven ziet, op ware grootte uit OSM (data/efteling.txt, tools/build_efteling.py): vijvers, parkeerterreinen,
   gebouwen en achtbanen. Hoogtes ×EXAG/2 zoals de andere herkenningspunten. Geen eigen ondergrond: het bos uit de tegels loopt gewoon door, alleen water, asfalt, daken en een strook langs de banen gummen bomen uit.
   Vier gebouwen hebben een eigen vorm (Pagode, Huis van de Vijf Zintuigen, Symbolica, Fata Morgana); vorm, kleuren en het hoogteverloop van de banen zijn vereenvoudigd. Samen 3 draw calls. */
const eftGroup=new THREE.Group();eftGroup.name='efteling';scene.add(eftGroup);
{const [cx,cn]=(l=>proj(+l[2],+l[3]))(OSM.find(l=>l[0]==='L'&&l[1]==='Efteling')),kleur=(g,c)=>{g=g.index?g.toNonIndexed():g;for(const a of Object.keys(g.attributes))if(a!=='position')g.deleteAttribute(a);const k=new THREE.Color(c),n=g.attributes.position.count,C=new Float32Array(n*3);for(let i=0;i<n;i++)C.set([k.r,k.g,k.b],i*3);g.setAttribute('color',new THREE.BufferAttribute(C,3));return g;};
 const water=[],gras=[],vlak=[],bouw=[],R=s=>s.split(' ').map(p=>p.split(',').map(v=>v/1000)),plat=g=>g.rotateX(-Math.PI/2);
 const shape=s=>{const [o,...h]=s.split(';').map(r=>R(r).map(p=>new THREE.Vector2(p[0],p[1]))),S=new THREE.Shape(o);for(const q of h)S.holes.push(new THREE.Path(q));return S;};
 const strook=(P,w)=>{const o=[];for(let i=1;i<P.length;i++){const [ax,an]=P[i-1],[bx,bn]=P[i],L=Math.hypot(bx-ax,bn-an)||1,ux=(bx-ax)/L*w/2,un=(bn-an)/L*w/2,q=[[ax-un-ux,an+ux-un],[ax+un-ux,an-ux-un],[bx+un+ux,bn-ux+un],[bx-un+ux,bn+ux+un]];for(const k of [0,1,2,0,2,3])o.push(q[k][0],0,-q[k][1]);}
   const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(o,3));return g;};
 const cyl=(x,n,r0,r1,y,h,c,s=8)=>bouw.push([new THREE.CylinderGeometry(r1,r0,h,s).translate(x,y+h/2,-n),c]),doos=(x,n,w,h,l,c,y=0,rot=0)=>bouw.push([new THREE.BoxGeometry(w,h,l).translate(0,y+h/2,0).rotateY(rot).translate(x,0,-n),c]);
 const punt=(x,n,r,h,c,y=0,s=8)=>bouw.push([new THREE.LatheGeometry([[r,0],[r*.62,h*.22],[r*.3,h*.5],[r*.1,h*.78],[0,h]].map(p=>new THREE.Vector2(...p)),s).translate(x,y,-n),c]);/* holle punt: rieten dak, torenspits */
 const koepel=(x,n,r,y,c)=>{bouw.push([new THREE.SphereGeometry(r,10,5,0,Math.PI*2,0,Math.PI/2).translate(x,y,-n),c]);cyl(x,n,r*.12,0,y+r*.95,r*.7,0xd9b23c,5);};
 const DAK={'Vogel Rok':0x2f5f8f,'Droomvlucht':0x4f6f5a,'Carnaval Festival':0xb5563c,'De Vliegende Hollander':0x6b4a35,'Station De Oost':0x8a4a3c,'Raveleijn':0x8a4a3c},mid=P=>P.reduce((a,p)=>[a[0]+p[0]/P.length,a[1]+p[1]/P.length],[0,0]);
 for(const l of DATA.efteling.split('\n')){const [k,nm,a,b]=l.split('|');
  if(k==='W'){water.push(plat(new THREE.ShapeGeometry(shape(a))));if(/Siervijver|Fantasie/.test(nm)){const P=R(a.split(';')[0]);gras.push(strook([...P,P[0]],.05));}/* open oever */}
  else if(k==='P'){vlak.push(kleur(plat(new THREE.ShapeGeometry(shape(a))),0x8d9298));
   /* rijen auto's: lichte strepen om de 32 m, dwars geknipt op de rand (oneven-evenregel) */const P=R(a),lo=Math.min(...P.map(p=>p[1])),hi=Math.max(...P.map(p=>p[1]));for(let n=lo+.016;n<hi;n+=.032){const X=[];P.forEach((p,i)=>{const q=P[(i+1)%P.length];if((p[1]>n)!==(q[1]>n))X.push(p[0]+(n-p[1])/(q[1]-p[1])*(q[0]-p[0]));});X.sort((u,v)=>u-v);for(let i=0;i+1<X.length;i+=2)if(X[i+1]-X[i]>.03)vlak.push(kleur(strook([[X[i]+.012,n],[X[i+1]-.012,n]],.009),0xc9ced3));}}
  else if(k==='B'){const P=R(b),[mx,mn]=mid(P);gras.push(strook([...P,P[0]],.06));vlak.push(kleur(strook([...P,P[0]],.016),0xd8cdb0));
   if(nm==='Pagode'){/* tempel op een arm, 45 m hoog (nl.wikipedia); twee keer zo breed getekend, net als de andere herkenningspunten dikker dan echt */cyl(mx,mn,.02,.02,0,.003,0xb8b2a4,14);cyl(mx,mn,.007,.005,.003,.032,0xf0ece2,8);cyl(mx,mn,.026,.026,.034,.002,0xb8372f,14);cyl(mx,mn,.016,.016,.036,.003,0xf0e6cf);cyl(mx,mn,.03,.009,.0385,.003,0xd9a032);cyl(mx,mn,.006,0,.0415,.004,0xd9a032,6);}
   else if(/Zintuigen/.test(nm)){/* rieten dak met vijf punten; hoogste punt uit OSM */const h=+a/1000,r=.03;for(const [dx,dn,q,t] of [[0,0,1,1],[-.028,.005,.8,.72],[.028,.005,.8,.72],[-.014,-.02,.75,.6],[.016,-.02,.75,.6]])punt(mx+dx,mn+dn,r*q,h*t,dx||dn?0x9c8459:0xa98f60);}
   else{const h=(+a||9)/1000,s=shape(b);bouw.push([plat(new THREE.ExtrudeGeometry(s,{depth:h,bevelEnabled:false})),0xd9c8a8],[plat(new THREE.ExtrudeGeometry(s,{depth:.0012,bevelEnabled:false})).translate(0,h,0),DAK[nm]||0x7a5a4a]);
    if(nm==='De Vliegende Hollander')cyl(mx,mn,.006,0,h,.008,0x3b4046,4);}}
  else if(k==='X'){const [[x,n]]=R(a);gras.push(strook([[x-.04,n],[x+.04,n]],.12));vlak.push(kleur(strook([[x-.026,n],[x+.026,n]],.06),0xd8cdb0));
   if(nm==='Symbolica'){doos(x,n,.05,.012,.034,0xe6d3b1);doos(x,n,.052,.002,.036,0x3f7f7a,.012);for(const [dx,dn,h] of [[-.024,-.016,.02],[.024,-.016,.02],[-.024,.016,.02],[.024,.016,.02],[0,-.012,.027]]){cyl(x+dx,n+dn,.0045,.0045,0,h,0xe6d3b1);punt(x+dx,n+dn,.006,.012,0x3f7f7a,h);}}
   else{doos(x,n,.056,.01,.04,0xf0e6cf);koepel(x,n,.011,.01,0x3d8fb0);for(const [dx,dn] of [[-.02,.012],[.02,.012],[-.02,-.012],[.02,-.012]])koepel(x+dx,n+dn,.0055,.01,0xd9b23c);for(const dx of [-.027,.027]){cyl(x+dx,n+.02,.002,.0017,0,.026,0xf0e6cf,6);punt(x+dx,n+.02,.003,.006,0x3d8fb0,.026,6);}}}
  else if(k==='S'){const P=R(a),c={'Python':0xd2452f,'Baron 1898':0x4a4f55,'Joris en de Draak':0xe3cda0,'De Vliegende Hollander':0x5b6f7a}[nm]||0x3f7fc0,o=[];gras.push(strook(P,.06));vlak.push(kleur(strook(P,.018),0xd8cdb0));
   for(let i=1;i<P.length;i++){const [ax,an,ah]=P[i-1],[bx,bn,bh]=P[i],L=Math.hypot(bx-ax,bn-an)||1,ux=(bx-ax)/L*.0022,un=(bn-an)/L*.0022,Q=[[ax-un,ah,an+ux],[ax+un,ah,an-ux],[bx+un,bh,bn-ux],[bx-un,bh,bn+ux]],V=[[ax,ah,an],[ax,ah-.0022,an],[bx,bh-.0022,bn],[bx,bh,bn]];for(const q of [Q,V])for(const j of [0,1,2,0,2,3])o.push(q[j][0],q[j][1],-q[j][2]);}
   const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(o,3));bouw.push([g,c]);
   let w=0;for(let i=1;i<P.length;i++){w+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]);if(w>.012&&P[i][2]>.004){w=0;doos(P[i][0],P[i][1],.0009,P[i][2],.0009,nm==='Joris en de Draak'?0xc9ad78:0xe8eaec);}}}}
 const mat=o=>{const m=new THREE.MeshBasicMaterial({side:THREE.DoubleSide,...o});return m;},M=(g,m,o,nm)=>{const q=new THREE.Mesh(g,m);q.renderOrder=o;q.name=nm;eftGroup.add(q);};
 const mv=mat({vertexColors:true,depthWrite:false}),mw=mat({color:0x5f9fd8,depthWrite:false});mv.userData.noTree=mw.userData.noTree=2;
 vlak.unshift(...gras.map(g=>kleur(g,0xb4d391)));/* open terrein rond water, gebouwen en banen: anders verstopt het (te groot getekende) bos alles */
 M(mergeGeometries(vlak),mv,-.21,'eft-vlak');M(mergeGeometries(water.map(g=>{g=g.toNonIndexed();for(const a of ['normal','uv'])g.deleteAttribute(a);return g;})),mw,-.2,'eft-water');M(vcGeo(bouw),mat({vertexColors:true}),0,'eft-bouw');eftGroup.position.set(cx,0,-cn);}

for(const [t,name,lo,la] of OSM){if(t!=='L'||!LM[name])continue;const [x,n]=proj(+lo,+la);const g=new THREE.Group();LM[name].build(g);
  g.traverse(o=>{if(o.isMesh)o.add(new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry,30),LM_EDGE));});
  g.position.set(x,0,-n);flattenGroup(g);lmGroup.add(g);
  {const LL=addLabel(LM[name].icon+' '+name.replace('skathedraal',''),'lm',()=>new THREE.Vector3(x,(name==='Efteling'?.03:.26)*app.EXAG+.15,-n),2);LL.isLm=true;}}/* Efteling: lage gebouwen op ware grootte, dus het label vlak boven het park */
// Snelwegbruggen over grote rivieren (Christian 21 nov: "bij Maas en Waal mis ik bruggen"): berekend als kruising snelweg × rivier uit de OSM-data.
// Rivieren zijn in OSM bij bruggen opgeknipt: losse stukken van dezelfde rivier worden eerst verbonden (gat < 0,04°).
return {zweefGroup,eftGroup};}
