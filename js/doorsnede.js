/* De doorsnede (#54): verticaal profiel van alle luchtruimen langs een lijn. drawProfile() tekent ook het hoogteprofiel van de routebriefing (js/route.js).
   maakDoorsnede(app) hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';

export let xsLine=null;
export function maakDoorsnede(app){
const {scene,vis,$,oneMenu,featsAt,PROBE,NOTAM,ntBlock,whereText,short}=app;
// ---------- DOORSNEDE langs een lijn (backlog M4: 'Terlet → Texel'): verticaal profiel van alle luchtruimen ----------
const XS={a:null,b:null,pick:false};
function xsClose(){document.body.classList.remove('xsopen');$('xs').classList.add('hidden');XS.pick=false;$('xsHint').style.display='none';if(xsLine){scene.remove(xsLine);xsLine.geometry.dispose();xsLine=null;}}
function xsStart(){XS.a=[PROBE.x,PROBE.n];XS.pick=true;$('info').style.display='none';$('xsHint').style.display='block';}
function xsSample(a,b,N){const out=[];for(let i=0;i<=N;i++){const t=i/N,x=a[0]+(b[0]-a[0])*t,n=a[1]+(b[1]-a[1])*t;out.push(featsAt(x,n).filter(f=>vis[f.group.id]&&f.active!==false&&f.layer!=='LFA'));}return out;}
function showXS(){oneMenu('xs');$('info').style.display='none';const [a,b]=[XS.a,XS.b],D=Math.hypot(b[0]-a[0],b[1]-a[1]);if(D<0.3){xsClose();return;}
  $('xsTitle').textContent=`Doorsnede: ${whereText(a[0],a[1]).replace(/^boven /,'')} → ${whereText(b[0],b[1]).replace(/^boven /,'')} · ${D.toFixed(1).replace('.',',')} km`;
  $('xs').classList.remove('hidden');document.body.classList.add('xsopen');
  if(xsLine){scene.remove(xsLine);xsLine.geometry.dispose();}
  {const L2=Math.hypot(b[0]-a[0],b[1]-a[1]),gm=new THREE.BoxGeometry(.18,.02,L2);xsLine=new THREE.Mesh(gm,new THREE.MeshBasicMaterial({color:0x1c2024}));xsLine.position.set((a[0]+b[0])/2,.09,-(a[1]+b[1])/2);xsLine.rotation.y=Math.atan2(b[0]-a[0],-(b[1]-a[1]));/* issue 130: z = −noord, anders gespiegeld (schuine lijn staat scheef) */xsLine.renderOrder=5;scene.add(xsLine);}
  drawXS();}
function drawXS(){const D=Math.hypot(XS.b[0]-XS.a[0],XS.b[1]-XS.a[1]),nt=xsNotams(XS.a,XS.b,D);XS.drawn={runs:drawProfile($('xsCanvas'),N=>xsSample(XS.a,XS.b,N),D,{nt}).runs,nt};}
/* #146: waar snijdt de lijn een NOTAM-cirkel? [km in, km uit] */
function xsNotams(a,b,D){const ux=(b[0]-a[0])/D,un=(b[1]-a[1])/D,out=[];if(!NOTAM.on||NOTAM.st!=='ok')return out;for(const m of NOTAM.vol||[]){const dx=m.xy[0]-a[0],dn=m.xy[1]-a[1],t=dx*ux+dn*un,q=Math.max(m.rKm,.15)**2-(dx*dx+dn*dn-t*t);if(q<=0)continue;const h=Math.sqrt(q),d0=Math.max(0,t-h),d1=Math.min(D,t+h);if(d1>d0)out.push({nr:m.nr,lo:m.loFt,hi:m.hiFt,d0,d1});}return out;}
/* gedeeld door doorsnede en routebriefing (#61): S = kolommen op gelijke afstand; opt.alt = geplande hoogte, opt.segs = conflictstukken [km,km], opt.legs = keerpunten (km), opt.alt2 = omweg */
function drawProfile(c,S0,D,opt){const r=c.getBoundingClientRect(),dpr=devicePixelRatio||1;c.width=r.width*dpr;c.height=r.height*dpr;const g=c.getContext('2d');g.scale(dpr,dpr);
  const W=r.width,H=r.height,L=34,B=18,T=6,TOP=Math.min(app.CAP,10000),S=typeof S0==='function'?S0(Math.max(60,Math.round(W/4))):S0,N=S.length-1;
  const X=i=>L+(W-L-4)*i/N,Y=ft=>T+(H-T-B)*(1-Math.sqrt(Math.max(0,Math.min(ft,TOP))/TOP));// wortelschaal: laag (VFR) krijgt meer ruimte
  g.clearRect(0,0,W,H);g.fillStyle='#eef3e8';g.fillRect(L,Y(0),W-L-4,B-2);
  // luchtruim: per volume aaneengesloten stukken
  const runs=new Map();for(let i=0;i<=N;i++)for(const f of S[i]){if(f.lo>=TOP)continue;const R=runs.get(f)||[];const last=R[R.length-1];if(last&&last[1]===i-1)last[1]=i;else R.push([i,i]);runs.set(f,R);}
  const order=[...runs.keys()].sort((p,q)=>(q.hi-q.lo)-(p.hi-p.lo));// grote eerst, kleine erbovenop
  const labels=[];
  for(const f of order){g.fillStyle=f.color;g.strokeStyle=f.color;for(const [i0,i1] of runs.get(f)){const x0=X(i0),x1=X(i1),y0=Y(Math.min(f.hi,TOP)),y1=Y(f.lo);g.globalAlpha=f.cls==='E'?.18:.32;g.fillRect(x0,y0,Math.max(2,x1-x0),y1-y0);g.globalAlpha=.9;g.lineWidth=1.5;g.strokeRect(x0,y0,Math.max(2,x1-x0),y1-y0);
    if(['P','R'].includes(f.layer)){g.save();g.beginPath();g.rect(x0,y0,x1-x0,y1-y0);g.clip();g.globalAlpha=.5;for(let k=-H;k<W;k+=8){g.beginPath();g.moveTo(x0+k,y1);g.lineTo(x0+k+(y1-y0),y0);g.stroke();}g.restore();}
    if(x1-x0>46)labels.push({f,x:(x0+x1)/2,y:(y0+y1)/2,w:x1-x0,h:y1-y0});}}
  g.globalAlpha=1;const ntL=[];for(const m of opt.nt||[]){if(m.lo>=TOP)continue;const x0=L+(W-L-4)*m.d0/D,x1=L+(W-L-4)*m.d1/D,y1=Y(m.lo),y0=Math.min(Y(Math.min(m.hi,TOP)),y1-6);ntBlock(g,x0,y0,Math.max(3,x1-x0),y1-y0);ntL.push([(x0+x1)/2,y0,y1,'NOTAM '+m.nr,x1-x0]);}
  g.globalAlpha=1;g.fillStyle='#1c2024';g.font='11px system-ui,sans-serif';g.textAlign='right';g.textBaseline='middle';
  for(const ft of [500,1000,1500,2000,3000,4500,6500,9500].filter(v=>v<=TOP)){g.fillText(ft>=6000?'FL'+String(ft/100).padStart(3,'0'):ft+'',L-4,Y(ft));g.globalAlpha=.25;g.fillRect(L,Y(ft),W-L-4,1);g.globalAlpha=1;}
  g.fillText('GND',L-4,Y(0)-6);g.textAlign='center';g.textBaseline='top';for(let k=0;k<=D;k+=D>40?10:D>15?5:2)g.fillText(k+' km',X(N*k/D),H-B+3);
  g.font='600 11px system-ui,sans-serif';g.textBaseline='middle';const placed=[];
  for(const [x,y0,y1,t,w] of ntL){const tw=g.measureText(t).width,cx=Math.max(L+tw/2+4,Math.min(W-tw/2-8,x)),cy=w>tw+8&&y1-y0>18?(y0+y1)/2:Math.max(T+9,y0-9),c=[cx-tw/2-3,cy-8,cx+tw/2+3,cy+8];if(placed.some(q=>c[0]<q[2]&&c[2]>q[0]&&c[1]<q[3]&&c[3]>q[1]))continue;placed.push(c);g.fillStyle='rgba(255,255,255,.9)';g.fillRect(c[0],c[1],c[2]-c[0],16);g.fillStyle='#1c2024';g.fillText(t,cx,cy);}/* NOTAM-label eerst: gevaren gaan voor */
  for(const l of labels.sort((p,q)=>q.w*q.h-p.w*p.h)){const t=short(l.f);const tw=g.measureText(t).width;if(tw>l.w-6||l.h<14)continue;
    // probeer midden, dan links/rechts, en vlak boven de ondergrens: zo krijgt elk volume een label
    let r0=null;for(const fx of [.5,.25,.75]){if(r0)break;for(const fy of [.5,.85,.2]){const cx=l.x-l.w/2+l.w*fx,cy=l.y-l.h/2+l.h*fy,c=[cx-tw/2-3,cy-8,cx+tw/2+3,cy+8];if(c[0]<l.x-l.w/2||c[2]>l.x+l.w/2)continue;if(!placed.some(q=>c[0]<q[2]&&c[2]>q[0]&&c[1]<q[3]&&c[3]>q[1])){r0=c;break;}}}
    if(!r0)continue;placed.push(r0);g.fillStyle='rgba(255,255,255,.85)';g.fillRect(r0[0],r0[1],r0[2]-r0[0],16);g.fillStyle='#1c2024';g.fillText(t,(r0[0]+r0[2])/2,r0[1]+8);}
  g.fillStyle='#1c2024';g.font='700 12px system-ui,sans-serif';
  const XD=d=>L+(W-L-4)*d/(D||1);
  if(opt.legs){g.textAlign='center';g.textBaseline='top';opt.legs.forEach((d,i)=>{const x=Math.min(W-10,Math.max(L+6,XD(d)));g.globalAlpha=.5;g.fillRect(XD(d),T,1,H-T-B);g.globalAlpha=1;g.fillText(String.fromCharCode(65+i),x,T+1);});}
  else{g.textAlign='left';g.fillText('A',L+2,T+8);g.textAlign='right';g.fillText('B',W-6,T+8);}
  if(opt.alt!==undefined){const y=Y(opt.alt);g.globalAlpha=1;g.lineWidth=3;g.setLineDash([]);g.strokeStyle='#009e73';g.beginPath();if(opt.altP){for(let k=1;k<opt.altP.length;k++){const a=opt.altP[k-1],b=opt.altP[k];g.strokeStyle=app.BET[app.erger(a.kl,b.kl)].c;g.beginPath();g.moveTo(XD(a.d),Y(a.alt));g.lineTo(XD(b.d)+.5,Y(b.alt));g.stroke();}g.beginPath();}else{g.moveTo(L,y);g.lineTo(W-4,y);}g.stroke();
    g.strokeStyle='#ff9800';g.lineWidth=4;for(const [a,b] of opt.segs||[]){g.beginPath();g.moveTo(XD(a)-1,y);g.lineTo(XD(b)+1,y);g.stroke();}
    g.textAlign='left';g.textBaseline='bottom';g.font='700 11px system-ui,sans-serif';const t='✈ '+(opt.alt>=6000?'FL'+String(opt.alt/100).padStart(3,'0'):opt.alt+' ft');const tw=g.measureText(t).width;g.fillStyle='rgba(255,255,255,.9)';g.fillRect(L+2,y-17,tw+6,14);g.fillStyle='#1c2024';g.fillText(t,L+5,y-4);}
  if(opt.alt2){g.strokeStyle='#1c2024';g.lineWidth=2;g.setLineDash([5,4]);g.beginPath();let d=0;opt.alt2.forEach((p,k)=>{if(k)d+=Math.hypot(p.x-opt.alt2[k-1].x,p.n-opt.alt2[k-1].n);const x=XD(Math.min(D,d*D/opt.alt2.len));k?g.lineTo(x,Y(p.alt)):g.moveTo(x,Y(p.alt));});g.stroke();g.setLineDash([]);}
  return {runs:[...runs.keys()].map(f=>f.ident),L,W};}
$('xsClose').onclick=xsClose;addEventListener('resize',()=>{if(!$('xs').classList.contains('hidden'))drawXS();});
$('info').addEventListener('click',e=>{if(e.target.closest('#xsStart')){e.stopPropagation();xsStart();}});
return {XS,xsClose,xsStart,showXS,xsNotams,drawProfile};}
