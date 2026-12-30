/* Hoe een toestel vliegt (#54): snelheden, wind, grondkoers, ballontraagheid en één tijdstap. Alleen rekenen: geen DOM, geen meldingen, geen plek of toestel van de app. De wind (WIND) wordt alleen via zetWind gezet; wie hem importeert, ziet altijd de laatste waarde. App, planner en tests gebruiken hetzelfde model. */

export const AC={
  glider:{name:'Zweefvliegtuig',kt:55,turn:25,fpm:400},
  motor:{name:'Motorvliegtuig',kt:100,turn:25,fpm:700},
  balloon:{name:'Ballon',kt:0,turn:0,fpm:500},
};
/* #176: SCHERM = paraglider of deltavlieger, allebei zonder motor (Christian 30 dec: geen aparte paramotor, bij zweef maken we dat onderscheid ook niet). Ze vliegen als het zweefvliegtuig; de helikopter als het motorvliegtuig, met dezelfde regels (ENR 1.2 noemt aeroplanes en helicopters samen). Allemaal met eigen snelheden; regels die afwijken vragen zelf naar SCHERM. zetKist zet de getallen in AC,
   zodat app, planner en waarschuwingen met hetzelfde toestel rekenen. Snelheid en stijgen zijn vereenvoudigd (geen AIP-gegeven). */
export const KIST={para:{basis:'glider',name:'Paraglider',kt:20,turn:35,fpm:300},delta:{basis:'glider',name:'Deltavlieger',kt:28,turn:35,fpm:300},heli:{basis:'motor',name:'Helikopter',kt:90,turn:35,fpm:800}};
const AC0={glider:{...AC.glider},motor:{...AC.motor}};
export let SCHERM='';
/* paraglider en delta: vrijgesteld in de TMZ Schiphol Area, hogere TMZ-ondergrens, alleen binnen de UDP; een helikopter niet */
export const zonderMotor=()=>!!SCHERM&&KIST[SCHERM].basis==='glider';
export function zetKist(k){SCHERM=KIST[k]?k:'';for(const b of ['glider','motor']){const q=KIST[SCHERM];Object.assign(AC[b],q&&q.basis===b?{name:q.name,kt:q.kt,turn:q.turn,fpm:q.fpm}:AC0[b]);}return SCHERM;}
export const TEMPOS=[1,2,5,10,20,30,60];
export let WIND=null;
export const zetWind=w=>{WIND=w||null;};// missie kan de wind zetten: {f0,f1,k0,k1} (grond → 6000 ft)
export function windAt(alt){const t=Math.min(1,alt/6000),w=WIND||{f0:210,f1:270,k0:8,k1:28};return {from:(w.f0+(w.f1-w.f0)*t+360)%360,kt:w.k0+(w.k1-w.k0)*t};}
/* #44 (24 dec): wind voor zweef en motor, alleen in een missie met wind (WIND gezet); vrij vliegen blijft windstil. Je neus wijst de koers, de wind duwt je opzij: grond() = waar je écht heen gaat (grondkoers, snelheid over de grond).
   Alles wat vooruitkijkt (waarschuwing, NOTAM, omkeerruimte) rekent met die grondkoers; anders waarschuwt de app voor het verkeerde gebied. */
export const windKt=(ac,alt)=>ac!=='balloon'&&WIND?windAt(alt).kt:0;
export function grondkoers(ac,hdg,kt,alt){const h=hdg*Math.PI/180;let x=Math.sin(h)*kt,n=Math.cos(h)*kt;if(ac!=='balloon'&&WIND){const w=windAt(alt),d=(w.from+180)*Math.PI/180;x+=Math.sin(d)*w.kt;n+=Math.cos(d)*w.kt;}return {trk:(Math.atan2(x,n)*180/Math.PI+360)%360,gs:Math.hypot(x,n)};}
/* één tijdstap van het vliegen; P = {x,n,alt,hdg,bank,pitch,vs,heat} wordt bijgewerkt. sim() in index.html roept ze in deze volgorde aan en doet de meldingen, het opstijgen en de kaartrand. */
/* koers en dwarshelling; geeft de snelheid (kt) terug: een ballon draait mee met de wind en heeft er de snelheid van */
export function stuurStap(P,soort,turn,dt){const ac=AC[soort];let kt=ac.kt;
  if(soort==='balloon'){const w=windAt(P.alt);P.hdg+=(((w.from+180)%360-P.hdg+540)%360-180)*Math.min(1,dt*1.5);P.hdg=(P.hdg+360)%360;kt=w.kt;}
  else P.hdg=(P.hdg+turn*ac.turn*dt+360)%360;
  P.bank+=(turn*.5-P.bank)*Math.min(1,dt*4);return kt;}
export function neusStap(P,soort,climb,dt){P.pitch+=((soort==='balloon'?0:climb*.32)-P.pitch)*Math.min(1,dt*4);}
/* hoogte tussen de grond (gft) en top; geeft de werkelijke stijgsnelheid in ft/min vliegtijd (Christian 25 nov: vario = werkelijk, niet de vaste maximumwaarde) */
export function hoogteStap(P,soort,climb,T,dt,gft,top){const a0=P.alt;P.alt=Math.max(gft,Math.min(top,P.alt+(soort==='balloon'?balLag(P,climb,T*dt):climb*AC[soort].fpm/60*T*dt)));if(soort==='balloon'&&P.alt<=gft&&P.vs<0)P.vs=P.heat=0;return dt>0?(P.alt-a0)/(T*dt)*60:0;}
/* nieuwe plaats [x,n] in km, met wind over de grond (#44) */
export function plaatsStap(P,soort,kt,T,dt){let sp=kt*1.852/3600*T,h=P.hdg*Math.PI/180;if(kt&&soort!=='balloon'&&WIND){const g=grondkoers(soort,P.hdg,kt,P.alt);sp=g.gs*1.852/3600*T;h=g.trk*Math.PI/180;}
  return [P.x+Math.sin(h)*sp*dt,P.n+Math.cos(h)*sp*dt];}
export function driftStep(x,n,a,ds){const to=(windAt(a).from+180)*Math.PI/180;return [x+Math.sin(to)*ds,n+Math.cos(to)*ds];}
/* #49a (4 dec, OPDRACHT-21nov blok 6): ballon-traagheid. Branden verwarmt de envelop (heat), de stijgsnelheid (vs) volgt de warmte: twee trappen van BAL_TAU s
   vliegtijd → na ±5 s halve stijgsnelheid, na loslaten loopt het stijgen nog ±10 s uit. Vereenvoudigd; geen AIP-regel. Eén model voor de app, de planner en de tests. */
export const BAL_TAU=3;
export function balLag(B,cmd,dt){const e=Math.exp(-dt/BAL_TAU),h0=B.heat,v0=B.vs;B.heat=cmd+(h0-cmd)*e;B.vs=cmd+(v0-cmd)*e+(h0-cmd)*(dt/BAL_TAU)*e;return (v0+B.vs)/2*AC.balloon.fpm/60*dt;}// ft erbij over dt s
export function balCmd(B,a,t){const stop=a+AC.balloon.fpm/60*BAL_TAU*(B.vs+B.heat);return Math.max(-1,Math.min(1,(t-stop)/60));}// vooruit denken: stoppen met branden vóór de doelhoogte
export function balloonStep(x,n,a,B,t,ds){const secs=ds/(Math.max(1,windAt(a).kt)*1.852/3600),k=Math.max(1,Math.ceil(secs/2));for(let i=0;i<k;i++){if(Math.abs(t-a)<2&&Math.abs(B.vs)<.005&&Math.abs(B.heat)<.005){B.vs=B.heat=0;break;}/* in rust op de doelhoogte: niets te rekenen (planner draait vaak) */a=Math.max(0,a+balLag(B,balCmd(B,a,t),secs/k));if(a<=0&&B.vs<0)B.vs=B.heat=0;}
  [x,n]=driftStep(x,n,a,ds);return [x,n,a];}
/* 0f (Raquel 28 nov, 'vught' ×60: start 4 km vóór EHP29, omkeren onmogelijk → direct mislukt). Draaien gaat in échte tijd, vooruit ×tempo: de afstand die je nodig hebt om zelf om te keren
   (6 s reactie + 2,5 × draaicirkelstraal, zelfde formule als de waarschuwing) groeit met het tempo. Hoogste tempo waarbij dat nog past vóór het eerste gebied op de koers. */
/* #176: altijd met het zweef- of motorvliegtuig zelf: missies worden daarvoor gemaakt, ook als je intussen met een scherm vliegt */
export function keerRuimte(ti,ac,alt){const wd=windKt(ac,alt)*1.852/3600*TEMPOS[ti]*13/* #44: tijdens reactie en bocht (±13 s) duwt de wind je verder */,spd=(ac==='balloon'?windAt(alt).kt:(AC0[ac]||AC[ac]).kt)*1.852/3600*TEMPOS[ti],TR=(AC0[ac]||AC[ac]).turn?spd/((AC0[ac]||AC[ac]).turn*Math.PI/180):0;return spd*6+2.5*TR+wd;}
