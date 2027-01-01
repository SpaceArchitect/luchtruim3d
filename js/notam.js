/* NOTAM-tekst lezen (#54): geldigheid en dagschema (D-veld) uit de tekst zelf. Geen DOM, geen ophalen. */
import {udpUTC} from 'app/tijd';

export const ntD=q=>/^\d{4}-\d\d-\d\dT/.test(q)?+new Date(q):NaN;/* alleen ISO: Chrome leest '31 DEC EST' als 2001 */
export const ntVal=(m,t=Date.now())=>!(ntD(m.van)>t)&&(m.tot==='PERM'||!(ntD(m.tot)<=t));/* onleesbare datum = geldt */
export const ntNow=n=>(n.tot==='PERM'||!(ntD(n.tot)<=Date.now()))&&!(ntD(n.van)-Date.now()>7*864e5);/* nu geldig of binnen 7 dagen; verder vooruit = ruis in de sonde */
/* #46 (22 dec): schema uit regel D (UTC). ntSched(n,t) = true: t valt in het schema · false: erbuiten · null: niet te lezen (onbekende vorm) → dan gaat de app uit van 'geldt nu'.
   Vormen (ICAO): 0700-1900 · DAILY 1500-0400 · MON-FRI 0600-1700 · MON TUE 0700-1800, WED … · 12-14 0700-1500 · DEC 11 1700-2200 · 01 OCT-24 OCT 2000-0500 · 26 0700-27 1600 · SUN 2300-THU 2259. */
export const NT_WD=['SUN','MON','TUE','WED','THU','FRI','SAT'],NT_MO=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
/* review 22 dec: maand liep verkeerd door (05 JAN na 22 DEC gaf 'buiten' terwijl hij gold). Nu: alles eerst naar maand-dag, een dag zonder maand die terugloopt = volgende maand, en bij elke twijfel null. */
export function ntSched(n,t=Date.now()){let S=String(n.sched||'').replace(/\s+/g,' ').trim().toUpperCase();const DAY=864e5,v0=ntD(n.van),v1=n.tot==='PERM'?t+400*DAY:ntD(n.tot);
  if(isNaN(v0)||isNaN(v1))return S?null:true;if(!(v0<=t&&t<v1))return false;if(!S)return true;
  /* #46 (23 dec): SR/SS = zon op/onder, evt. MINUS15/PLUS30. Per dag berekend voor het midden van Nederland (udpUTC); in Oost en West scheelt dat tot ±10 minuten, dus het venster is aan beide kanten 10 minuten ruimer: liever te vroeg 'geldt nu' dan te laat. */
  {const [u0,u1]=udpUTC(new Date(t)),Z={SR:u0+15,SS:u1-15};S=S.replace(/(-?)\b(SR|SS)(?:\s*(MINUS|PLUS)\s*(\d{1,3}))?(?=\s*-|\b)/g,(q,h,z,pm,d)=>{const m=((Z[z]+(d?(pm==='PLUS'?+d:-d):0)+(h?10:-10))%1440+1440)%1440;return h+String(Math.floor(m/60)).padStart(2,'0')+String(m%60).padStart(2,'0');});}
  const MO='(?:'+NT_MO.join('|')+')',WD='(?:'+NT_WD.join('|')+')',X=(p,f)=>new RegExp(p.replace(/MO/g,MO).replace(/WD/g,WD),f);
  S=S.replace(X('\\b(\\d\\d) (MO)-(\\d\\d) (MO)\\b','g'),'$2 $1-$4 $3');if(X('^\\d\\d(?:-\\d\\d)?(?: \\d\\d(?:-\\d\\d)?)* MO\\b').test(S))S=S.replace(X('\\b(\\d\\d(?:-\\d\\d)?(?: \\d\\d(?:-\\d\\d)?)*) (MO)\\b','g'),'$2 $1');
  const mins=(q,e)=>{const h=+q.slice(0,2),m=+q.slice(2);return h>24||m>59||(h===24&&m)?NaN:(h*60+m+(e&&m===59?1:0))*6e4;},d0=x=>Math.floor(x/DAY)*DAY,Y=new Date(v0).getUTCFullYear();
  let bad=false,mo=null,ld=0,last=null;const step=(m,d)=>{/* maand van deze dag; onbekend blijft onbekend */if(m!==null)mo=m;else if(mo!==null&&d<ld)mo=(mo+1)%12;ld=d;return mo;};
  const inT=(D,T)=>T.some(([a,b])=>{const s=D+a,e=D+b+(b<=a?DAY:0);return t>=s&&t<e;});
  for(const g of S.split(/\s*,\s*/)){if(!g)continue;let m;
    /* aaneengesloten: van dag+tijd tot dag+tijd */
    if((m=X('^(WD) (\\d{4})-(WD) (\\d{4})$').exec(g))){const a=NT_WD.indexOf(m[1]),b=NT_WD.indexOf(m[3]),D=d0(t),p=mins(m[2]),q=mins(m[4],1);if(isNaN(p)||isNaN(q)){bad=true;continue;}for(let k=0;k<8;k++){const z=D-k*DAY;if(new Date(z).getUTCDay()===a){let w=((b-a+7)%7)*DAY;if(w+q<=p)w+=7*DAY;if(t>=z+p&&t<z+w+q)return true;}}continue;}
    if((m=X('^(?:(MO) )?(\\d\\d) (\\d{4})-(?:(MO) )?(\\d\\d) (\\d{4})$').exec(g))){const p=mins(m[3]),q=mins(m[6],1);if(isNaN(p)||isNaN(q)){bad=true;continue;}const m1=step(m[1]?NT_MO.indexOf(m[1]):null,+m[2]),m2=step(m[4]?NT_MO.indexOf(m[4]):null,+m[5]);
      for(let k=0;k<26;k++){const z=new Date(Date.UTC(Y,k-1,+m[2]));if(z.getUTCDate()!==+m[2]||(m1!==null&&z.getUTCMonth()!==m1))continue;/* 31 nov = 1 dec */let e=null;for(let c=0;c<13&&e===null;c++){const w=Date.UTC(z.getUTCFullYear(),z.getUTCMonth()+c,+m[5]),o=new Date(w);if(w>=+z&&o.getUTCDate()===+m[5]&&(m2===null||o.getUTCMonth()===m2))e=w;}if(e!==null&&t>=+z+p&&t<e+q)return true;}continue;}
    const T=[...g.matchAll(/\b(\d{4})-(\d{4})\b/g)].map(q=>[mins(q[1]),mins(q[2],1)]),ds=g.replace(/\b\d{4}-\d{4}\b/g,'').replace(/\s+/g,' ').trim();if(!T.length||T.flat().some(isNaN)){bad=true;continue;}
    let ok=null;const W=ds.split(' ').filter(Boolean);
    if(!ds)ok=last||(()=>true);else if(ds==='DAILY')ok=()=>true;
    else if(W.every(w=>X('^WD(?:-WD)?$').test(w))){const A=new Set();for(const w of W){const [a,b]=w.split('-').map(x=>NT_WD.indexOf(x));for(let k=a;;k=(k+1)%7){A.add(k);if(b===undefined||k===b)break;}}ok=D=>A.has(new Date(D).getUTCDay());}
    else if((m=X('^(MO) (\\d\\d)-(MO) (\\d\\d)$').exec(ds))){const a=NT_MO.indexOf(m[1])*100+ +m[2],b=NT_MO.indexOf(m[3])*100+ +m[4];mo=NT_MO.indexOf(m[3]);ld=+m[4];ok=D=>{const q=new Date(D),x=q.getUTCMonth()*100+q.getUTCDate();return a<=b?x>=a&&x<=b:x>=a||x<=b;};}
    else if(W.every(w=>X('^(?:MO|\\d\\d(?:-\\d\\d)?)$').test(w))){const A=[];let nm=null;for(const w of W){if(/^[A-Z]/.test(w)){nm=NT_MO.indexOf(w);continue;}const [a,b]=w.split('-').map(Number),m1=step(nm,a);nm=null;if(b===undefined)A.push([m1,a,m1,a]);else A.push([m1,a,step(null,b),b]);}if(!A.length){bad=true;continue;}
      ok=D=>{const q=new Date(D),M=q.getUTCMonth(),d=q.getUTCDate();return A.some(([m1,a,m2,b])=>m1===null?(a<=b?d>=a&&d<=b:d>=a||d<=b):m1===m2?M===m1&&d>=a&&d<=b:(M===m1&&d>=a)||(M===m2&&d<=b));};}
    if(!ok){bad=true;continue;}if(ds)last=ok;const D=d0(t);if((ok(D)&&inT(D,T))||(ok(D-DAY)&&inT(D-DAY,T)))return true;}
  return bad?null:false;}
/* #162: een schema van een hele regel of meer vult op een telefoon de halve sonde → eerst 'nu binnen/buiten het schema', de tijden uitklapbaar onder de tekst. Kort schema, of een dat de app niet kan lezen: gewoon voluit. */
export const ntLang=n=>String(n.sched||'').length>40&&new Date(n.van)<=Date.now()&&ntSched(n)===true;/* alleen inklappen als hij nu geldt: buiten het schema wil je juist zien wanneer hij weer begint */
/* #188 (issue 242): 'RESTRICTED AREA EHR66 (…) EXCLUDED' noemt een gebied dat er juist níet bij hoort. ntUitz = de gebieden die regel E uitzondert, ervoor (EXCLUDING, EXCEPT, OUTSIDE …) of erachter (… EXCLUDED), ook als rijtje.
   Bij twijfel liever te veel: een NOTAM zonder gebied tekent de app zelf, dus hij verdwijnt nooit. */
const ID='EH(?:TRA|TSA|R|D|P)\\d+[A-Z]?\\b(?:\\s*\\([^)]*\\))?',SRT='(?:(?:THE|TEMPORARY|RESTRICTED|RESERVED|SEGREGATED|PROHIBITED|DANGER|AIRSPACES?|AREAS?|FOR|OF|IN|WITHIN)\\s+)*',RIJ=ID+'(?:(?:\\s*[,/&]\\s*|\\s+)(?:AND\\s+|OR\\s+)?'+SRT+ID+')*';
const UITZ=[RIJ+'\\s*,?\\s*(?:(?:IS|ARE|WILL BE)\\s+)?(?:EXCLUDED|EXCEPTED|EXEMPTED|NOT INCLUDED)\\b','\\b(?:EXCLUDING|EXCLUDES|EXCL\\.?|EXCEPT(?:ING)?|EXCEPTION|OUTSIDE|NOT INCLUDING)\\s+'+SRT+RIJ].map(p=>new RegExp(p,'g'));
export function ntUitz(e){const S=String(e||'').toUpperCase().replace(/\s+/g,' '),U=new Set();for(const r of UITZ)for(const m of S.match(r)||[])for(const i of m.match(/\bEH(?:TRA|TSA|R|D|P)\d+[A-Z]?\b/g))U.add(i);return U;}
/* eigen vorm = coördinaten in de tekst. Zo'n NOTAM wordt altijd zelf getekend, ook als hij daarnaast een bekend gebied noemt */
export const ntVorm=e=>/\b\d{4,6}[NS]\s*\d{5,7}[EW]\b/.test(String(e||''));
/* #188 (issue 243): NOTAMs die een CTR veranderen: de CTR zelf (QAC*), veld gesloten (QFALC), andere openingstijden (QFAAH). Zelfde keuze als VELD in tools/build_notam_app.py */
export const ntVeld=q=>/^Q(?:AC(?!TT|XX|CN|CC)..|FALC|FAAH)$/.test(q||'');
/* #188: NOTAMs over een TMA: de TMA zelf (QAT*), verkeersleiding (QSC*) of vluchtinformatie (QSE*). Zelfde keuze als DIENST in tools/build_notam_app.py.
   ntTma(tekst, naam): noemt de tekst deze TMA? 'ALL NIEUW MILLIGEN TMA' = elke sector; 'MAASTRICHT TMA1' of 'LELYSTAD TMA 1 AND 2' = alleen die nummers. ntWeg = wat er ontbreekt, in de woorden van de app. */
export const ntDienst=q=>/^Q(?:AT|SC|SE)(?!TT|XX|CN|CC)..$/.test(q||'');
export function ntTma(e,naam){const S=String(e||'').toUpperCase().replace(/\s+/g,' '),m=/^(.+?) TMA\b\s*(\d+)?/.exec(String(naam).toUpperCase());if(!m)return false;
  return [...S.matchAll(new RegExp('\\b'+m[1].replace(/[^A-Z0-9 ]/g,'.')+' TMA\\s*(\\d+(?:\\s*(?:,|/|&|AND)\\s*\\d+\\b)*)?','g'))].some(q=>!q[1]||!!m[2]&&q[1].match(/\d+/g).includes(m[2]));}
/* 'MAASTRICHT TMA1 OUTSIDE OPR HR OF …': geldt alleen als het veld dicht is */
export const ntBuiten=(e,naam)=>{const m=/^(.+?) TMA\b\s*(\d+)?/.exec(String(naam).toUpperCase());return !!m&&new RegExp('\\b'+m[1].replace(/[^A-Z0-9 ]/g,'.')+' TMA\\s*'+(m[2]?'(?:'+m[2]+')?':'')+'(?: AND BELOW)? OUTSIDE OPR').test(String(e||'').toUpperCase().replace(/\s+/g,' '));};
export const ntWeg=e=>/\bNO (?:ATC|AIR TRAFFIC CONTROL)\b/.test(e||'')?'verkeersleiding':/\bNO (?:FIS|FLIGHT INFORMATION)\b/.test(e||'')?'vluchtinformatie':'';
/* de tijden staan in vrije tekst en elk veld schrijft ze anders: niet lezen, maar de CTR als mogelijk actief behandelen zolang de NOTAM geldt */
/* de tekst zegt zelf dat je er niet in mag, bv. 'AREA PROHIBITED' (Z0154/26 Volkel) */
export const ntVerboden=n=>/^Q?R/.test(n.q||'')&&/\bPROHIBITED\b/.test(n.e||'')&&!ntKern(n).wie;/* #203: 'PROHIBITED FOR ALL RPAS' is een verbod voor drones, niet voor jou: dan oranje */
export const ntNu=n=>ntVal(n)&&ntSched(n)!==false,ntUur=n=>/(?:AH|CA)$/.test(n.q)&&ntNu(n);
/* Christian 31 dec: 'rood gebied, maar zodra ik erop klik is hij ineens oranje'. Eén kleur per NOTAM voor volume, oplichten, melding, sonde en doorsnede: verboden en nu van kracht = rood, anders oranje */
export const ntKleur=n=>ntVerboden(n)&&ntNu(n)?'#b3261e':'#ff9800';
/* #199 (Christian 30 dec: 'hoe geef ik de belangrijkste punten in sleutelwoorden weer?'): de kern van een NOTAM, uit de Engelse tekst zelf: wat, wat moet je, en voor wie. De hele tekst staat in de sonde.
   Zinnen over uitzonderingen (EXEMPTED, EXCLUDED …) tellen niet mee. Herkent de app niets, dan is wat = '' en blijft de tekst zelf staan. De Q-code is hier geen houvast: lasershows staan onder QWO, vuurwerk onder QWZ. */
const WAT=[[/COUNTER-?UAS/,'drone-afweer'],[/LIVE AMMUNITION|FIRING|GUNNERY/,'schieten'],[/LASER ?SHOW|LASER/,'lasershow'],[/LIGHT ?SHOW|SEARCHLIGHT/,'lichtshow'],[/FIREWORKS?/,'vuurwerk'],[/DRONE ?SHOW/,'droneshow'],[/\b(?:UAS|UAV|RPAS|DRONES?|UNMANNED)\b/,'drones'],[/PARACHUT|\bPJE\b|PARADROP/,'parachutisten'],[/MODEL ?(?:FLYING|ACFT|AIRCRAFT)/,'modelvliegtuigen'],[/BALLOON/,'ballonnen'],[/AEROBATIC/,'kunstvlucht'],[/AIR ?(?:DISPLAY|SHOW)/,'vliegshow'],[/GLIDER/,'zweefvliegtuigen'],[/CRANE/,'kraan'],[/WIND ?(?:FARM|PARK|TURBINE)/,'windpark'],[/\b(?:MAST|TOWER|CHIMNEY|OBSTACLES?|PILING RIG)\b/,'obstakel'],[/\bEXER(?:CISES?)?\b/,'oefening'],[/CEREMONY/,'ceremonie']];
export function ntKern(n){const T=String(n.e||'').toUpperCase().replace(/\s+/g,' '),Z=T.split(/(?<=[A-Z)])\. ?(?=[A-Z])/).filter(z=>!/EXEMPT|EXCLUD|EXCEPT/.test(z)),K=Z.join('. '),w=WAT.filter(([r])=>r.test(K)).map(x=>x[1]).filter((x,i,a)=>!(x==='drones'&&(a.includes('drone-afweer')||a.includes('droneshow')))&&!(x==='schieten'&&a.includes('drone-afweer'))).slice(0,2);
  const wie=/^MIL ACFT/.test(T)?'militaire vliegtuigen':/PROHIBITED FOR ALL RPAS/.test(T)?'drones':'';
  return {wat:w.join(' en '),moet:/PROHIBITED|NO OVERFLYING/.test(K)?'verboden'+(/PERMISSION|COORDINATED FLIGHTS/.test(T)?' zonder toestemming':''):/AVOID|KEEP CLEAR/.test(K)?'mijden':'',wie};}
