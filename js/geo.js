/* Projectie en vlakke meetkunde (#54). Alles in km: x = oost, n = noord vanaf LON0/LAT0. Geen toestand, geen DOM. */

export const LON0=5.45, LAT0=51.5, KX=111.32*Math.cos(LAT0*Math.PI/180), KY=111.25, FT=0.0003048;
export const proj=(lon,lat)=>[(lon-LON0)*KX,(lat-LAT0)*KY]; // [x, noord] in km
export const BBOX={x0:3.3,y0:50.7,x1:7.3,y1:53.6};// 26 nov: heel NL (reset-push). Was 4.75,51.2–6.15,52.15// 21 nov: uitgebreid met de noordrand (Arnhem–Nijmegen, Rivierenland, Utrecht-zuid)
export function decode(str){const n=str.split(',').map(Number);const pts=[];let x=0,y=0;for(let i=0;i<n.length;i+=2){x+=n[i];y+=n[i+1];pts.push([x/1e4,y/1e4]);}return pts;}
export function area(r){let a=0;for(let i=0;i<r.length;i++){const p=r[i],q=r[(i+1)%r.length];a+=p[0]*q[1]-q[0]*p[1];}return a/2;}
// alles bijknippen tot het kaartgebied (Sutherland-Hodgman); paradrop/RPAS/TSA staken eroverheen
export function clipBox(r){const [X0,N0]=proj(BBOX.x0,BBOX.y0),[X1,N1]=proj(BBOX.x1,BBOX.y1);let out=r;
  for(const [ax,v,keepGE] of [[0,X0,1],[0,X1,0],[1,N0,1],[1,N1,0]]){const inp=out;out=[];if(!inp.length)break;
    const ins=p=>keepGE?p[ax]>=v:p[ax]<=v,cut=(p,q)=>{const t=(v-p[ax])/(q[ax]-p[ax]);return [p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t];};
    for(let i=0;i<inp.length;i++){const p=inp[i],q=inp[(i+1)%inp.length];if(ins(q)){if(!ins(p))out.push(cut(p,q));out.push(q);}else if(ins(p))out.push(cut(p,q));}}
  return out;}
export function insideRing(p,r){let c=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if(((a[1]>p[1])!==(b[1]>p[1]))&&(p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]))c=!c;}return c;}
export function segDist(p,a,b){const dx=b[0]-a[0],dy=b[1]-a[1];const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1)));return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy);}
/* de rand van de kaart in km: gx0/gn0 = zuidwest, gx1/gn1 = noordoost */
const ZW=proj(BBOX.x0,BBOX.y0),NO=proj(BBOX.x1,BBOX.y1);
export const gx0=ZW[0],gn0=ZW[1],gx1=NO[0],gn1=NO[1];
/* het punt in een vlak dat het verst van de rand ligt: daar komt het label */
export function labelPoint(r){let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const [x,y] of r){x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);}
  let best=null,bd=-1;const N=24;for(let i=0;i<=N;i++)for(let j=0;j<=N;j++){const p=[x0+(x1-x0)*i/N,y0+(y1-y0)*j/N];if(!insideRing(p,r))continue;let d=1e9;for(let k=0;k<r.length;k++)d=Math.min(d,segDist(p,r[k],r[(k+1)%r.length]));if(d>bd){bd=d;best=p;}}
  return best||r[0];}
/* punten om de zoveel km langs een lijn, en de lengte van een lijn */
export function along(pts,every,first){const out=[];let acc=0,next=first;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i];const d=Math.hypot(b[0]-a[0],b[1]-a[1]);
  while(acc+d>=next){const t=(next-acc)/d;out.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])]);next+=every;}acc+=d;}return out;}
export const plen=p=>{let t=0;for(let i=1;i<p.length;i++)t+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);return t;};
