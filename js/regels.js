/* Welk luchtruim geldt en wat mag er (#54): stapeling, klaring, actieve tijden van R en D, transponder en radio. Invoer = gebieden uit LAYERS; geen DOM, geen plek of toestel van de app. De tijd komt uit localTime (app/tijd). */
import {localTime,udpNow,hm,weekTxt} from 'app/tijd';
import {EXCL,AIPINFO,TMZ_OFF,isInfo,MIL_ATC,milNight,inTijd,AIP_TIJD} from 'app/aip';

/* #19: staat een grens in ft AGL in de AIP (loAgl, hiAgl), dan telt hij vanaf de grond: ft AMSL = AIP-waarde + maaiveld. g = maaiveld ter plaatse in ft; kolom() zet het als .g op de lijst */
export const loOp=(f,g=0)=>f.loAgl?f.lo+g:f.lo,hiOp=(f,g=0)=>f.hiAgl?f.hi+g:f.hi;
export const contains=(f,alt,g=0)=>alt>=loOp(f,g)&&alt<hiOp(f,g);
/* 24 dec: soorten die in de data één laag delen, maar volgens de AIP iets anders zijn */
/* 24 dec: 'Memorial TSA' (AIP ENR 2.2 §7): herdenkingen, geen militaire oefeningen. De app noemde ze militair en zei bij een leeg EAUP 'lijkt vrij'; ze staan daar niet in. Datum en tijd staan er letterlijk zoals in de AIP (#202: tussen haakjes = UTC in de zomer); MEM is de Nederlandse tekst. */
export const MEM_UTC={EHTSA16A:'04 MAY - (1655-1930)',EHTSA16B:'04 MAY - (1758-1804)',EHTSA17:'04 MAY - (1200-1300)',EHTSA18:'04 MAY - (1730-1830)',EHTSA19:'04 MAY - (1710-1840)',EHTSA20:'15 AUG - (1700-2100)',EHTSA21:'04 MAY - (1700-1900)',EHTSA22:'04 OCT - (1600-1700)'};
const memNl=s=>{const [,d,mn,a,b]=/^(\d\d) ([A-Z]{3}) - \((\d{4})-(\d{4})\)$/.exec(s),z=x=>hm(+x.slice(0,2)*60+ +x.slice(2)+120);return `${+d} ${({MAY:'mei',AUG:'augustus',OCT:'oktober'})[mn]} van ${z(a)} tot ${z(b)}`;};
export const MEM={...Object.fromEntries(Object.entries(MEM_UTC).map(([k,v])=>[k,memNl(v)])),EHTSA23:'de laatste zondag van mei',EHTSA24:'4 mei en rond 1 juli',EHTSA27:'Veteranendag, de laatste zaterdag van juni',EHTSA28:'de eerste zaterdag van september'};
/* 2 jan (zelf gevonden in de eerste rondvlucht): op een gewone dinsdag zette 'Roermond, verboden de eerste zaterdag van september' de vlucht stil. Kan de herdenking op deze datum zijn? Hele dag, ruim genomen; de tijd zelf staat in de tekst */
export function memKan(id,d){const m=d.getMonth()+1,g=d.getDate(),w=d.getDay(),laatste=n=>g+7>n;return {EHTSA20:m===8&&g===15,EHTSA22:m===10&&g===4,EHTSA23:m===5&&w===0&&laatste(31),EHTSA24:m===5&&g===4||m===6&&g>=24||m===7&&g<=8,EHTSA27:m===6&&w===6&&laatste(30),EHTSA28:m===9&&w===6&&g<=7}[id]??(m===5&&g===4);}
export const memTxt=id=>`Herdenking: verboden op ${MEM[id]}${['EHTSA20','EHTSA22'].includes(id)?'':['EHTSA23','EHTSA24','EHTSA27','EHTSA28'].includes(id)?'; tijden via NOTAM':'; andere dagen via NOTAM'} (AIP ENR 2.2).`,isMil=f=>(f.layer==='TRA'||f.layer==='TSA')&&!MEM[f.ident]&&f.ident!=='EHTSA67';
/* ENR 5.2 per gebied: 10A, 10B, 12, 12A, 15, 15A 'AUP/UUP or NOTAM outside defined period' (MON-THU 0700-2300, FRI 0700-1600 UTC, zomer een uur eerder), 80 'AUP/UUP or NOTAM'; de rest alleen 'Activated by NOTAM' */
export const AUP_ID=/^EHTRA(10A|10B|12A?|15A?|80)$/,viaNotam=f=>isMil(f)&&/^EH/.test(f.ident)&&!AUP_ID.test(f.ident);
export const typeKey=f=>MEM[f.ident]?'MEM':f.ident==='EHTSA67'?'UASN':viaNotam(f)?'MILN':/^EHAASFLA/.test(f.ident)?'SFLA':f.layer==='LFA'&&!/^EHSLFAG/.test(f.ident)?'LFAD':/^EHBDATZ/.test(f.ident)?'ATZB':f.layer;
export const CTRL=['CTR','TMA','CTA'];
// welk gecontroleerd luchtruim "geldt": CTR gaat voor; anders het kleinste (meest lokale) TMA/CTA
export function governing(list){const c=list.filter(f=>CTRL.includes(f.layer)&&f.cls);if(!c.length)return null;
  const ctr=c.filter(f=>f.layer==='CTR');const pool=ctr.length?ctr:c;return pool.slice().sort((a,b)=>a.size-b.size)[0];}
export const needsClr=f=>f&&['A','B','C','D'].includes(f.cls);
/* ENR 5.5: Malden Area bestaat alleen 'FRI 1600 (1500)-MON 0800 (0700), HOL H24' = vr 17:00 t/m ma 09:00 lokaal; doordeweeks geldt TMZ D daar dus gewoon (tot 24 dec: altijd uitgezonderd) */
export const maldenOn=t=>inTijd('malden',t),exOn=g=>g.ident!=='EHAAGLD087'||maldenOn(localTime());
export const excludedBy=(f,list,alt)=>(EXCL[f.ident]||[]).map(id=>list.find(g=>g.ident===id&&contains(g,alt,list.g)&&exOn(g))).find(Boolean);
export const applies=(list,alt)=>list.filter(f=>contains(f,alt,list.g)&&!excludedBy(f,list,alt));
export function effLo(f,col){let lo=loOp(f,col.g);for(let k=0;k<4;k++){const ex=(EXCL[f.ident]||[]).map(id=>col.find(g=>g.ident===id&&contains(g,lo,col.g)&&exOn(g))).find(Boolean);if(!ex)break;lo=hiOp(ex,col.g);}return lo<hiOp(f,col.g)?lo:null;}
/* RT per blok (BACKLOG P3, 28 nov): wat je op de radio en met de transponder doet. CTR = klaring, RMZ = tweewegcontact zonder klaring,
   TMZ = transponder (SERA.6005); eenheden/frequenties uit AIPINFO (eAIP); EHEH: CTR = eerst Tower, TMA oversteken = Arrival (AD 2.17/2.18, geverifieerd 28 nov). Vereenvoudigd. */
/* AD 2.22: 'All VFR flights within the … CTR shall submit a flight plan' */
export const CTR_FPL=['EHAM','EHRD','EHBK','EHGG','EHLE','EHEH'];
export function rtAdvice(f){const i=AIPINFO[f.ident],u=i&&i.freq?`<b>${i.unit.replace(/\s*\(.*\)/,'')} ${i.freq}</b>`:'de verkeersleiding (zie AIP)';
  if(f.layer==='CTR'){if(f.active===false)return f.viaRmz?`Toren dicht, dus RMZ: vóór binnenvliegen oproepen bij <b>${f.viaRmz.unit} ${f.viaRmz.freq}</b> en tweewegcontact houden. Een klaring is niet nodig.`:'Nu niet actief.';
    if(f.ident==='EHAM')return `Het advies is: mijd deze CTR. Toch erin? Vooraf een vliegplan (niet via de radio), transponder (mode S) aan en minstens 2 minuten vóór de grens klaring vragen bij ${u} (AD 2 EHAM 2.22).`;
    return `Minstens 2 minuten vóór de grens oproepen bij ${u}: roepnaam, type, van, naar, positie, hoogte, route. Pas naar binnen met klaring; lees die terug.${f.ident==='EHEH'?' Transponder (mode S) is hier verplicht (AD 2 EHEH 2.22).':''}${CTR_FPL.some(q=>f.ident.startsWith(q))?' Vliegplan verplicht.':''}`;}
  if(f.layer==='RMZ')return `Vóór binnenvliegen oproepen bij ${u} en tweewegcontact houden. Een klaring is niet nodig.`;
  if(f.layer==='TMZ')return tmzTxt(f);/* 24 dec: zei hier 'mode A+C of S' en 7000, ook in de TMZ Schiphol Area; ENR 2.2 eist mode S, ENR 1.2 §4.2 code 7020 */
  if(f.layer==='TMA'||f.layer==='CTA'){if(f.cls==='A')return 'VFR mag hier niet in: blijf eronder.';if(/[BCD]/.test(f.cls||'')&&i&&isInfo(i.unit))return `Klaring nodig van de ${MIL_ATC}, niet van Info. Aanvragen via ${u}, ${milNight(localTime())?'’s nachts 10 minuten vooraf':'vóór de grens'}. Of blijf eronder.`;if(/[BCD]/.test(f.cls||''))return `Oversteken alleen met een klaring van ${u}; oproepen vóór de grens en de klaring teruglezen. Of blijf eronder.`;if(f.cls==='E')return 'Geen klaring nodig. Uitluisteren is verstandig (advies).';}
  if(f.layer==='P')return 'Nooit in, ook niet met radiocontact.';
  return '';}
/* 23 dec: elk beperkt gebied (R) met zijn tijden uit ENR 5.1 (gelezen AMDT 13-2026). De sonde zei bij 16 gebieden alleen 'zie AIP', ook bij Oldebroek (EHR3: H24 verboden), en de melding zei 'nu actief' bij gebieden die alleen via NOTAM
   actief worden. h = altijd · m = ma–do 08–24, vr 08–17 · w = ma–vr 08–17 · u = ma–vr binnen de UDP, niet op HOL · n = alleen via NOTAM; hoofdletter = daarbuiten ook via AUP/UUP. De tijden zelf staan in UTC in AIP_TIJD (js/aip.js, #202). */
export const R_AIP={EHR3:'h',EHR3A:'m',EHR3B:'M',EHR4:'m',EHR4A:'M',EHR4B:'m',EHR4C:'m',EHR4D:'m',EHR4E:'M',EHR4F:'m',EHR8:'m',EHR8A:'M',EHR9:'m',EHR61:'m',EHR62:'m',EHR63:'m',EHR65:'w',EHR66:'u',EHR2:'n',EHR2A:'n',EHR2B:'n',EHR2C:'n',EHR49:'n',EHR64:'n',EHR68:'n',EHR89:'n',EHSUP28:'s',
  EHD06:'M',EHD07:'M',EHD08:'M',EHD09:'M',EHD018:'M',EHD41D:'M',EHD41A:'n',EHD41B:'n',EHD41C:'n'};/* D-gebieden boven zee: ENR 5.1 'Prohibited when activated, unless permission' */
export const R_WHEN={s:'ma–do, dag en nacht',get m(){return weekTxt(AIP_TIJD.m);},get w(){return weekTxt(AIP_TIJD.w);},u:'ma–vr binnen de daglichtperiode (UDP), niet op feestdagen'};
export function rNu(id,t=localTime()){const k=(R_AIP[id]||'').toLowerCase(),wk=t.dow>=1&&t.dow<=5;return k==='h'?true:k==='s'||k==='m'||k==='w'?inTijd(k,t):k==='u'?wk&&!t.hol&&udpNow(t).inUdp:null;}/* null = staat niet in de AIP-tijden: alleen de NOTAM weet het */
export function rTxt(id){const c=R_AIP[id],k=(c||'').toLowerCase(),wie=c===k?'Dutch MIL Info 132.350':'de militaire verkeersleiding',soort=k==='u'?'Dronetests.':'Militair.';if(!c)return '';
  if(k==='s')return 'Drones die medische spullen vervoeren, tot 500 ft boven de grond. Verboden ma–do, dag en nacht, ook voor ballonnen en zweefvliegtuigen (AIP SUP 28/2026, t/m 16 september 2027). Check ook de NOTAMs.';
  return k==='h'?'Militair, altijd verboden (H24, AIP ENR 5.1): hier vlieg je niet in.':k==='n'?`${soort} Wordt via NOTAM actief: check de NOTAMs. Actief = verboden zonder toestemming van ${wie}.`:`${soort} Actief ${R_WHEN[k]}; daarbuiten via ${c===k?'NOTAM':'AUP/UUP of NOTAM'}. Actief = verboden zonder toestemming van ${wie}.`;}
for(const k in R_AIP)AIPINFO[k]={...AIPINFO[k],warn:(/^EHD/.test(k)?'Gevaarlijk gebied (D). ':'Beperkt gebied (R). ')+rTxt(k)};
AIPINFO.EHD70={...AIPINFO.EHD70,warn:'Gevaarlijk gebied (D), altijd (H24): sterke radiostraling (AIP ENR 5.1).'};
/* 5 dec (AIP ENR 1.4): klasse A = alleen IFR. VFR krijgt daar nooit een klaring → geen klaringsknop, planner vliegt er nooit doorheen (d_class_a) */
export const VFR_BAN=f=>!!f&&f.cls==='A';
export const rmzLive=f=>f.layer==='RMZ'&&f.active!==false&&!!(AIPINFO[f.ident]&&AIPINFO[f.ident].freq);
export const tmzTxt=f=>f.ident==='EHAMTMZ'?'Transponder (mode S) aan: squawk 7020 en uitluisteren op Amsterdam Information 124.300, allebei verplicht (AIP ENR 1.2). Zweefvliegtuigen, paragliders, deltavliegers en paramotors zijn vrijgesteld.':f.ident==='EHAARTMZ'?'Transponder (mode S) én radio verplicht (RTMZ boven zee), en een vliegplan. Zie AIP ENR 2.2.':f.ident==='EHRDTMZ'?'Transponder (mode S) aan: squawk 7000. Sterk aangeraden onder Rotterdam TMA 1 en 2: luister Amsterdam Information 124.300 uit en zet dan 7020; heb je echt contact, dan weer 7000 (AIP ENR 1.2 §8.2).':'Transponder (mode S) aan: squawk 7000, tenzij de verkeersleiding iets anders zegt.'+(f.paraLo?` Voor paragliders en deltavliegers zonder motor begint hij pas op ${f.loTxt} (AIP ENR 2.2).`:TMZ_OFF[f.ident]!==undefined?' De ondergrens wisselt met de tijd.':'');
