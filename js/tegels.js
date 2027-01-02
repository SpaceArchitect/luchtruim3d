/* De kaarttegels (#54): het landschap van heel NL, per tegel geladen als je in de buurt komt, en de zee.
   tegelMaterialen() geeft de materialen (TM), maakZee(tekst, materiaal, bol) het vlak van de zee. maakTegels({scene, controls, toestel, vliegt, schaal, TM, PWM, pwGroup, LMK, lmkAdd, addLabel, dubbel, vindbaar,
   lijsten, klaar}) geeft TILE_ST (stand per tegel), TILE_BR (bruggen), tileLoad(), tileTick() (elk frame) en wacht() (laadt er nog een tegel vlakbij?) terug.
   toestel() = {x,n} van je toestel · vliegt() = vliegmodus · schaal() = hoogteschaal · dubbel en vindbaar: zie js/herkenning.js · klaar() = er is een tegel klaar.
   lijsten() = {TASKF, CITYXY, TOWNXY, BRIDGES, URBAN}: een tegel vult de opdrachten, steden, dorpen en bebouwde kommen aan. */
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {proj,decode,insideRing,labelPoint,along,plen} from 'app/geo';
import {terr} from 'app/relief';
import {maskAdd,terrTree} from 'app/bos';
import {cvSplit,ribbonGeo,flattenGroup,bridgeGroup} from 'app/vormen';

/* Waarom: heel NL is ±1 MB landschap; alles bij het openen bouwen kost een telefoon seconden en geheugen. Een tegel (1,0° × 0,6°) wordt geladen
   binnen TILE_R km van toestel/kaartmidden en verborgen buiten TILE_R+20. Binnen de oorspronkelijke regio blijft de ingebakken data leidend
   (handgemaakte herkenningspunten, VRP's); tegeldata daar wordt overgeslagen. Per tegel één mesh per soort (weinig draw calls). */
export const REGION={x0:4.75,y0:51.2,x1:6.15,y1:52.15},TILE_R=60,TILES=[];
for(const [i,la] of [50.7,51.3,51.9,52.5,53.1].entries())for(const [j,lo] of [3.3,4.3,5.3,6.3].entries()){if([[3,0],[4,0],[0,3]].some(([a,b])=>a===i&&b===j))continue;
  const [x0,n0]=proj(lo,la),[x1,n1]=proj(lo+1,la+.6);TILES.push({id:`nl-${i}${j}`,x0,n0,x1,n1});}
export const inRegion=(lo,la)=>lo>=REGION.x0&&lo<=REGION.x1&&la>=REGION.y0&&la<=REGION.y1;
export function tileDist(t,x,n){const dx=Math.max(t.x0-x,0,x-t.x1),dn=Math.max(t.n0-n,0,n-t.n1);return Math.hypot(dx,dn);}
export function tegelMaterialen(){
const TM={urb:new THREE.MeshBasicMaterial({color:0xcdcac6,side:THREE.DoubleSide,depthWrite:false}),heath:new THREE.MeshBasicMaterial({color:0xc7b8d4,side:THREE.DoubleSide,depthWrite:false}),forest:new THREE.MeshBasicMaterial({color:0xa9c295,side:THREE.DoubleSide,depthWrite:false}),sand:new THREE.MeshBasicMaterial({color:0xe6dcc0,side:THREE.DoubleSide,depthWrite:false}),/* #20 (5 dec): bos gedempt groen (iets donkerder dan de grond 0xc9d8b0), zand licht beige; luchtruimkleuren blijven winnen */
  lake:new THREE.MeshBasicMaterial({color:0x6fa8dc,side:THREE.DoubleSide,depthWrite:false}),road:new THREE.MeshBasicMaterial({color:0xf0a33a,side:THREE.DoubleSide,depthWrite:false}),
  river:new THREE.MeshBasicMaterial({color:0x6fa8dc,side:THREE.DoubleSide,depthWrite:false}),paved:new THREE.MeshBasicMaterial({color:0x50565d}),grass:new THREE.MeshBasicMaterial({color:0x6fae3f}),
  rail:new THREE.LineBasicMaterial({color:0x2d2f33,depthWrite:false}),railW:new THREE.LineDashedMaterial({color:0xffffff,dashSize:.25,gapSize:.25,depthWrite:false}),
  pw3:new THREE.LineBasicMaterial({color:0x8f949b})/* Christian 8 dec: lichter */,pw1:null};TM.pw1=TM.pw3;/* één kleur hoogspanning (Christian 7 dec) */
TM.forest.userData.lc=1;for(const k of ['heath','sand','urb','lake','road','river','paved','grass'])TM[k].userData.noTree=true;TM.taxi=new THREE.MeshBasicMaterial({color:0x969a9b,side:THREE.DoubleSide,depthWrite:false});TM.taxi.userData.noTree=TM.road.userData.noTree=TM.paved.userData.noTree=TM.grass.userData.noTree=TM.sand.userData.noTree=TM.lake.userData.noTree=TM.river.userData.noTree=2;/* 25 dec (Chris: huizen op de Waal bij Nijmegen): water stond in de boskaart onder de bebouwing, dus elk water in een stad kreeg daken *//* 22 dec: weg en taxibaan gummen ook huizen uit *//* #112: zand gumt ook heide-struikjes uit (zand ligt boven heide) */TM.heath.userData.lc=2;TM.sand.userData.lc=3;TM.urb.userData.lc=5;TM.kas=new THREE.MeshBasicMaterial({color:0xffffff,vertexColors:true,side:THREE.DoubleSide,depthWrite:false});TM.kas.userData.lc=7;TM.kas.userData.noTree=2;TM.lake.userData.lcm=6;/* #124 A2: meren/zee in het bodemmasker (rivieren niet: smal, blijven een vlak) */
for(const m of Object.values(TM))terr(m,!m.isLineBasicMaterial);/* #19: alle tegelmaterialen volgen het reliëf, ook wat pas later in een tegel komt (d_relief) */
return TM;}
/* #107: kassen van heel NL als één vlak (data/kassen.txt, tools/build_kassen.py). De roodwaarde zegt in welke richting het dak loopt (langste gevel, 8 stappen), de groenwaarde is een vaste tint per kas; de shader (LC 7) maakt er glas van. */
export function kasHoek(P){let b=0,h=0;for(let i=0;i<P.length;i++){const p=P[i],q=P[(i+1)%P.length],dx=q[0]-p[0],dn=q[1]-p[1],l=Math.hypot(dx,dn);if(l>b){b=l;h=Math.atan2(dn,dx);}}return Math.floor(((h%Math.PI+Math.PI)%Math.PI)/Math.PI*8)%8;}
export function maakKassen(tekst,mat){const geos=[];for(const l of (tekst||'').split('\n')){if(!l||l[0]==='#')continue;const P=decode(l).map(([lo,la])=>proj(lo,la));if(P.length<3)continue;
  const g=new THREE.ShapeGeometry(new THREE.Shape(P.map(([x,n])=>new THREE.Vector2(x,n))));g.rotateX(-Math.PI/2);const n=g.attributes.position.count,c=new Float32Array(n*3),r=(kasHoek(P)+.5)/8,k=(geos.length*7%16+.5)/16;for(let i=0;i<n;i++){c[i*3]=r;c[i*3+1]=k;}g.setAttribute('color',new THREE.BufferAttribute(c,3));geos.push(g);}
 if(!geos.length)return null;const m=new THREE.Mesh(mergeGeometries(geos),mat);m.position.y=-.034;m.renderOrder=-.44;m.name='kassen';return m;}
export function maakZee(tekst,mat,bol){const geos=[];for(const l of tekst.split('\n')){if(!l||l[0]==='#')continue;const rings=l.split(';').map(r=>r.trim().split(' ').map(p=>proj(...p.split(',').map(Number))));
  const sh=new THREE.Shape(rings[0].map(([x,n])=>new THREE.Vector2(x,n)));for(const h of rings.slice(1))sh.holes.push(new THREE.Path(h.map(([x,n])=>new THREE.Vector2(x,n))));
  const g=new THREE.ShapeGeometry(sh);g.rotateX(-Math.PI/2);geos.push(bol?cvSplit(g,20):g);}
 if(geos.length){const m=new THREE.Mesh(geos.length>1?mergeGeometries(geos):geos[0],mat);m.position.y=-.037;m.renderOrder=-.46;m.userData.sea=true;return m;}
 return null;}

export function maakTegels({scene,controls,toestel,vliegt,schaal,TM,PWM,pwGroup,LMK,lmkAdd,addLabel,dubbel,vindbaar,lijsten,klaar}){
const TILE_ST={},TILE_BR=[];
function tileMesh(geos,mat,y,order,grp){if(!geos.length)return;const g=mergeGeometries(geos.map(x=>x.index?x.toNonIndexed():x));geos.forEach(x=>x.dispose());const m=new THREE.Mesh(g,mat);m.position.y=y;if(mat===TM.forest)maskAdd(m,true);else if(mat.userData.noTree)maskAdd(m,false);m.position.y=y;m.renderOrder=order;grp.add(m);}
async function buildTile(id,d){const {TASKF,CITYXY,TOWNXY,BRIDGES,URBAN}=lijsten();/* in plakjes van ±6 ms (telefoon ±4× trager): een tegel bouwen mag zelf geen stotter geven */let tY=performance.now(),busy=0;const Y=async()=>{if(performance.now()-tY>6){const dt=performance.now()-tY;busy+=dt;TILE_ST[id].max=Math.max(TILE_ST[id].max||0,Math.round(dt));await new Promise(r=>setTimeout(r));tY=performance.now();}};const AL=(...a)=>{const L=addLabel(...a);L.tile=id;st.nlab=(st.nlab||0)+1;return L;};const T0=performance.now(),st=TILE_ST[id],grp=new THREE.Group(),lab=[];grp.visible=false;scene.add(grp);
  const G={U:[],H:[],F:[],Z:[],Q:[],road:[],river:[]},rail=[],P3=[],P1=[],rw={paved:[],grass:[]};
  const pl=d.places||{},cities=(pl.cities||[]).filter(([,lo,la])=>!inRegion(lo,la)),towns=(pl.towns||[]).filter(([,lo,la])=>!inRegion(lo,la));
  const cxy=cities.map(([nm,lo,la])=>{const [x,n]=proj(lo,la);return {nm,x,n};}),txy=towns.map(([nm,lo,la])=>{const [x,n]=proj(lo,la);return {nm,x,n};});
  const TF=(t,name,pts)=>{if(t==='L'){if(!TASKF.some(f=>f.t==='L'&&f.name===name))TASKF.push({t,name,pts,tile:true});return;}const o=TASKF.find(f=>f.t===t&&f.name===name);if(o){o.pts=o.pts.concat(pts);o.lines.push(pts);}else TASKF.push({t,name,pts,lines:[pts]});};/* opdrachten vanaf de sonde, overal in NL */
  for(const c of cxy){TF('L',c.nm,[[c.x,c.n]]);if(!CITYXY.some(o=>o.nm===c.nm)){c.tile=true;CITYXY.push(c);AL('● '+c.nm,'city',()=>new THREE.Vector3(c.x,0,-c.n),9);}}
  for(const l of d.areadata||[]){await Y();const a=l.split('|'),ll=decode(a[2]||'');if(ll.length<2||(inRegion(...ll[0])&&a[0]!=='F'&&a[0]!=='Z'))continue;/* #20: bos en zand alleen uit de tegels, ook in de oude regio (die data heeft ze niet) */const pts=ll.map(([lo,la])=>proj(lo,la));
    if(a[0]==='T'){rail.push(pts);continue;}if(pts.length<4)continue;
    if(a[0]==='U'){const big=cxy.filter(c=>insideRing([c.x,c.n],pts)),sm=txy.filter(c=>insideRing([c.x,c.n],pts));if(!big.length&&!sm.length)continue;URBAN.push(pts);
      for(const t of sm)if(!big.some(c=>Math.hypot(c.x-t.x,c.n-t.n)<3)&&!TOWNXY.some(o=>o.nm===t.nm)){t.tile=true;TOWNXY.push(t);TF('L',t.nm,[[t.x,t.n]]);const LL=AL('• '+t.nm,'city town',()=>new THREE.Vector3(t.x,0,-t.n),9.5);LL.isTown=true;}}
    if(!G[a[0]])continue;const sh=new THREE.Shape(pts.map(([x,n])=>new THREE.Vector2(x,n)));/* #141 (Maxwell 17 dec: 'Beemster onder water'): gaten (4e veld, ';'-gescheiden) = polder binnen de ringvaart, open plek in het bos */
    if(a[3])for(const hs of a[3].split(';')){const hl=decode(hs);if(hl.length>=4)sh.holes.push(new THREE.Path(hl.map(([lo,la])=>{const [x,n]=proj(lo,la);return new THREE.Vector2(x,n);})));}
    const geo=new THREE.ShapeGeometry(sh);geo.rotateX(-Math.PI/2);G[a[0]].push(geo);
    if(a[1]&&a[0]==='Q'){const lp=labelPoint(pts);const LL=AL('💧 '+a[1],'lm',()=>new THREE.Vector3(lp[0],.05,-lp[1]),2);LL.isLm=true;LL.isLake=true;LL.prio=1.8;}}
  const wl={};
  for(const l of d.osm||[]){await Y();const [t,name,str]=l.split('|');if(t==='L')continue;const ll=decode(str);if(ll.length<2||inRegion(...ll[0]))continue;const pts=ll.map(([lo,la])=>proj(lo,la));
    if(name)TF(t==='W'?'W':'R',t==='W'?name:name.replace('A ','A'),pts);if(t==='W'){G.river.push(ribbonGeo(pts,/Maas|Amer|Waal|IJssel|Rijn|Lek/.test(name)?.32:.14,0));if(!wl[name]||plen(pts)>wl[name].len)wl[name]={len:plen(pts),pts};}
    else{G.road.push(ribbonGeo(pts,.16,0));const ref=name.replace(' ','');for(const p of along(pts,24,Math.min(6,plen(pts)/2)))AL(ref,'road',()=>new THREE.Vector3(p[0],.02,-p[1]),4.5);}}
  for(const [nm,{pts}] of Object.entries(wl)){const L=plen(pts);for(const p of along(pts,28,L/2>14?8:L/2))AL(nm,'water',()=>new THREE.Vector3(p[0],.02,-p[1]),6);}
  for(const l of d.rwdata||[]){await Y();const a=l.split('|');if(a.length<7)continue;const ll=a[6].split(' ').map(q=>q.split(',').map(Number));if(inRegion(...ll[0]))continue;const pts=ll.map(q=>proj(...q));for(const o of scene.children)if(o.userData.fd&&o.visible&&pts.some(p=>Math.hypot(p[0]-o.userData.fd[0],p[1]-o.userData.fd[1])<3))o.visible=false;/* zwarte schijf (veld zonder baan) weg waar een echte baan ligt, zoals in de regio (Christian 9 dec: kunstmatige schijven weg) */
    const isG=a[2]==='grass',W=Math.max(.09,(+a[3]||(isG?30:45))/1000*2.5);rw[isG?'grass':'paved'].push(ribbonGeo(pts,W,0));}
  /* #109 (Christian 8 dec): taxibanen en platformen, gedempt grijs, onder de baan; ook in de oude regio (die data kende ze niet). Banen zijn ×2,5 breed getekend, taxibanen ±45 m */
  G.taxi=[];for(const l of d.twdata||[]){await Y();const [k,b]=l.split('|');let x=0,y=0;const v=b.split(',').map(Number),pts=[];for(let i=0;i<v.length;i+=2){x+=v[i];y+=v[i+1];pts.push(proj(x/1e5,y/1e5));}if(pts.length<2)continue;
    if(k==='T')G.taxi.push(ribbonGeo(pts,.045,0));else if(pts.length>3){const g=new THREE.ShapeGeometry(new THREE.Shape(pts.map(([x,n])=>new THREE.Vector2(x,n))));g.rotateX(-Math.PI/2);G.taxi.push(g);}}
  for(const l of d.pwdata||[]){await Y();const [k,body]=l.split('|');if(!body)continue;let x=0,y=0;const ll=body.split(' ').map(q=>{const v=q.split(',').map(Number);x+=v[0];y+=v[1];return [x/1e4,y/1e4];});
    if(k[0]!=='P'||ll.length<2||inRegion(...ll[0]))continue;P3.push(...PWM.add(ll.map(q=>proj(...q)),k==='P3'?.055:.045));}
  /* #16 herkenningspunten heel NL (Christian 26 nov): bruggen over grote rivieren (alleen echte bruggen, geen tunnels), knooppunten en hoge bouwwerken uit de tegel
     (data-osm-pbf, OSM ODbL). Zelfde vorm als in de regio; alle brugmodellen van een tegel samen = 3 draw calls; labels via het gewone labelbudget. */
  {const bg=new THREE.Group();for(const m of d.lm||[]){await Y();const k=m[0],nm=m[1];
    if(k==='b'){const [,,ref,river,lo,la,deg]=m;if((inRegion(lo,la)&&(()=>{const [x,n]=proj(lo,la);return BRIDGES.some(b=>Math.hypot(b.x-x,b.n-n)<.8);})())/* #16: in de oude regio alleen wat daar nog niet stond (Nelson Mandelabrug, Sacharovbrug …) */||TILE_BR.some(b=>Math.abs(b.lo-lo)<.015&&Math.abs(b.la-la)<.01))continue;const [x,n]=proj(lo,la),b={ref:nm,road:ref,river,lo,la,x,n,dir:deg*Math.PI/180,tile:id};
      TILE_BR.push(b);bg.add(bridgeGroup(b));const LL=AL(`🌉 ${nm}${ref&&ref!==nm?' ('+ref+')':''} · ${river}`,'lm',()=>new THREE.Vector3(x,.03*schaal()+.06,-n),2);LL.isLm=true;vindbaar({nm,x,n,tile:id});TF('L',nm,[[x,n]]);}
    else if(k==='k'){const [,,lo,la]=m;if(inRegion(lo,la))continue;const [x,n]=proj(lo,la);const LL=AL('✕ Knp '+nm,'lm knp',()=>new THREE.Vector3(x,.05,-n),1.5);LL.isLm=true;LL.isKnp=true;vindbaar({nm:'knooppunt '+nm,x,n,tile:id});}
    else if(k==='t'){const [,,lo,la,h]=m;if(inRegion(lo,la))continue;const [x,n]=proj(lo,la);if(!dubbel(x,n))continue;/* #179: deze masten staan (op een meetmast op zee na) in ENR 5.4 en hebben daar hun model en naam met hoogte; hier alleen nog vindbaar */vindbaar({nm,x,n,tile:id});TF('L',nm,[[x,n]]);}
    else if(LMK.mesh[k]&&k!=='T')lmkAdd(m,AL,id);}
    if(bg.children.length){flattenGroup(bg);grp.add(bg);}}
  await Y();tileMesh(G.F,TM.forest,-.044,-.6,grp);tileMesh(G.Z,TM.sand,-.041,-.54,grp)/* #112: zand boven heide (natural=sand ligt vaak binnen heide; dat is juist het stuifzand) */;tileMesh(G.U,TM.urb,-.04,-.5,grp);await Y();tileMesh(G.H,TM.heath,-.042,-.55,grp);tileMesh(G.Q,TM.lake,-.035,-.45,grp);tileMesh(G.river,TM.river,-.03,-.4,grp);tileMesh(G.road,TM.road,-.02,-.3,grp);for(const g of G.taxi)for(const a of ['uv','normal'])g.deleteAttribute(a);tileMesh(G.taxi,TM.taxi,-.015,-.25,grp);
  tileMesh(rw.paved,TM.paved,.006,2,grp);tileMesh(rw.grass,TM.grass,.006,2,grp);
  if(rail.length){const S=[],D=[];for(const pts of rail)for(let i=1;i<pts.length;i++){S.push(new THREE.Vector3(pts[i-1][0],.006,-pts[i-1][1]),new THREE.Vector3(pts[i][0],.006,-pts[i][1]));D.push(new THREE.Vector3(pts[i-1][0],.007,-pts[i-1][1]),new THREE.Vector3(pts[i][0],.007,-pts[i][1]));}
    const a=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(S),TM.rail),b=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(D),TM.railW);b.computeLineDistances();a.renderOrder=2;b.renderOrder=3;grp.add(a,b);}
  if(P3.length)pwGroup.add(st.pw3=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(P3),PWM.far));if(st.pw3)st.pw3.visible=st.on;if(P1.length)pwGroup.add(st.pw1=new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(P1),TM.pw1));
  terrTree(grp);st.group=grp;grp.visible=st.on;st.state='ready';klaar();busy+=performance.now()-tY;st.ms=Math.round(busy);st.wall=Math.round(performance.now()-T0);}
const wacht=()=>{const c=vliegt()?[toestel().x,toestel().n]:[controls.target.x,-controls.target.z];if(!TILE_AT||Math.hypot(c[0]-TILE_AT[0],c[1]-TILE_AT[1])>=2)tileTick();return TILES.some(t=>TILE_ST[t.id]&&TILE_ST[t.id].state==='loading'&&tileDist(t,c[0],c[1])<30);};
function tileLoad(t){const st=TILE_ST[t.id]={state:'loading',on:true};fetch(`data/osm-nl/${t.id}.json`).then(r=>r.ok?r.json():null).then(j=>{if(j)buildTile(t.id,j);else st.state='missing';}).catch(()=>{st.state='missing';});return st;}
let TILE_AT=null;function tileTick(cc){const c=cc||(vliegt()?[toestel().x,toestel().n]:[controls.target.x,-controls.target.z]);if(!cc){if(TILE_AT&&Math.hypot(c[0]-TILE_AT[0],c[1]-TILE_AT[1])<2)return;TILE_AT=c;}/* cc: tegels vooraf laden rond een punt (#61 camerarit) */
  for(const t of TILES){const d=tileDist(t,c[0],c[1]);let st=TILE_ST[t.id];
    if(!st&&d<TILE_R)st=tileLoad(t);
    if(st){st.on=d<TILE_R+20;if(st.group)st.group.visible=st.on;if(st.pw3)st.pw3.visible=st.on;if(st.pw1)st.pw1.visible=st.on;}}}
return {TILE_ST,TILE_BR,tileLoad,tileTick,wacht};}
