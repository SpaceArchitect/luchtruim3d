/* Vorm van een NOTAM uit de tekst (#188): regel E noemt vaak een preciezer gebied dan de cirkel uit de Q-regel (hele minuten, hele NM). Geen DOM, geen toestand.
   Drie vormen: cirkel(s) om een punt, veelhoek(en), strook aan weerszijden van een lijn. Alles moet kloppen, tot de laatste coördinaat; bij elke twijfel null = de cirkel uit de Q-regel, zoals altijd.
   Uitzonderingen in de tekst ('SCHIPHOL TMA1 EXCLUDED') knippen we nooit uit: het gebied is dan te groot getekend, nooit te klein. */
import {proj,insideRing,segDist} from 'app/geo';
import {terrM0} from 'app/relief';

const CO=/\b(\d{4}(?:\d\d(?:\.\d+)?)?)\s*N\s*(\d{5}(?:\d\d(?:\.\d+)?)?)\s*E(?![A-Z])/g,MAAT='(\\d+(?:[.,]\\d+)?)\\s?(KM|NM|M)\\b';
const gr=(s,k)=>{const g=+s.slice(0,k),m=+s.slice(k,k+2),q=+(s.slice(k+2)||0);return m<60&&q<60?g+m/60+q/3600:NaN;};
const km=(g,u)=>+g.replace(',','.')*(u==='NM'?1.852:u==='KM'?1:.001);
const zelfde=(a,b)=>a[0]===b[0]&&a[1]===b[1];
/* snijdt de rand zichzelf, dan is er een coördinaat verkeerd (getikt) */
function kruist(r){const o=(a,b,c)=>Math.sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])),n=r.length;
  for(let i=0;i<n;i++)for(let j=i+2;j<n;j++){if(!i&&j===n-1)continue;const a=r[i],b=r[i+1],c=r[j],d=r[(j+1)%n];if(o(a,b,c)*o(a,b,d)<0&&o(c,d,a)*o(c,d,b)<0)return true;}return false;}
/* → [{s:'c',p:[[lon,lat]],w} cirkel | {s:'l',p,w} strook | {s:'v',p} veelhoek], w in km · null = niet zeker te lezen */
export function ntLees(e){const T=String(e||'').toUpperCase().replace(/\s+/g,' '),M=[...T.matchAll(CO)];if(!M.length)return null;
  const P=M.map(m=>[gr(m[2],3),gr(m[1],2)]);if(P.some(([o,a])=>!(o>1&&o<10&&a>49&&a<57)))return null;
  const tus=M.slice(1).map((m,i)=>T.slice(M[i].index+M[i][0].length,m.index)),voor=T.slice(0,M[0].index),rest=T.replace(CO,' ');
  if(/\d{6,7}(?!\d)|\b\d{4,5}\s?[NSEW]\b/.test(rest.replace(/\d{8,}/g,''))/* een halve of verkeerd getikte coördinaat */||/\bARC\b|CLOCKWISE|\bBORDER|COASTLINE/.test(T)||/(?:\bEXCL|\bEXCEPT|\bOUTSIDE\b|\bNOT WITHIN\b)[^.]*$/.test(voor))return null;
  const zij=[...T.matchAll(new RegExp(MAAT+' (?:ON )?(?:EITHER|EACH|BOTH) SIDES?','g'))],R=[...T.matchAll(new RegExp(MAAT+' RADIUS|\\bRADIUS (?:OF )?'+MAAT,'g'))].map(m=>km(m[1]||m[3],m[2]||m[4]));
  const rij=tus.every(t=>/^[\s,;-]*(?:(?:BACK )?TO)?\s*$/.test(t));/* niets dan streepjes ertussen = één doorlopende lijst */
  if(zij.length)return zij.length===1&&!R.length&&P.length>1&&(rij||(P.length===2&&/^ (?:AND|TO) $/.test(tus[0])))?[{s:'l',p:P,w:km(zij[0][1],zij[0][2])}]:null;
  if(R.length){if(!(R[0]>0)||R.some(r=>r!==R[0]))return null;
    if(P.length===2&&/\bBTN (?:PSN:? )?$/.test(voor))return /^ (?:AND|-) $/.test(tus[0])?[{s:'l',p:P,w:R[0]}]:null;
    return tus.every(t=>/\bAND\b|,/.test(t))?P.map(p=>({s:'c',p:[p],w:R[0]})):null;}
  /* veelhoek(en): elke ring eindigt waar hij begon */
  const out=[];let r=[];for(let i=0;i<P.length;i++){if(r.length&&!/^[\s,;-]*(?:(?:BACK )?TO)?\s*$/.test(tus[i-1]))return null;if(r.length>2&&zelfde(P[i],r[0])){if(kruist(r))return null;out.push({s:'v',p:r});r=[];}else if(!r.length||!zelfde(P[i],r[r.length-1]))r.push(P[i]);}
  return out.length&&!r.length?out:null;}

/* #46/#105: tijdelijke hoge obstakels (QOB: kranen, windparken). De hoogte en de plek staan alleen in de tekst. Zelfde grens als ENR 5.4: vanaf 328 ft (100 m) boven de grond; lager, of zonder hoogte in de tekst (boorplatforms op zee) = null.
   Meer punten ('BTN … AND …', een windpark) = een cirkel om alle punten heen: eerder te groot dan te klein. Zonder leesbare plek blijft de cirkel uit de Q-regel. */
export const ntOb=q=>/^QOB(?!TT|XX|CN|CC)..$/.test(q||'');
export function ntObst(n){const T=String(n.e||'').toUpperCase().replace(/\s+/g,' '),A=[...T.matchAll(/\b(\d{2,4})\s?FT AMSL\b/g)].map(m=>+m[1]),G=[...T.matchAll(/\bHEIGHT (\d{1,4})\s?(FT|M)\b/g)].map(m=>m[2]==='M'?m[1]*3.281:+m[1]);
  if(!A.length)return null;const top=Math.max(...A);if((G.length?Math.max(...G):top)<328)return null;
  const P=[...T.matchAll(CO)].map(m=>[gr(m[2],3),gr(m[1],2)]),o={ob:true,lo:'GND',hi:top+' ft AMSL',loFt:0,hiFt:top};if(!P.length||P.some(([o,a])=>!(o>1&&o<10&&a>49&&a<57)))return o;
  const X=P.map(p=>proj(...p)),mid=k=>P.reduce((s,p)=>s+p[k],0)/P.length,c=[mid(1),mid(0)],[cx,cn]=proj(c[1],c[0]);return {...o,c,rNM:Math.max(.1,...X.map(p=>Math.hypot(p[0]-cx,p[1]-cn)/1.852))};}

/* afstand in km tot de rand van de NOTAM: negatief of 0 = erin. Voor sonde, route, doorsnede en melding, zodat die altijd hetzelfde zeggen als het beeld */
export function ntRand(m,x,n){let d=Infinity;const q=[x,n];for(const v of m.vorm||[]){let a=Infinity;
    if(v.s==='c')a=Math.hypot(v.p[0][0]-x,v.p[0][1]-n)-v.w;
    else{const k=v.p.length;for(let i=0;i<(v.s==='v'?k:k-1);i++)a=Math.min(a,segDist(q,v.p[i],v.p[(i+1)%k]));a=v.s==='l'?a-v.w:insideRing(q,v.p)?-a:a;}
    d=Math.min(d,a);}return d;}
/* stukken [van,tot] in km waar de lijn vanaf (x,n) in richting (ux,un) door de NOTAM gaat, tot afstand D. Elke stap is zo groot als de afstand tot de rand: niets wordt overgeslagen */
export function ntSnij(m,x,n,ux,un,D){const out=[];let t=0,a=null;while(t<=D){const d=ntRand(m,x+ux*t,n+un*t);if(d<=0){if(a===null)a=t;}else if(a!==null){out.push([a,t]);a=null;}t+=Math.max(.02,Math.abs(d));}if(a!==null)out.push([a,D]);return out;}

/* raakt de lijn vanaf (x,n) in richting (ux,un) de NOTAM, met een marge (km)? Voor de melding vooruit, elk beeld: grovere stappen, zodat rakelings erlangs vliegen niets kost */
export function ntRaakt(m,x,n,ux,un,marge){const ver=Math.hypot(m.xy[0]-x,m.xy[1]-n)+m.rKm+1;for(let t=0;t<ver;){const d=ntRand(m,x+ux*t,n+un*t)-marge;if(d<=0)return true;t+=Math.max(.15,d);}return false;}

const MIN=.15;/* km: kleiner is op de kaart niet te zien of aan te tikken */
/* de lijst [x,n] om te tekenen; een strook krijgt ronde einden */
function omtrek(v){const cir=(c,r,a0,a1,k)=>Array.from({length:k},(_,i)=>{const a=a0+(a1-a0)*i/(k-1);return [c[0]+Math.cos(a)*r,c[1]+Math.sin(a)*r];});
  if(v.s==='v')return v.p;if(v.s==='c')return cir(v.p[0],v.w,0,2*Math.PI,33).slice(0,32);
  const p=v.p,w=v.w,h=p.slice(1).map((b,i)=>Math.atan2(b[1]-p[i][1],b[0]-p[i][0])),zijde=k=>p.map((q,i)=>{const a=h[Math.max(0,i-1)],b=h[Math.min(h.length-1,i)],d=Math.atan2(Math.sin(b-a),Math.cos(b-a))/2,L=w/Math.max(.5,Math.cos(d)),g=a+d+k*Math.PI/2;return [q[0]+Math.cos(g)*L,q[1]+Math.sin(g)*L];});
  const li=zijde(1),re=zijde(-1).reverse(),e=h[h.length-1],b=h[0];return [...li.slice(1,-1),...cir(p[p.length-1],w,e+Math.PI/2,e-Math.PI/2,9),...re.slice(1,-1),...cir(p[0],w,b-Math.PI/2,b-3*Math.PI/2,9)];}
/* zet op n: vorm (stukken in km, elk met om = omtrek), xy + rKm (cirkel om alles heen), land (landelijk: geen plek) en twee (tekst en Q-regel wijzen een andere plek aan: dan tekenen we ze allebei) */
export function ntPlaats(n){const q=Array.isArray(n.c)?proj(n.c[1],n.c[0]):null,qr=(+n.rNM||0)*1.852,L=ntLees(n.e);n.twee=false;n.land=!L&&qr>46;
  n.vorm=L?L.map(v=>({s:v.s,p:v.p.map(c=>proj(...c)),w:v.s==='v'?0:Math.max(v.w,MIN)})):q&&qr>0?[{s:'c',p:[q],w:Math.max(qr,MIN)}]:null;n.xy=q;n.rKm=qr;
  if(L){/* de Q-regel is afgerond op hele minuten en hele NM: 2 NM speling */if(q&&qr>0&&qr<=46&&n.vorm.some(v=>v.p.some(c=>Math.hypot(c[0]-q[0],c[1]-q[1])>qr+3.7))){n.twee=true;n.vorm.push({s:'c',p:[q],w:Math.max(qr,MIN)});}
    if(n.vorm.length===1&&n.vorm[0].s==='c'){n.xy=n.vorm[0].p[0];n.rKm=L[0].w;}
    else{let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const v of n.vorm)for(const [x,y] of v.p){a=Math.min(a,x-v.w);b=Math.min(b,y-v.w);c=Math.max(c,x+v.w);d=Math.max(d,y+v.w);}n.xy=[(a+c)/2,(b+d)/2];n.rKm=Math.max(...n.vorm.flatMap(v=>v.p.map(p=>Math.hypot(p[0]-n.xy[0],p[1]-n.xy[1])+v.w)));}}
  for(const v of n.vorm||[])v.om=omtrek(v);if(!n.land)opGrond(n);return n;}
/* #19: 'GND – 400FT AGL' telt vanaf de grond. Bij Vaals ligt die op 660 ft, dus daar zat de NOTAM onder het landschap en kwam er geen melding. Aan de veilige kant: bovengrens vanaf het hoogste maaiveld in het gebied, ondergrens vanaf het laagste. Zonder 'AGL' in de tekst verandert er niets. */
function opGrond(n){const A=s=>/AGL/i.test(s||''),l=A(n.lo)&&n.loFt>0,h=A(n.hi)&&n.hiFt!=null;if(!n.vorm||!l&&!h)return;
  const P=[];for(const v of n.vorm){P.push(...v.om,...v.p);const X=v.om.map(p=>p[0]),Y=v.om.map(p=>p[1]),x0=Math.min(...X),y0=Math.min(...Y),dx=(Math.max(...X)-x0)/8,dy=(Math.max(...Y)-y0)/8;for(let i=1;i<8;i++)for(let j=1;j<8;j++){const p=[x0+i*dx,y0+j*dy];if(insideRing(p,v.om))P.push(p);}}
  const H=P.map(p=>terrM0(...p)*3.281);n.vrijFt=n.vrijFt||[n.loFt,n.hiFt];/* de waarden uit de NOTAM zelf: ntPlaats kan vaker langskomen */const top=Math.max(...H),dal=Math.min(...H),[a,b]=n.vrijFt;
  /* het raster is afgevlakt (Vaalserberg 977 in plaats van 1058 ft). Waar de grond meetelt (vanaf 50 ft, als in de sonde) daarom 100 ft marge, en afgerond op 100 ft: boven omhoog, onder omlaag (AIP-toets claude_chris, 2 jan) */
  if(l)n.loFt=top<50?a+Math.round(dal):Math.max(a,Math.floor((a+dal-100)/100)*100);if(h)n.hiFt=top<50?b+Math.round(top):Math.ceil((b+top+100)/100)*100;}
