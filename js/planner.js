/* De planner (#54): bestaat er een route zonder klaring en zonder verboden gebied? Voor de ballon: een hoogteplan met de wind.
   maakPlanner(app) geeft planRoute, planBlocked, balloonPlan en balloonSim terug. app = zie 'const APP' in index.html. */
import {gx0,gn0,gx1,gn1} from 'app/geo';
import {contains,governing,needsClr,applies,rmzLive} from 'app/regels';
import {driftStep,balloonStep,basis,geenXpdr} from 'app/vlucht';

export function maakPlanner(app){
const {LAND_KM,lowTown,featsAt,kolom,inNL,obDist}=app;
// ---------- PLANNER ----------
function driftHits(x,n,a,D,id){for(let s2=0;s2<D;s2+=.2){[x,n]=driftStep(x,n,a,.2);if(featsAt(x,n).some(f=>f.ident===id&&f.lo<=a&&f.hi>a))return true;}return false;}
/* hoe dicht kom je bij g als je D km op één hoogte blijft drijven? */
function driftMist(x,n,a,D,g){let m=Math.hypot(x-g[0],n-g[1]);for(let s2=0;s2<D;s2+=.2){[x,n]=driftStep(x,n,a,.2);m=Math.min(m,Math.hypot(x-g[0],n-g[1]));}return m;}
const BAL_ALTS=[300,600,900,1000,1200,1500,1800,2100,2400,2700,3000];/* 0c: 1000 ft erbij (laagste hoogte boven bebouwing) */
function balloonPlan(x0,n0,g,d,a0=1000){// bestaat er een hoogteplan (eerst a1, dan a2) dat binnen 1,2 km van het doel komt zonder P/R/TRA/CTR?
  // 25 nov: eerlijk gerekend: de ballon stijgt/daalt 500 ft/min vanaf de starthoogte en drijft intussen mee (was: direct op hoogte)
  for(const a1 of BAL_ALTS)for(const a2 of BAL_ALTS)for(const fr of [.25,.5,.75]){const p=balloonSim(x0,n0,g,d,a0,a1,a2,fr);if(p)return [a1,a2,fr];}
  return null;}

function balloonSim(x0,n0,g,d,a0,a1,a2,fr,cb){let x=x0,n=n0,a=a0;const D=d*1.4,B={vs:0,heat:0};
  for(let s2=0;s2<D;s2+=.2){const t=s2<d*fr?a1:a2;[x,n,a]=balloonStep(x,n,a,B,t,.2);if(cb)cb(x,n,a);const near=Math.hypot(g[0]-x,g[1]-n)<LAND_KM;if(!cb&&lowTown(x,n,a,g))return false;/* 0c: SERA.5005(f)(1) — niet onder 1000 ft boven bebouwing (cb = alleen naspelen) */
    const col=kolom(x,n);if([a-199,a,a+199].some(b=>/* #148: zelfde marge als de 5e ster (200 ft) */col.some(f=>contains(f,b,col.g)&&f.layer!=='LFA'&&(planNo(f)||needsClr(f)||(f.layer==='RMZ'&&rmzLive(f))))))return false;/* #115: de app eist in een actieve RMZ een oproep; de ballonplanner rekent er nu ook mee (bteuge dreef de RMZ Teuge in) *//* #49a: ook de laatste stap bij het doel toetsen (boost eindigde in CTR Gilze-Rijen; misVerify ving het, de planner niet) */
    if(near)return true;}
  return false;}
// ---------- routeplanner (3D): bestaat er een route? Basis voor 'elke missie 100% haalbaar' en de missiegenerator ----------
// Raster 0,4 km × hoogtebanden van 500 ft. Nooit in: P/R/UAS/PJA/TRA/TSA, ENR 5.5-terreinen (r + 0,4 km, tot top + 700 ft), buiten NL.
// noClr: ook geen klaringsgebieden (CTR/TMA klasse A–D) → zo'n route lukt altijd, ook als de toren weigert. RMZ mag (oproepen kan altijd).
// Hoogte wisselen = cirkelend stijgen/dalen op een plek waar beide banden ruim (0,6 km) vrij zijn.
const PLAN_ALTS=ac=>basis(ac)==='motor'?[500,1000,1500,2000,2500,3000,3500,4500]:[500,1000,1500,2000,2500,3000,3500];
/* ATZ Budel hoort er ook bij: alleen voor verkeer van en naar Budel (ENR 2.2); tot 24 dec viel die onder Kleine-Brogel CTR */const planNo=f=>PLAN_BAD.includes(f.layer)||/^EHBDATZ/.test(f.ident)||geenXpdr(f);
const PLAN_BAD=['P','R','UAS','PJA','TRA','TSA'];
function planBlocked(x,n,alt,noClr,m,goal){for(const [dx,dn] of [[0,0],[m,0],[-m,0],[0,m],[0,-m]]){const px=x+dx,pn=n+dn;
  if(px<gx0+1||px>gx1-1||pn<gn0+1||pn>gn1-1||!inNL(px,pn))return true;const col=kolom(px,pn);
  for(const a of [alt-199,alt,alt+199]){const fs=applies(col,a);if(fs.some(f=>planNo(f)||f.cls==='A'))return true;if(noClr&&(needsClr(governing(fs))||(noClr!=='rmz'&&fs.some(rmzLive))))return true;}/* #15 Twente (11 dec): 'zonder klaring' = ook zonder oproep; de app rekent een actieve RMZ zonder oproep als mislukt (zelfde regel als de ballon, #115) */// ±200 ft marge (#148: zelfde als de 5e ster; was 150): niet op de grens vliegen
  if(app.HG.some(h=>Math.hypot(h.x-px,h.n-pn)<Math.max(h.r+.4,app.hgR(h))&&alt<=h.topA+(app.hgR(h)>h.r+.4&&Math.hypot(h.x-px,h.n-pn)>h.r+.4?200:700)/* tot 1 NM rond een lierveld kan de kabel hangen: tot de bovengrens + 200 ft */&&!(goal&&Math.hypot(h.x-goal[0],h.n-goal[1])<1.5)))return true;if(app.OB.some(o=>o.top+200>alt&&obDist(o,px,pn)<app.OB_KM+.1))return true;/* #166 */}return false;}// terrein bij het doel telt niet: daar wil je juist heen
function planRoute(from,to,alt0,opt={}){const S=.4,A=PLAN_ALTS(opt.ac||app.ACTYPE),K=A.length,pad=opt.pad||10,GL_CAP=basis(opt.ac||app.ACTYPE)==='glider'&&!opt.thermal;/* BACKLOG P2 (25 nov): zweefkist zonder thermiek hooguit ±1000 ft boven de starthoogte (was 1000 → 3500 ft over Volkel). Na de wijziging: mission_report --fly, vaste zweefmissies moeten haalbaar blijven */
  const bx0=Math.min(from[0],to[0])-pad,bn0=Math.min(from[1],to[1])-pad,W=Math.ceil((Math.max(from[0],to[0])+pad-bx0)/S)+1,H=Math.ceil((Math.max(from[1],to[1])+pad-bn0)/S)+1;
  const pos=(i,j)=>[bx0+i*S,bn0+j*S],ci=x=>Math.round((x-bx0)/S),cj=n=>Math.round((n-bn0)/S);
  const memo=new Map(),blk=(i,j,k,m=.3)=>{const key=((i*H+j)*K+k)*2+(m>.4?1:0);let b=memo.get(key);if(b===undefined){const [x,n]=pos(i,j);b=planBlocked(x,n,A[k],opt.noClr,m,to)||!!(opt.dicht&&opt.dicht(x,n,A[k]));memo.set(key,b);}return b;};
  const k0=A.reduce((b,a,k)=>Math.abs(a-alt0)<Math.abs(A[b]-alt0)?k:b,0),si=ci(from[0]),sj=cj(from[1]),ti=ci(to[0]),tj=cj(to[1]);
  const id=(i,j,k)=>(i*H+j)*K+k,g=new Map(),prev=new Map(),heap=[],push=(f,s)=>{heap.push([f,s]);let c=heap.length-1;while(c>0){const p=(c-1)>>1;if(heap[p][0]<=heap[c][0])break;[heap[p],heap[c]]=[heap[c],heap[p]];c=p;}},
    pop=()=>{const top=heap[0],last=heap.pop();if(heap.length){heap[0]=last;let c=0;for(;;){const l=2*c+1,r=l+1;let m=c;if(l<heap.length&&heap[l][0]<heap[m][0])m=l;if(r<heap.length&&heap[r][0]<heap[m][0])m=r;if(m===c)break;[heap[m],heap[c]]=[heap[c],heap[m]];c=m;}}return top;};
  const h=(i,j)=>Math.hypot(i-ti,j-tj),s0=id(si,sj,k0);g.set(s0,0);push(h(si,sj),s0);let end=null,n=0;const lim=opt.limit||250000;
  while(heap.length&&n++<lim){const [f,s]=pop(),gs=g.get(s);if(f-h(Math.floor(s/K/H),Math.floor(s/K)%H)>gs+1e-9)continue;
    const k=s%K,j=Math.floor(s/K)%H,i=Math.floor(s/K/H);if(Math.hypot(i-ti,j-tj)*S<=(opt.reach||.8)){end=s;break;}
    const nb=[];for(const [di,dj] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]])nb.push([i+di,j+dj,k,Math.hypot(di,dj)]);
    for(const dk of [-1,1])if(k+dk>=0&&k+dk<K&&!(GL_CAP&&dk>0&&A[k+dk]>alt0+1000)&&!blk(i,j,k,.6)&&!blk(i,j,k+dk,.6))nb.push([i,j,k+dk,(dk>0?2.2:1.2)/S*(opt.vcost||1)]);// stijgen ±2,2 km, dalen ±1,2 km vliegen
    for(const [a,b,c,w] of nb){if(a<0||b<0||a>=W||b>=H||(c===k&&blk(a,b,c)))continue;const t=id(a,b,c),ng=gs+w+(c!==k0?.15*Math.abs(c-k0)*w:0);
      if(ng<(g.has(t)?g.get(t):Infinity)){g.set(t,ng);prev.set(t,s);push(ng+h(a,b),t);}}}
  if(end===null)return null;const raw=[];for(let s=end;s!==undefined;s=prev.get(s)){const k=s%K,j=Math.floor(s/K)%H,i=Math.floor(s/K/H);const [x,n]=pos(i,j);raw.push({x,n,alt:A[k]});}raw.reverse();raw[0]={x:from[0],n:from[1],alt:raw[0].alt};/* route begint op de echte positie, niet in het midden van het vakje */
  // inkorten: zelfde hoogte, rechte lijn vrij → tussenpunten weg
  const free=(a,b)=>{const d=Math.hypot(b.x-a.x,b.n-a.n);for(let t=0;t<=d;t+=.15){const x=a.x+(b.x-a.x)*t/(d||1),n=a.n+(b.n-a.n)*t/(d||1);if(blk(ci(x),cj(n),A.indexOf(a.alt)))return false;}return true;};
  const out=[raw[0]];let q=0;while(q<raw.length-1){let m=raw.length-1;while(m>q+1&&!(raw[m].alt===raw[q].alt&&raw.slice(q,m+1).every(r=>r.alt===raw[q].alt)&&free(raw[q],raw[m])))m--;out.push(raw[m]);q=m;}
  out.len=out.reduce((t,p,k)=>k?t+Math.hypot(p.x-out[k-1].x,p.n-out[k-1].n):0,0);out.alts=[...new Set(out.map(p=>p.alt))];return out;}
return {driftHits,driftMist,balloonPlan,balloonSim,planNo,PLAN_BAD,planBlocked,planRoute};}
