/* Welk luchtruim geldt en wat mag er (#54): stapeling, klaring, actieve tijden van R en D, transponder en radio. Invoer = gebieden uit LAYERS; geen DOM, geen plek of toestel van de app. De tijd komt uit localTime (app/tijd). */
import {localTime,udpNow} from 'app/tijd';
import {EXCL,AIPINFO,TMZ_OFF,isInfo,MIL_ATC,milNight} from 'app/aip';

export const contains=(f,alt)=>alt>=f.lo&&alt<f.hi;
/* 24 dec: soorten die in de data één laag delen, maar volgens de AIP iets anders zijn */
/* 24 dec: 'Memorial TSA' (AIP ENR 2.2 §7): herdenkingen, geen militaire oefeningen. De app noemde ze militair en zei bij een leeg EAUP 'lijkt vrij'; ze staan daar niet in. Tijden lokaal (zomertijd); [wanneer, ook via NOTAM]. */
export const MEM={EHTSA16A:'4 mei van 18:55 tot 21:30',EHTSA16B:'4 mei van 19:58 tot 20:04',EHTSA17:'4 mei van 14:00 tot 15:00',EHTSA18:'4 mei van 19:30 tot 20:30',EHTSA19:'4 mei van 19:10 tot 20:40',EHTSA20:'15 augustus van 19:00 tot 23:00',EHTSA21:'4 mei van 19:00 tot 21:00',EHTSA22:'4 oktober van 18:00 tot 19:00',EHTSA23:'de laatste zondag van mei',EHTSA24:'4 mei en rond 1 juli',EHTSA27:'Veteranendag, de laatste zaterdag van juni',EHTSA28:'de eerste zaterdag van september'};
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
export const maldenOn=t=>!!t.hol||t.dow===6||t.dow===0||(t.dow===5&&t.min>=17*60)||(t.dow===1&&t.min<9*60),exOn=g=>g.ident!=='EHAAGLD087'||maldenOn(localTime());
export const excludedBy=(f,list,alt)=>(EXCL[f.ident]||[]).map(id=>list.find(g=>g.ident===id&&contains(g,alt)&&exOn(g))).find(Boolean);
export const applies=(list,alt)=>list.filter(f=>contains(f,alt)&&!excludedBy(f,list,alt));
export function effLo(f,col){let lo=f.lo;for(let k=0;k<4;k++){const ex=(EXCL[f.ident]||[]).map(id=>col.find(g=>g.ident===id&&contains(g,lo)&&exOn(g))).find(Boolean);if(!ex)break;lo=ex.hi;}return lo<f.hi?lo:null;}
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
   actief worden. h = altijd · m = ma–do 08–24, vr 08–17 · w = ma–vr 08–17 · u = ma–vr binnen de UDP, niet op HOL · n = alleen via NOTAM; hoofdletter = daarbuiten ook via AUP/UUP. Tijden lokaal (zomer en winter gelijk). */
export const R_AIP={EHR3:'h',EHR3A:'m',EHR3B:'M',EHR4:'m',EHR4A:'M',EHR4B:'m',EHR4C:'m',EHR4D:'m',EHR4E:'M',EHR4F:'m',EHR8:'m',EHR8A:'M',EHR9:'m',EHR61:'m',EHR62:'m',EHR63:'m',EHR65:'w',EHR66:'u',EHR2:'n',EHR2A:'n',EHR2B:'n',EHR2C:'n',EHR49:'n',EHR64:'n',EHR68:'n',EHR89:'n',EHSUP28:'s',
  EHD06:'M',EHD07:'M',EHD08:'M',EHD09:'M',EHD018:'M',EHD41D:'M',EHD41A:'n',EHD41B:'n',EHD41C:'n'};/* D-gebieden boven zee: ENR 5.1 'Prohibited when activated, unless permission' */
export const R_WHEN={s:'ma–do, dag en nacht',m:'ma–do 08:00–24:00 en vr 08:00–17:00',w:'ma–vr 08:00–17:00',u:'ma–vr binnen de daglichtperiode (UDP), niet op feestdagen'};
export function rNu(id,t=localTime()){const k=(R_AIP[id]||'').toLowerCase(),wk=t.dow>=1&&t.dow<=5;return k==='h'?true:k==='s'?t.dow>=1&&t.dow<=4/* SUN 2300 (2200) - THU 2259 (2159) UTC */:k==='m'?wk&&t.min>=480&&(t.dow<5||t.min<1020):k==='w'?wk&&t.min>=480&&t.min<1020:k==='u'?wk&&!t.hol&&udpNow(t).inUdp:null;}/* null = staat niet in de AIP-tijden: alleen de NOTAM weet het */
export function rTxt(id){const c=R_AIP[id],k=(c||'').toLowerCase(),wie=c===k?'Dutch MIL Info 132.350':'de militaire verkeersleiding',soort=k==='u'?'Dronetests.':'Militair.';if(!c)return '';
  if(k==='s')return 'Drones die medische spullen vervoeren, tot 500 ft boven de grond. Verboden ma–do, dag en nacht, ook voor ballonnen en zweefvliegtuigen (AIP SUP 28/2026, t/m 16 september 2027). Check ook de NOTAMs.';
  return k==='h'?'Militair, altijd verboden (H24, AIP ENR 5.1): hier vlieg je niet in.':k==='n'?`${soort} Wordt via NOTAM actief: check de NOTAMs. Actief = verboden zonder toestemming van ${wie}.`:`${soort} Actief ${R_WHEN[k]}; daarbuiten via ${c===k?'NOTAM':'AUP/UUP of NOTAM'}. Actief = verboden zonder toestemming van ${wie}.`;}
for(const k in R_AIP)AIPINFO[k]={...AIPINFO[k],warn:(/^EHD/.test(k)?'Gevaarlijk gebied (D). ':'Beperkt gebied (R). ')+rTxt(k)};
AIPINFO.EHD70={...AIPINFO.EHD70,warn:'Gevaarlijk gebied (D), altijd (H24): sterke radiostraling (AIP ENR 5.1).'};
/* 5 dec (AIP ENR 1.4): klasse A = alleen IFR. VFR krijgt daar nooit een klaring → geen klaringsknop, planner vliegt er nooit doorheen (d_class_a) */
export const VFR_BAN=f=>!!f&&f.cls==='A';
export const rmzLive=f=>f.layer==='RMZ'&&f.active!==false&&!!(AIPINFO[f.ident]&&AIPINFO[f.ident].freq);
export const tmzTxt=f=>f.ident==='EHAMTMZ'?'Transponder (mode S) aan: squawk 7020 en uitluisteren op Amsterdam Information 124.300, allebei verplicht (AIP ENR 1.2). Zweefvliegtuigen, paragliders, deltavliegers en paramotors zijn vrijgesteld.':f.ident==='EHAARTMZ'?'Transponder (mode S) én radio verplicht (RTMZ boven zee), en een vliegplan. Zie AIP ENR 2.2.':f.ident==='EHRDTMZ'?'Transponder (mode S) aan: squawk 7000. Sterk aangeraden onder Rotterdam TMA 1 en 2: luister Amsterdam Information 124.300 uit en zet dan 7020; heb je echt contact, dan weer 7000 (AIP ENR 1.2 §8.2).':'Transponder (mode S) aan: squawk 7000, tenzij de verkeersleiding iets anders zegt.'+(f.paraLo?` Voor paragliders en deltavliegers zonder motor begint hij pas op ${f.loTxt} (AIP ENR 2.2).`:TMZ_OFF[f.ident]!==undefined?' De ondergrens wisselt met de tijd.':'');
