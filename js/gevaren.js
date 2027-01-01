/* Gevaren met een plek (#54): scherm- en deltavliegvelden, modelvliegvelden, lieren en hoge obstakels; wat er in de buurt ligt en de melding erbij.
   maakGevaren(app) geeft de functies terug. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {FT,proj,insideRing,segDist} from 'app/geo';
import {GK,HGT,terreinBlok} from 'app/gebied';
import {mergeStatic,vcGeo,OB_VORM} from 'app/vormen';
import {terrM0,terr} from 'app/relief';

export function maakGevaren(app){
// ---------- lierterreinen scherm-/deltavliegen (LVNL Geoportaal, laag Aerodrome/Hangglider, CC BY 4.0, ingang 29 okt 2026) ----------

const HG=app.DATA.enr55.trim().split('\n').map(l=>{const [typ,nm,ident,lo,la,r,top,ref,op,com,nw]=l.split('|');const [x,n]=proj(+lo,+la);
  const g=terrM0(x,n)*3.281;return {typ,nm,ident,x,n,r:+r,top:+top,ref,gft:g,topA:+top+(ref==='AGL'?g:0)/* #19: bovengrens in ft AMSL (AGL + maaiveld ter plaatse); top blijft de AIP-waarde voor de tekst */,op,com,nowinch:nw==='nowinch',lim:'grond – '+top+' ft'+(ref==='AGL'?' AGL':'')/* zelfde schrijfwijze als bij het luchtruim (UX-ronde 30 dec); AMSL is de gewone maat */};}).filter(h=>HGT[h.typ]);
// Gedeelde terreinen (A3, Christian 23 nov): twee ENR 5.5-cirkels die overlappen = één terrein, één melding. De AIP zegt niets over
// gelijktijdig gebruik; alleen voor Malden weten we (Christian, lid) dat model- en zweefvliegen nooit tegelijk gebeuren → lokale afspraak.
/* #135 (12 dec): HG_LOCAL (Malden 'nooit tegelijk') niet meer getoond: Christian wil twee gebieden, elk met eigen AIP-verwijzing */
for(const h of HG)h.shared=HG.filter(g=>g!==h&&g.typ!==h.typ&&Math.hypot(g.x-h.x,g.n-h.n)<g.r+h.r);
/* #135: hgShareTxt ('gedeeld terrein') vervallen */
/* Christian 25 nov: ring zweefde (y=.05 = 50 m) boven de cilindervoet (y=0); nu beide op de grond, net boven de bodemlagen (zand .004) */const HG_FOOT=.006;const hgGroup=new THREE.Group();app.scene.add(hgGroup);const hgCyl=new THREE.Group();hgCyl.position.y=HG_FOOT;hgGroup.add(hgCyl);
{const M={};for(const [k,t] of Object.entries(HGT))M[k]={ring:new THREE.MeshBasicMaterial({color:t.c,transparent:true,opacity:.55,depthWrite:false,side:THREE.DoubleSide}),
   cyl:new THREE.MeshBasicMaterial({color:t.c,transparent:true,opacity:.22,depthWrite:false,side:THREE.DoubleSide}),edge:new THREE.LineBasicMaterial({color:t.c,transparent:true,opacity:.9})};
 for(const k in M)for(const q in M[k])app.distFade(M[k][q]);/* #97: terreinen op 40 km zijn alleen ruis aan de horizon */
 for(const h of HG){const m=M[h.typ];const r=new THREE.Mesh(new THREE.RingGeometry(h.r*.8,h.r,40).rotateX(-Math.PI/2),m.ring);/* Christian 23 nov: één cilinder met de AIP-straal; de ring is alleen de voet (was min. 850 m → leek een tweede, grotere cirkel) */r.position.set(h.x,h.gft*FT,-h.n);hgCyl.add(r);
  const G0=h.gft*FT,H=Math.max(.01,h.topA*FT-G0),c=new THREE.Mesh(new THREE.CylinderGeometry(h.r,h.r,H,32,1,true),m.cyl);c.position.set(h.x,G0+H/2,-h.n);/* #19: voet op het maaiveld */c.userData.hg=h.nm;c.userData.typ=h.typ;c.userData.h=h;c.layers.set(1);hgCyl.add(c);const cd=new THREE.Mesh(c.geometry,m.cyl);cd.position.copy(c.position);hgCyl.add(cd);
  const top=new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([...Array(32)].map((_,i)=>new THREE.Vector3(Math.cos(i/32*2*Math.PI)*h.r,0,Math.sin(i/32*2*Math.PI)*h.r))),m.edge);top.position.set(h.x,G0+H,-h.n);hgCyl.add(top);
  if(h.typ==='gld')continue;/* zweefvliegvelden hebben al een veldlabel */
  const t=HGT[h.typ],L=app.addLabel(t.icon+' '+t.lbl+' · '+h.nm+' · <span class="lim">'+h.lim+'</span>'+'','lm hg',()=>new THREE.Vector3(h.x,h.topA*FT*app.EXAG,-h.n),h.typ==='uas'?2:3);L.isHg=true;}
 /* #140: één vaste markeercilinder voor het aangetikte terrein (geen nieuw GPU-werk tijdens het vliegen) */
 app.HGSEL=new THREE.Mesh(new THREE.CylinderGeometry(1,1,1,32,1,true),new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.45,depthWrite:false,side:THREE.DoubleSide}));app.HGSEL.visible=false;app.HGSEL.userData.sel=true;app.HGSEL.userData.g0=app.HGSEL.geometry;app.HGSEL.renderOrder=5;
 mergeStatic(hgCyl);{const g=new THREE.Group();g.position.y=HG_FOOT;g.add(app.HGSEL);app.scene.add(g);}/* eigen groep: ook voor een NOTAM, los van de terreinenlaag *//* 4 dec + 21 dec (#5): ring, cilinder en bovenrand per soort samengevoegd (was tot 269 draw calls). De losse cilinders (laag 1) worden niet getekend: alleen aantikbaar (pickHits). */}

/* 30 dec (Christian, Malden: 'ziet er lelijk uit'; alleen het lierveld lichtte op): zelfde opbouw als elke melding (regels · ▾ meer · AIP), en alles wat in de melding staat licht op. Liggen er twee velden op één plek, dan staat onder ▾ meer per veld: naam, uitleg, eigen knop */
const meldLicht=ids=>`<i hidden data-h="${ids.join(' ')}"></i>`;
/* #199: de rijen zeggen al wat er is; hier alleen nog wanneer, en bij een lier hoe ver de kabel reikt (ENR 5.5). Bij twee velden op dezelfde AIP-pagina volstaat één boekje */
const hgKern=g=>g.typ==='gas'?'kan altijd · motor kan haperen':'overdag (UDP)'+((g.typ==='hg'||g.typ==='gld')&&!g.nowinch?' · kabel tot 1 NM':'');
/* #218 (Christian 30 en 31 dec, Malden): elk veld heeft zijn eigen rij in ENR 5.5, dus ook zijn eigen knop onder zijn eigen kopje, ook als de pagina dezelfde is */
function hgWarn(h){const A=[h,...h.shared],twee=A.length>1,groot=t=>t[0].toUpperCase()+t.slice(1);
  return `${GK}${meldLicht(A.map(g=>g.ident))}${terreinBlok(h,'',app.PLANE.alt)}<div class="vt"><details class="mr"><summary aria-label="Meer uitleg"></summary>${A.map(g=>twee?`<p class="rtadv"><b>${HGT[g.typ].what} ${g.nm}</b>: ${hgKern(g)}</p>${app.aipP({ident:g.ident,layer:'GLD'}).replace('aria-label="','aria-label="'+HGT[g.typ].what+': ')}`:`<p class="rtadv">${groot(hgKern(g))}</p>`).join('')}</details>${twee?'':app.aipA({ident:h.ident,layer:'GLD'},'')}</div>`;}
/* #166 (24 dec): hoge obstakels uit ENR 5.4 (≥ 328 ft boven de grond; tools/build_obstakels.py). De Gerbrandytoren (1234 ft) en de toren bij Smilde (1033 ft) steken boven de gewone vlieghoogte uit, en niets waarschuwde.
   Meer punten = windpark of lijn: afstand tot de lijn ertussen, of 0 erbinnen (vereenvoudigd). Modellen: zie obGroup hieronder. */
/* #179: de naam die iedereen kent en de vorm waar ENR 5.4 alleen 'obstakel' zegt (OSM). Op de plek uit de AIP, niet op het nummer: verhuist of vervalt het punt, dan vervalt de naam mee. */
const OB_NAAM={'4.9169,52.3450':'Rembrandttoren','4.9261,51.9703':'KNMI-mast Cabauw','4.3603,52.0122':'Nieuwe Kerk Delft','4.3358,52.0808':'Zendmast Bezuidenhout','4.3242,52.0717':'Het Strijkijzer','6.9011,52.2161':'Alphatoren','5.7042,51.5264':'KPN-toren De Mortel','3.8844,51.5108':'Televisietoren Goes','6.6175,53.1983':'Zendmast Groningen','4.6697,52.3881':'KPN-toren Haarlem','5.8467,50.8750':'Zendmast Emmaberg','5.8356,51.1769':'Mast Ittervoort','5.7917,53.1981':'Achmeatoren','5.4378,52.5261':'KPN-toren Lelystad','6.4417,52.2369':'Televisietoren Markelo','5.6047,51.4381':'Televisietoren Mierlo','5.9756,51.1839':'Televisietoren Roermond','4.4486,51.8758':'Telecomtoren Waalhaven','4.4667,51.9056':'Euromast','4.4786,51.9250':'De Hofpoort','4.4933,51.9089':'Maastoren','4.7625,52.3075':'Verkeerstoren Schiphol','5.6989,52.9092':'Toren van Spannenburg','5.1214,52.0906':'Domtoren','5.1431,52.0778':'Galghenwert','3.6692,51.6219':'De Lange Neel','4.7961,52.4978':'Toren van Wormer','5.0536,52.0100':'Gerbrandytoren','4.4808,51.9103':'Zalmhaventoren','4.4878,51.9092':'Erasmusbrug'},OB_WAT={'4.3603,52.0122':'kerk','5.1214,52.0906':'kerk','4.7625,52.3075':'verkeerstoren','4.8414,51.7056':'gebouw','5.9069,51.1567':'gebouw'};
var OB=(app.DATA.obstakels||'').trim().split('\n').filter(Boolean).map(l=>{const [id,pl,soort,top,hgt,P,sup]=l.split('|'),pts=P.split(';').map(q=>proj(...q.split(',').map(Number)));
  if(sup)app.AIPREF['OB'+id]={page:'SUP '+sup.slice(0,7).replace('-','/'),sup};/* #165: tijdelijk obstakel, bron is de SUP en niet ENR 5.4 */
  return {id,wat:OB_WAT[P],nm:OB_NAAM[P]||(soort[0].toUpperCase()+soort.slice(1)+' '+pl.replace(/^([^,]+), (Windpark .*)$/,'$2')).replace(/^Windpark Windpark/,'Windpark')+(sup?' (tijdelijk)':''),soort,top:+top,hgt:+hgt,pts,x:pts.reduce((a,q)=>a+q[0],0)/pts.length,n:pts.reduce((a,q)=>a+q[1],0)/pts.length};}).map(o=>({...o,r:Math.max(...o.pts.map(q=>Math.hypot(q[0]-o.x,q[1]-o.n)))}));
const OB_KM=.6;
function obDist(o,x,n){const c=Math.hypot(o.x-x,o.n-n)-o.r;if(c>6)return c;let d=1e9;for(let i=0;i<o.pts.length;i++){d=Math.min(d,Math.hypot(o.pts[i][0]-x,o.pts[i][1]-n));if(i)d=Math.min(d,segDist([x,n],o.pts[i-1],o.pts[i]));}return o.soort==='windpark'&&o.pts.length>3&&insideRing([x,n],o.pts)?0:d;}
function obNear(x,n,km,alt){return OB.filter(o=>o.top>=alt&&obDist(o,x,n)<km).sort((a,b)=>b.top-a.top);}
/* eerste obstakel op je pad (tot maxD km) dat minder dan 300 ft onder je ligt of hoger is */
function obAhead(h,maxD){const near=OB.filter(o=>o.top+300>app.PLANE.alt&&Math.hypot(o.x-app.PLANE.x,o.n-app.PLANE.n)-o.r<maxD+OB_KM);if(!near.length)return null;for(let d=0;d<=maxD;d+=.25){const x=app.PLANE.x+Math.sin(h)*d,n=app.PLANE.n+Math.cos(h)*d,o=near.find(q=>obDist(q,x,n)<OB_KM);if(o)return {o,d};}return null;}
const obIc=o=>/^wind/.test(o.soort)?'🌀':({gebouw:'🏢',kerk:'⛪',brug:'🌉'})[obVorm(o)]||'🗼',obTxt=o=>`${obIc(o)} <b>${o.nm}</b>: top <b>${o.top} ft</b> (AMSL)`;
/* #179 (Christian 26 dec: 'geen bruine lijnen meer, ieder obstakel een mooie visual'): elk punt een model in de vorm van zijn soort, top = AIP-hoogte op de schaal van het luchtruim. Alles samen één mesh (één draw call); de breedte is vast (#182: van ver werden ze breder); ver weg zijn ze niet te zien, zie OBZ.
   */
const obVorm=o=>o.wat||(o.soort==='antenne'?'mast':OB_VORM[o.soort]?o.soort:'mast');
const obGroup=new THREE.Group();app.scene.add(obGroup);
{const V={},G=[];for(const o of OB){if(/^wind/.test(o.soort))continue;const k=obVorm(o),g0=V[k]||(V[k]=vcGeo(OB_VORM[k]())),H=o.hgt*FT,lijn=o.soort==='hoogspanningslijn'&&o.pts.length>1,a=lijn?Math.atan2(o.pts[1][1]-o.pts[0][1],o.pts[1][0]-o.pts[0][0])+Math.PI/2:(o.x*7.919%1)*.6;
   for(const [x,n] of o.pts){const g=g0.clone().scale(1,H,1).rotateY(a),N=g.attributes.position.count,A=new Float32Array(N*2);for(let i=0;i<N;i++){A[i*2]=x;A[i*2+1]=-n;}g.setAttribute('aO',new THREE.BufferAttribute(A,2));G.push(g);}
   if(lijn)for(let i=1;i<o.pts.length;i++){/* draden tussen de masten, in een lichte boog */const [p,q]=[o.pts[i-1],o.pts[i]],L=Math.hypot(q[0]-p[0],q[1]-p[1])||1,ux=(q[1]-p[1])/L,uz=(q[0]-p[0])/L,P=[],A=[];for(const [w,h] of [[-.016,.73],[.016,.73],[-.011,.87],[.011,.87]]){const pt=t=>[p[0]+(q[0]-p[0])*t,H*(h-.35*t*(1-t)),-(p[1]+(q[1]-p[1])*t)];for(let k=0;k<8;k++){const a=pt(k/8),b=pt((k+1)/8);for(const [c,e] of [[a,-1],[b,-1],[b,1],[a,-1],[b,1],[a,1]]){P.push(ux*(w+e*.0005),c[1],uz*(w+e*.0005));A.push(c[0],c[2]);}}}
     const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('color',new THREE.Float32BufferAttribute(P.map((_,i)=>[.36,.4,.44][i%3]),3));g.setAttribute('aO',new THREE.Float32BufferAttribute(A,2));G.push(g);}}
 const m=terr(new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide})),ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);Object.assign(sh.uniforms,app.LMK.u);sh.vertexShader='attribute vec2 aO;uniform float uLB;\n'+sh.vertexShader.replace('#include <begin_vertex>',`vec3 transformed=vec3(aO.x+position.x*uLB,position.y,aO.y+position.z*uLB);/*obz*/`);app.OBZ.patch(sh,'vec3(aO.x,0.0,aO.y)');};m.customProgramCacheKey=()=>'obst';
 const L=new THREE.Mesh(mergeGeometries(G),m);L.name='obstakels';L.frustumCulled=false;obGroup.add(L);
 for(const o of OB){const bij=()=>{if(o.pts.length<2)return o.pts[0];const c=app.MODE==='fly'?[app.PLANE.x,app.PLANE.n]:[app.controls.target.x,-app.controls.target.z];if(Math.hypot(o.x-c[0],o.n-c[1])>40)return o.pts[0];let b=o.pts[0],d=1e9;for(const q of o.pts){const e=Math.hypot(q[0]-c[0],q[1]-c[1]);if(e<d){d=e;b=q;}}return b;};/* de naam hangt aan de dichtstbijzijnde molen of toren van de groep */
  const l=app.addLabel(`${obIc(o)} ${o.nm} · <span class="lim">${o.top} ft</span>`,'lm hg',()=>{const q=bij();return new THREE.Vector3(q[0],o.top*FT*app.EXAG,-q[1]);},o.top<700?2.4:1.9);l.isHg=true;l.isOb=true;l.top=o.top;l.dicht=o.top<700;}}/* 24 dec (Christian: 'allemaal bruine torens, wat zijn dat?'): elk obstakel heeft dichtbij een naam */
/* 24 dec (Christian: 'klopt de hoogte van de torens?'): het luchtruim staat op hoogteschaal EXAG, de molenmodellen op de helft daarvan, en molens zonder bekende hoogte op 100 m. Wat in ENR 5.4 staat, krijgt nu de AIP-hoogte op dezelfde schaal; wiektip (1,45 × de mast) = top. */
let OBF=0;function obModel(){const f=app.EXAG/Math.max(1,app.EXAG/2);if(f===OBF)return;OBF=f;const M=new THREE.Matrix4();app.WTB.list.forEach(([x,n,h],i)=>{let o=null,d=.35;for(const q of OB)if(/^wind/.test(q.soort)&&Math.hypot(q.x-x,q.n-n)<q.r+.4)for(const p of q.pts){const e=Math.hypot(p[0]-x,p[1]-n);if(e<d){d=e;o=q}}if(!o&&!(o=OB.find(q=>q.soort==='windpark'&&Math.hypot(q.x-x,q.n-n)<q.r+.4&&obDist(q,x,n)<.35)))return;/* de dichtstbijzijnde molen uit de AIP telt; pas daarna het park waar hij in staat */const H=o.hgt*FT*f/1.45;for(const g of app.windGroup.children)if(g.isInstancedMesh){g.setMatrixAt(i,M.makeScale(H,H,H).setPosition(x,0,-n));g.instanceMatrix.needsUpdate=true;}});}
/* 24 dec: ENR 5.5: 'The winch cable forms an almost invisible obstacle APRX 1 NM around the geographical position'; de app rekende met de cirkel van 250 m. hgR = straal waarbinnen je de kabel kunt raken */
var hgR=h=>(h.typ==='gld'||h.typ==='hg')&&!h.nowinch?Math.max(h.r,1.852):h.r;
function hgNear(x,n,r){return HG.filter(h=>Math.hypot(h.x-x,h.n-n)<r).sort((a,b)=>Math.hypot(a.x-x,a.n-n)-Math.hypot(b.x-x,b.n-n));}
return {HG,HG_FOOT,hgGroup,hgCyl,meldLicht,hgWarn,OB,OB_KM,obDist,obNear,obAhead,obTxt,obGroup,obModel,hgR,hgNear};}
