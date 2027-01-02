/* Sturen met de muis (#143, feedback 17 dec), standaard slepen; ?muis=wijs is wijzen, ?muis=kijk zoals het was (slepen = rondkijken). 1 jan: zelf gekozen, op verzoek van Christian. Alleen in de vlucht en alleen met een muis; een ballon stuur je met de wind, daar blijft slepen rondkijken.
   sleep = ingedrukt slepen is de stuurknuppel, loslaten is rechtuit; rondkijken gaat dan met de rechterknop. wijs = de plek van de muis ten opzichte van het midden is de knuppel; boven een knop of melding vlieg je rechtuit.
   Naar je toe (omlaag) = klimmen, net als bij kantelen en de S-toets. De uitslag loopt via dezelfde analoge stand als kantelen (TAX). maakMuis(app): app = zie de aanroep in index.html. */
export const MUIS=(q=>q==='wijs'?q:q==='kijk'?'':'sleep')(new URLSearchParams(location.search).get('muis'));
/* uitslag −1…1 uit een afstand in pixels: dode zone d, vol bij R; daartussen oplopend, zodat kleine correcties klein blijven */
export const uitslag=(x,d,R)=>{const a=Math.abs(x);return a<=d?0:Math.sign(x)*Math.min(1,.12+.88*(a-d)/(R-d));};
export function maakMuis({el,keys,TAX,vliegt,stuurVerder}){
  if(!MUIS)return;const ring=document.createElement('div');ring.id='muisring';ring.setAttribute('aria-hidden','true');ring.innerHTML='<i></i>';document.body.append(ring);const stip=ring.firstChild;let van=null,gemeld=false;
  const zet=(r,p)=>{TAX.r=r;TAX.p=p;keys.tl=r<0;keys.tr=r>0;keys.tu=p>0;keys.td=p<0;};
  const los=()=>{van=null;zet(0,0);ring.classList.remove('aan');};
  function stuur(x,y,mx,my,d,R){const dx=x-mx,dy=y-my,k=Math.min(1,R/Math.max(1,Math.hypot(dx,dy)));zet(uitslag(dx,d,R),uitslag(dy,d,R));
    ring.style.cssText=`left:${mx}px;top:${my}px;width:${2*R}px;height:${2*R}px`;stip.style.transform=`translate(${dx*k}px,${dy*k}px)`;ring.classList.add('aan');}
  if(MUIS==='sleep'){
    el.addEventListener('pointerdown',e=>{if(!vliegt()||e.pointerType!=='mouse'||e.button||e.shiftKey||e.ctrlKey)return;/* niet doorkijken (index.html kijkt naar e.stuur), wel gewoon kunnen klikken op een luchtruim */e.stuur=true;van=[e.clientX,e.clientY];gemeld=false;try{el.setPointerCapture(e.pointerId);}catch(_){}},true);
    addEventListener('pointermove',e=>{if(!van)return;if(!vliegt()||!(e.buttons&1)){los();return;}if(!ring.classList.contains('aan')&&Math.hypot(e.clientX-van[0],e.clientY-van[1])<=6)return;/* een klik met een kleine trilling is geen sturen */stuur(e.clientX,e.clientY,...van,8,110);if(!gemeld&&(TAX.r||TAX.p)){gemeld=true;stuurVerder('tr');}});
    for(const t of ['pointerup','pointercancel'])addEventListener(t,()=>{if(van)los();});
  }else addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;if(!vliegt()||e.target!==el||e.buttons){if(ring.classList.contains('aan'))los();return;}
    const R=Math.min(innerWidth,innerHeight)*.38;stuur(e.clientX,e.clientY,innerWidth/2,innerHeight/2,R*.14,R);});
  for(const t of ['blur','pointerleave'])addEventListener(t,los);document.documentElement.addEventListener('mouseleave',los);}
