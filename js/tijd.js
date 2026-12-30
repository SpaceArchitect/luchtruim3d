/* Klok, feestdagen, daglichtperiode en openingstijden volgens de AIP (#54). Alles lokale tijd in minuten, tenzij er UTC staat. De gekozen tijd (TIMEMODE, CUSTOM) blijft in index.html. */

export const DAYS=['zo','ma','di','wo','do','vr','za'];
/* De klok van de app: index.html zet hem één keer, vóór het eerste gebruik (de gekozen tijd of nu). Zo rekenen alle modules met dezelfde tijd. */
let klok=null;
export const zetKlok=f=>{klok=f;};
export const localTime=()=>klok();
/* 24 dec (Christian: 'bij Terlet wat schokkerig'): hudTick vroeg ±6× per seconde de UDP op, en elke keer kwam er een nieuwe Intl.DateTimeFormat plus een zonsberekening: 5 ms hier, ±20 ms op een telefoon. De uitkomst verandert hooguit per minuut. Vangnet d_geen_intl_in_vlucht. */
export function perMinuut(k,f){const c=perMinuut.c||(perMinuut.c={}),q=Math.floor(Date.now()/6e4),e=c[k];if(e&&e.q===q)return e.v;const v=f();c[k]={q,v};return v;}
/* #197 (issue 262): een gekozen dag is de eerstvolgende met die weekdag. Rond de klokwissel hoort daar de andere tijd (zomer of winter) en een andere UDP bij dan bij vandaag. Zonder weekdag, of bij vandaag: nu. */
export function dagVan(t,nu=new Date()){if(!t||t.dow===undefined)return nu;const w=NLDAG.indexOf(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',weekday:'short'}).format(nu)),n=w<0?0:(t.dow-w+7)%7;return n?new Date(Date.UTC(nu.getUTCFullYear(),nu.getUTCMonth(),nu.getUTCDate()+n,12)):nu;}
const NLDAG=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],dagK=t=>perMinuut('dagVan'+(t&&t.dow!==undefined?t.dow:''),()=>dagVan(t));
export function utcOffsetMin(t){return perMinuut('utcVan'+(t&&t.dow!==undefined?t.dow:''),()=>utcOffsetMin0(dagK(t)));}
export function utcOffsetMin0(d){const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(d).map(x=>[x.type,x.value]));let o=((+p.hour%24)*60+(+p.minute))-(d.getUTCHours()*60+d.getUTCMinutes());if(o<-720)o+=1440;if(o>720)o-=1440;return o;}
export const hm=m=>String(Math.floor(((m%1440)+1440)%1440/60)).padStart(2,'0')+':'+String(((m%60)+60)%60).padStart(2,'0');
/* #71b (5 dec): UDP = 15 min vóór zonsopkomst tot 15 min na zonsondergang op 52°00'N 005°00'E (AIP GEN 2.7); zweef, MLA en MLH geen VFR buiten de UDP
   (AIP ENR 1.2 §3.1a). Zon op/onder berekend (NOAA, zenit 90,833°); de tabel in GEN 2.7 is leidend, afwijking ±1–2 min. Uitvoer in minuten UTC. */
export function udpUTC(date){const C=udpUTC.c||(udpUTC.c=new Map()),k=Math.floor(+date/864e5);let v=C.get(k);if(!v){if(C.size>8)C.clear();v=udpUTC0(date);C.set(k,v);}return v;}
function udpUTC0(date){const rad=Math.PI/180,lat=52,lon=5,N=Math.floor((Date.UTC(date.getUTCFullYear(),date.getUTCMonth(),date.getUTCDate())-Date.UTC(date.getUTCFullYear(),0,0))/864e5);
  const ev=rise=>{const lh=lon/15,t=N+((rise?6:18)-lh)/24,M=.9856*t-3.289;let L=(M+1.916*Math.sin(M*rad)+.02*Math.sin(2*M*rad)+282.634)%360;let RA=Math.atan(.91764*Math.tan(L*rad))/rad;RA=(RA+360)%360;
    RA=(RA+(Math.floor(L/90)*90-Math.floor(RA/90)*90))/15;const sd=.39782*Math.sin(L*rad),cd=Math.cos(Math.asin(sd)),ch=(Math.cos(90.833*rad)-sd*Math.sin(lat*rad))/(cd*Math.cos(lat*rad));
    let H=rise?360-Math.acos(ch)/rad:Math.acos(ch)/rad;H/=15;const T=H+RA-.06571*t-6.622;return (((T-lh)%24)+24)%24*60;};
  return [Math.round(ev(true))-15,Math.round(ev(false))+15];}
export function udpNow(t){const [a,b]=udpUTC(dagK(t)),off=utcOffsetMin(t),m=((t.min-off)%1440+1440)%1440;return {inUdp:m>=a&&m<b,from:(a+off)%1440,to:(b+off)%1440};}
// feestdagen volgens AIP GEN 2.1 §6 (HOL): op deze dagen geldt het weekendregime
export function holidayName(y,m,d){const a=y%19,b=Math.floor(y/100),c=y%100,dd=Math.floor(b/4),e=b%4,f=Math.floor((b+8)/25),g=Math.floor((b-f+1)/3),h=(19*a+b-dd-g+15)%30,i=Math.floor(c/4),k=c%4,l=(32+2*e+2*i-h-k)%7,mm=Math.floor((a+11*h+22*l)/451),em=Math.floor((h+l-7*mm+114)/31),ed=(h+l-7*mm+114)%31+1;
  const E=Date.UTC(y,em-1,ed),D=Date.UTC(y,m-1,d),off=Math.round((D-E)/864e5);
  const ez={'-2':'Goede Vrijdag',0:'Pasen',1:'Paasmaandag',39:'Hemelvaart',49:'Pinksteren',50:'Pinkstermaandag'}[off];if(ez)return ez;
  const kd=new Date(Date.UTC(y,3,27)).getUTCDay()===0?26:27;
  return ({'1-1':'Nieuwjaar',[`4-${kd}`]:'Koningsdag','5-5':'Bevrijdingsdag','12-25':'Kerstmis','12-26':'Tweede Kerstdag'})[m+'-'+d]||'';}
/* heel NL (28 nov): openingstijden uit de AIP-tekst (AD 2.17 / ENR 2.2) i.p.v. altijd actief. 'MON-FRI a-b, c-d (zomer); SAT SUN HOL …', H24,
   'excluding HOL', over middernacht. Tijden buiten haakjes = UTC in de winter → lokaal +1 h; tussen haakjes = UTC in de zomer → lokaal +2 h. Meestal is dat lokaal gelijk, maar niet altijd (Twente: zomer 08–20, winter 09–17 lokaal).
   'during UDP' / 'outside UDP': alleen binnen of juist buiten de daglichtperiode (RMZ Teuge en Twente, ENR 2.2; 23 dec). Vereenvoudigd. */
export const HRS_CACHE=new Map();
export function hrsSched(txt,off=utcOffsetMin()){const zo=off>=120,ck=(zo?'z':'w')+txt;if(HRS_CACHE.has(ck))return HRS_CACHE.get(ck);let r=null;const T=txt.replace(/^AIP:\s*/,'').split(';').map(c=>{const m=zo&&/\(([^)]*\d{4}-\d{4}[^)]*)\)/.exec(c);return m?m[1]+c.slice(m.index+m[0].length):c.replace(/\([^)]*\)/g,'');}).join(';');
  if(/^H24\b/.test(T))r={wk:[[0,1440]],sa:[[0,1440]],su:[[0,1440]]};
  else{const S={wk:null,sa:null,su:null},excl=/excluding HOL/i.test(T);
    for(const cl of T.split(';')){const rg=[...cl.matchAll(/(\d{4})-(\d{4})/g)].map(m=>[m[1],m[2]].map(x=>+x.slice(0,2)*60+ +x.slice(2)));if(/H24/.test(cl))rg.push([-off,1440-off]);/* 'SAT SUN HOL H24' (RMZ Leeuwarden) */if(!rg.length)continue;
      const loc=[];for(let [a,b] of rg){if(b===1439)b=1440;a+=off;b+=off;if(b<=a)b+=1440;for(const [x,y] of [[a,b]]){if(y<=1440)loc.push([x,y]);else if(x>=1440)loc.push([x-1440,y-1440]);else{loc.push([x,1440]);loc.push([0,y-1440]);}}}
      const c2=cl.replace(/excluding HOL/i,''),wk=/MON-FRI/.test(c2),sa=/SAT/.test(c2),su=/SUN|HOL/.test(c2),we=sa||su;/* za en zo/feestdag apart: RMZ Twente begint zondag een uur later (23 dec) *//* 'excluding HOL' is géén weekendregel (bug 28 nov: Leeuwarden in het weekend open) */if(wk||!we)S.wk=(S.wk||[]).concat(loc);if(sa||(!wk&&!we&&!excl))S.sa=(S.sa||[]).concat(loc);if(su||(!wk&&!we&&!excl))S.su=(S.su||[]).concat(loc);}
    if(S.wk||S.sa||S.su)r={wk:S.wk||[],sa:S.sa||[],su:S.su||[]};}
  HRS_CACHE.set(ck,r);return r;}
export function hrsActive(inf,t){if(!inf||!inf.hrsTxt||!/^AIP:/.test(inf.hrsTxt))return undefined;const sc=hrsSched(inf.hrsTxt,utcOffsetMin(t));if(!sc)return undefined;
  const wk=t.dow>=1&&t.dow<=5&&!t.hol;if(!(wk?sc.wk:t.dow===6?t.hol?[...sc.sa,...sc.su]/* za én feestdag: de AIP zegt niet welke voorgaat → allebei */:sc.sa:sc.su).some(([a,b])=>t.min>=a&&t.min<b))return false;
  const u=/\b(during|outside) UDP\b/.exec(inf.hrsTxt);return !u||udpNow(t).inUdp===(u[1]==='during');}
