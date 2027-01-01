/* #174 (Christian 26 dec): de gepubliceerde VFR-aankomst- en vertrekroutes (AD 2, data/vfrroutes.txt) in de routeplanner. Alleen rekenen: tekst en punten erin, routes eruit.
   De AIP geeft meldpunten in volgorde en een hoogte. Waar de VAC-kaart de lijn tekent (8e veld, tools/vfr_lijn.py) volgt de route die lijn: aankomst en vertrek liggen daar elk aan hun eigen kant van de weg of het spoor, vaak náást het meldpunt. Anders een rechte lijn tussen de punten. De kaart is leidend. */
export function leesRoutes(tekst,punt,plek){const R=[];for(const l of tekst.split('\n')){if(!l||l[0]==='#')continue;const [ad,s,nm,rwy,alt,pt,let_,vorm]=l.split('|'),names=pt.split(','),pts=names.map(n=>punt(ad,n));if(pts.some(p=>!p))continue;R.push({id:ad+s+nm+rwy,ad,s,nm,rwy,alt:+alt||0/* 0 = de AIP noemt geen hoogte: je kruishoogte blijft */,names,pts,lijn:vorm&&plek?vorm.split(' ').map(q=>plek(...q.split(',').map(Number))):pts,echt:!!vorm,let:let_||''});}return R;}
const af=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
export const lengte=P=>P.reduce((t,p,i)=>i?t+af(p,P[i-1]):0,0);
/* routes van een veld, de kortste vanaf (of naar) het andere eind van je route eerst; hangt de route van de baan af, dan blijven beide staan */
export const kiesRoutes=(R,ad,s,ander)=>R.filter(r=>r.ad===ad&&r.s===s).map(r=>({r,d:af(s==='A'?r.pts[0]:r.pts[r.pts.length-1],ander)+lengte(r.pts)})).sort((a,b)=>/alleen als/.test(a.r.let)-/alleen als/.test(b.r.let)||a.d-b.d).map(q=>q.r);
/* hoogtewissel eerder beginnen: vanaf punt k geldt een nieuwe hoogte; zet zo nodig een extra punt ervoor zodat je daar al op hoogte bent. Q = punten, A = hoogte per deel (wordt aangepast); per = ft per km */
export function eerder(Q,A,k,per){let nd=Math.abs(A[k]-A[k-1])/per+.3;const to=A[k];while(k>0&&nd>0){const a=Q[k-1],b=Q[k],l=af(a,b);if(l>nd+.4){const t=(l-nd)/l;Q.splice(k,0,[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);A.splice(k,0,to);nd=0;}else{A[k-1]=to;nd-=l;k--;}}}
/* basis = {pts, alts} (hoogte per deel); dep en arr mogen null zijn */
export function voegIn(basis,dep,arr,per){const P=basis.pts,n=P.length,Q=[P[0]],A=[];
  if(dep)for(const p of dep.lijn){Q.push(p);A.push(dep.alt||basis.alts[0]);}
  for(let i=1;i<n-1;i++){Q.push(P[i]);A.push(basis.alts[i-1]);}
  const kr=basis.alts[n-2];if(arr){let k0=0;arr.lijn.forEach((p,i)=>{Q.push(p);A.push(i?arr.alt:kr);if(!i)k0=A.length;});Q.push(P[n-1]);A.push(arr.alt);if(kr!==arr.alt)eerder(Q,A,k0,per);}else{Q.push(P[n-1]);A.push(kr);}
  return {pts:Q,alts:A.every(a=>a===A[0])?null:A,alt:A[0]};}
