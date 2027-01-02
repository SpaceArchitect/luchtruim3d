/* Eén beeldtaal voor een gebied (#167, #54): kop, rijen, lagen en de melding met 'Wat doe je?'. Geeft HTML-tekst terug; wat van de app afhangt (plek, hoogte, toestel, AIP-link) komt binnen als argument. Sonde, melding en briefing gebruiken dezelfde functies. */
import {AIPINFO,isInfo} from 'app/aip';
import {SCHERM,zonderMotor} from 'app/vlucht';
import {MEM,isMil,viaNotam,R_WHEN,CTRL,governing,needsClr,applies,effLo,rtAdvice,R_AIP,rNu,VFR_BAN,rmzLive} from 'app/regels';

/* #47 (5 dec, AIP ENR 1.7 §1.1/§3.2/§3.4, AIRAC 12-2026): transitiehoogte VFR = 3500 ft in de hele Amsterdam FIR (IFR 3000 ft; was hier 3000). Boven 3500 ft kruist VFR op een FL bij de magnetische koers:
   000–179° FL055, 075, 095 …; 180–359° FL045, 065, 085 … (FL035 ligt onder de TL, die ≥ 4000 ft is). Vereenvoudigd: ware koers (variatie ±2°) en hoogte = FL (QNH 1013). */
export const VFR_TA=3500;
export function vfrLvl(alt,hdg){if(alt<=VFR_TA+100)return '';const b=hdg%360<180?5500:4500,f=x=>String(x/100).padStart(3,'0');if(alt<b-150)return 'FL'+f(b);
  const lo=b+Math.floor((alt-b)/2000)*2000;return alt-lo<=150||lo+2000-alt<=150?'':'FL'+f(lo)+'/'+f(lo+2000);}
export const fmtAlt=a=>{a=Math.floor(a/50)*50;return a>VFR_TA?'FL'+String(Math.floor(a/100)).padStart(3,'0')+' ('+a+' ft)':a+' ft';};
/* ENR 5.2 'Prohibited when activated, unless permission from …': overal MILATCC Schiphol, op de radio 'Dutch MIL Info' 132.350 (Christian 30 dec: die naam staat ook in de rest van de app), behalve hier (getoetst door tools/aip_check.py) */
export const TRA_WIE={EHTRA10A:'militaire verkeersleiding',EHTRA12:'militaire verkeersleiding',EHTRA12A:'militaire verkeersleiding',EHTRA15A:'militaire verkeersleiding',EHTRA58:'Dutch MIL Info of Gilze-Rijen Tower'};
/* #199 (Christian 30 dec: 'hoe kan ik de belangrijkste punten uit de AIP in sleutelwoorden weergeven?'): de kern per gebied voor een melding tijdens het vliegen: wat, wanneer, van wie. Geen zinnen; de hele regel staat achter het boekje en in de sonde (rTxt).
   Bronnen: P en R = ENR 5.1, TRA/TSA = ENR 5.2, PJA = ENR 5.5, herdenkingen = ENR 2.2, drones Zwolle = SUP 28/2026. */
export function kern(f,erboven){const r=R_AIP[f.ident],mil=/[A-Z]/.test(r||''),i=AIPINFO[f.ident]||{},op=/Operator: ([^,.(]+)[,.(]/.exec(i.warn||'');
  if(f.layer==='P')return 'eromheen'+(erboven(f)?', of ruim boven '+f.hiTxt:'');
  if(f.layer==='R'){if(r==='s')return rNu(f.ident)?'drones · <b>nu actief</b> tot 500 ft AGL':'drones tot 500 ft AGL · ma–do';if(r==='h')return '<b>altijd verboden</b> (H24)';const n=rNu(f.ident);return n?`toestemming: ${mil?'militaire verkeersleiding':'Dutch MIL Info 132.350'}`:n===false?`buiten vaste tijden · kan via ${mil?'AUP/UUP of ':''}NOTAM`:'actief via NOTAM';}
  if(f.layer==='PJA')return `overdag (UDP)${/daarbuiten via NOTAM/.test(i.warn||'')?' en via NOTAM':''}${op&&!/^zie /.test(op[1])?' · '+op[1].trim():''}`;
  if(f.layer==='UAS')return 'drones tot 600 ft · actief via NOTAM';
  if(MEM[f.ident])return 'herdenking · '+MEM[f.ident];
  if(f.layer==='TRA'||f.layer==='TSA')return `toestemming: ${TRA_WIE[f.ident]||'Dutch MIL Info 132.350'}`;
  return f.layer;}
/* tikvenster (Christian 30 dec, EHR63 Riel: 'redelijk nutteloos knopje meer; de voorwaarde is de NOTAM'): één regel met wanneer het actief is en van wie je toestemming krijgt, in plaats van 'zie AIP' achter ▾ meer. '' = de rijen zeggen het al (CTR, TMA, RMZ, TMZ). Christian 30 dec: 'ik klik op meer en dan is het vaak een overbodige opmerking'; alle 35 teksten achter ▾ meer nagelopen, bijna alles stond er al */
const memRij=f=>MEM[f.ident].replace(/ van (?=\d)/,' ').replace(/ tot /,'–')+(['EHTSA20','EHTSA22'].includes(f.ident)?'':/ van \d/.test(MEM[f.ident])?', anders per NOTAM':', tijden per NOTAM')/* zelfde verdeling als memTxt */;
export function tikRegel(f){const c=R_AIP[f.ident],k=(c||'').toLowerCase();if(f.ident==='EHD70')return 'altijd (H24) · sterke radiostraling';if(f.layer==='P'||k==='h')return 'altijd (H24)';if(MEM[f.ident])return memRij(f);if(f.layer==='CLIMB')return 'overdag (UDP)';if(f.layer==='LFA')return /^EHAASFLA/.test(f.ident)?'overdag (UDP)':/^EHSLFAG/.test(f.ident)?'ma 08:00 – vr 17:00, ook ’s nachts':'werkdagen overdag';if(f.layer==='TRA'||f.layer==='TSA')return viaNotam(f)?'per NOTAM':'per dagplan (AUP/UUP) of NOTAM';if(k==='s')return R_WHEN.s+' · drones tot 500 ft AGL';if(f.layer==='UAS')return 'per NOTAM · drones tot 600 ft';if(f.layer==='PJA')return kern(f,()=>false);
  if(!c)return '';const per=c===k?'per NOTAM':'per AUP/UUP of NOTAM';return R_WHEN[k]?`${R_WHEN[k].replace('binnen de daglichtperiode (UDP)','in de UDP').replace(' en vr',', vr')}, anders ${per}`:per;}
/* van wie, in plaats van twee keer 'toestemming' (Christian 30 dec) */
const tikWie=f=>{const c=R_AIP[f.ident];return c?c===c.toLowerCase()?'Dutch MIL Info 132.350':'de militaire verkeersleiding':(TRA_WIE[f.ident]||'Dutch MIL Info 132.350').replace(/^militaire/,'de militaire');};
/* #209: in een CTR of TMA gaat de regel Klaring over de toren; van het militaire gebied zelf wil je weten of het actief is (Christian 30 dec: bij twijfel Dutch MIL Info 132.350). ENR 5.2: 'Prohibited when activated, unless permission' */
export const actiefVraag=f=>['TRA','TSA'].includes(f.layer)&&!MEM[f.ident]&&/Dutch MIL Info/.test(tikWie(f))?`actief? vraag ${tikWie(f)} · dan alleen met toestemming`:'';
export const tikRij=(f,q)=>R_AIP[f.ident]||!MEM[f.ident]&&['TRA','TSA'].includes(f.layer)?[q[0],q[1],q[2].replace('nu alleen met militaire toestemming','nu alleen via '+tikWie(f)).replace('militaire toestemming als actief','als actief via '+tikWie(f)),q[3]]:q;
/* alle rijen van het tikvenster: alleen wat iets van je vraagt, en wat er nog niet staat */
export function tikRijen(f,ac){const A=gebiedRijen(f,[f],ac),heeftK=A.some(x=>x[1]==='Klaring'&&/^nu |^verboden gebied/.test(x[2]));let R=A.filter(q=>q[0]!=='ok'&&!(q[1]==='Let op'&&(/^(nu|altijd) verboden$/.test(q[2])&&heeftK||f.ident==='EHD70'&&/verboden/.test(q[2])))).map(q=>tikRij(f,q));
  if(f.layer==='LFA')R.push(['op','Let op',/^EHAASFLA/.test(f.ident)?'laagvliegende lesvliegtuigen':'laagvliegende helikopters','']);if(/^EHBDATZ/.test(f.ident))R.push(['cl','Radio','verplicht: 122.155','']);if(f.layer==='RMZ'&&!R.length){const i=AIPINFO[f.ident];R.push(['op','Klaring','eerst oproepen als hij actief is',i&&i.freq?` · ${i.unit.replace(/\s*\(.*\)/,'')} ${i.freq}`:'']);}if(f.cls==='E')R.push(['ok','Klaring','niet nodig',' · kijk uit voor IFR-verkeer']);
  const t=tikRegel(f);if(t)R.push(['','Actief',t.replace(/\d\d:\d\d–\d\d:\d\d/g,'<span style="white-space:nowrap">$&</span>').replace('AUP/UUP','AUP/<wbr>UUP'),'']);return R;}
/* melding tijdens het vliegen: zet het ene feit dat achter ▾ meer zat in de rij zelf. null = geen, dan blijft de uitleg */
export function meldFeit(f){if(f.layer==='R'&&rNu(f.ident)&&(R_AIP[f.ident]||'h')!=='h'&&R_AIP[f.ident]!=='s')return ['nu alleen met militaire toestemming','nu alleen via '+tikWie(f)];if(f.layer==='PJA')return ['parachutisten, mogelijk actief','parachutisten, '+(/daarbuiten via NOTAM/.test((AIPINFO[f.ident]||{}).warn||'')?'overdag en per NOTAM':'overdag (UDP)')];if(MEM[f.ident])return ['verboden als het actief is','verboden '+memRij(f)];return null;}
export function rtButton(f){if(VFR_BAN(f))return '';return ` <button class="nt" data-rt="open:${f.ident}">📻 ${f.layer==='RMZ'?'Oproepen':'Klaring aanvragen'}</button>`;}
export const laagKl=l=>l.g?l.g.color:l.o[0]?l.o[0].color:'#c9d8b0';
export function lagenVan(col,top,ac=null){const cut=[...new Set([0,top,...col.flatMap(f=>[effLo(f,col)??f.lo,f.lo,f.hi===9501?9500:f.hi]).filter(a=>a>0&&a<top)])].sort((a,b)=>a-b),L=[];
  for(let i=0;i+1<cut.length;i++){const a=cut[i],b=cut[i+1],F=applies(col,(a+b)/2),g=governing(F)||null,o=F.filter(f=>!CTRL.includes(f.layer)),l={g,o},key=(g?tc(g.name)+g.cls:'')+laagDoe(l,ac).join();
    if(L.length&&L[L.length-1].key===key){const q=L[L.length-1];q.b=b;for(const f of F)if(!q.all.includes(f))q.all.push(f);}else L.push({a,b,g,o,key,all:F});}
  return L.reverse();}
/* #180 (Christian 26 dec: 'check NOTAM, maar waarom geef je niet gelijk de laatste status?'): de app geeft hier per gebied {t: tekst, nu: geldt op dit moment} of null (niets bekend → 'check NOTAM'). Nooit 'inactief' (CLAUDE.md grens 1). */
let NTS=()=>null;
export const zetNotam=fn=>{NTS=fn;};
export function laagDoe(l,ac=null){const o=l.o,g=l.g,has=k=>o.find(f=>f.layer===k),R=[],fr=f=>{const i=AIPINFO[f.ident];return i&&i.freq?` · ${isInfo(i.unit)&&needsClr(f)?'aanvragen via ':''}${i.unit.replace(/\s*\(.*\)/,'')} ${i.freq}`:'';};/* #157: een klaring komt nooit van Info zelf */
  const rz=has('RMZ')&&rmzLive(has('RMZ'))&&!(g&&g.layer==='CTR')?has('RMZ'):null,tz=o.find(f=>f.ident==='EHAMTMZ')||has('TMZ'),zee=o.some(f=>f.ident==='EHAARTMZ')/* twee TMZ's over elkaar: niet de eerste de beste */,let_=(c,t)=>R.push([c,'Let op',t,'']),nz=g&&(g.layer==='CTR'||g.layer==='TMA'&&g.cls!=='A')?NTS(g):has('RMZ')&&has('RMZ').opg?NTS(has('RMZ')):null,M=o.filter(f=>f.layer==='TRA'||f.layer==='TSA'||R_AIP[f.ident]),nooit=M.find(f=>MEM[f.ident]||R_AIP[f.ident]==='s'),nu=M.some(f=>rNu(f.ident)||(NTS(f)||{}).nu),rzt=rz?` · RMZ: ook eerst oproepen${fr(rz)}`:'';
  if(has('P')||M.some(f=>R_AIP[f.ident]==='h'))R.push(['no','Klaring','verboden gebied','']);else if(g&&g.cls==='A')R.push(['no','Klaring','VFR mag hier niet','']);else if(nu)R.push(['no','Klaring',nooit?'nu verboden':'nu alleen met militaire toestemming',needsClr(g)?` · én klaring${fr(g).replace(/^ · (?=aanvragen)/,', ').replace(/^ · /,' van ')}`:rzt]);else if(needsClr(g))R.push(['cl','Klaring','nodig',fr(g)]);else if(M.length)R.push(nooit?['no','Klaring','verboden als het actief is',rzt]:['op','Klaring','militaire toestemming als actief'/* 26 dec: één regel, anders past 'Wat doe je?' bij bredere letters niet in de briefingkaart; van wie staat in de uitleg */,rzt]);else if(rz)R.push(['cl','Klaring','niet nodig, wel eerst oproepen',fr(rz)]);else if(zee)R.push(['cl','Klaring','niet nodig, wel radio en vliegplan',' · Amsterdam Information, frequentie per sector (ENR 2.2)']);/* 24 dec (2 instructeurs): 'niet nodig' stond naast 'verboden als het actief is'. ENR 5.1/5.2: 'Prohibited when activated, unless permission' */else R.push(['ok','Klaring','niet nodig','']);
  /* ENR 2.2 (TMZ), AD 2 EHEH 2.22 (CTR Eindhoven) = verplicht; ENR 1.6 §2.1: heb je er een, dan staat hij altijd aan, ook waar hij niet verplicht is */
  /* AD 2 EHAM 2.22 §4.2.1: 'VFR flights without a mode S transponder will not be admitted to the Schiphol CTR' */const zv=tz&&tz.ident==='EHAMTMZ',cx=g&&(g.ident==='EHEH'||g.ident==='EHAM');
  if(!(g&&VFR_BAN(g)))/* klasse A: je mag er niet in, dus ook geen transponderadvies (rondgang 2 jan) */R.push(zv&&(ac==='glider'||(ac&&zonderMotor()))&&!cx?['ok','Transponder',`niet verplicht voor ${SCHERM==='para'?'een paraglider':'zweef'}, wel aan als je er een hebt`,'']:tz&&zonderMotor()&&ac&&!cx?['cl','Transponder',`verplicht, zonder transponder blijf je hier uit`,'']:tz||cx?['cl','Transponder','verplicht',zv?` · 7020, uitluisterplicht 124.300${ac?'':' · niet voor zweef en paraglider'}`:'']:['ok','Transponder','aan, als je er een hebt','']);
  /* staat 'verboden als het actief is' al bij Klaring, dan hier alleen de status */const kort=R.some(q=>/^militaire toestemming|^nu alleen met|^verboden als/.test(q[2])),st=(f,nm)=>{const z=NTS(f);return z?`${nm}: ${kort||z.nu?'':'verboden als het actief is. '}${z.t}`:`${nm}: ${kort?'':'verboden als het actief is, '}check de actuele NOTAMs vóór vertrek`;},stk=f=>(NTS(f)||{}).nu?'no':'op';
  if(nz)R.push(['op','Let op',nz.t,nz.u]);/* #188 */
  for(const f of o)if(f.layer==='R'||f.layer==='D')let_(R_AIP[f.ident]==='h'||rNu(f.ident)?'no':stk(f)/* rood = nu verboden; oranje = als het actief is (26 dec) */,R_AIP[f.ident]==='h'||rNu(f.ident)?`${tc(f.name)}: ${R_AIP[f.ident]==='h'?'altijd verboden':'nu verboden'}`:st(f,tc(f.name)));
  {const m=o.filter(f=>f.layer==='TRA'||f.layer==='TSA'),nm=f=>MEM[f.ident]?'herdenking':f.ident.replace(/^EH/,''),g=new Map();/* zelfde status = één regel */for(const f of m){const k=stk(f)+st(f,'§');g.set(k,(g.get(k)||[]).concat(nm(f)));}for(const [k,n] of g)let_(k.slice(0,2),k.slice(2).replace('§',n.join(', ')));}
  if(has('PJA'))let_('op','parachutisten, mogelijk actief');if(has('UAS'))let_('op','drones, als het actief is');if(has('ATZ'))let_('op',/^EHBDATZ/.test(has('ATZ').ident)?'alleen van en naar Budel':'verkeerszone vliegveld, blijf weg');
  if(has('GLD')||has('CLIMB'))let_('op',has('GLD')?'zweefvliegers':'klimmend paravliegtuig');return R;}
/* 26 dec (Christian: samenhang in de betekenis van de kleuren): wat betekent het hier voor jou? ok = vrij, cl = vragen, op = let op, no = niet doorheen. De routelijn, de balk tijdens het vliegen en de sonde rekenen alle drie hiermee.
   heb = klaring of oproep is al binnen: dan is vragen niet meer nodig. */
export function betekenis(g,o,ac,heb=false){const D=laagDoe({g:g||null,o},ac),k=D.find(q=>q[1]==='Klaring')[0],b=k==='cl'&&heb?'ok':k;return b==='ok'&&D.some(q=>q[1]==='Let op'&&!/zweefvliegers|klimmend|^NOTAM/.test(q[2])/* NOTAM bij de CTR (#188): met een klaring van de toren is dat geregeld */)?'op':b;}
/* #167 (Christian 24 dec: 'dezelfde soort informatie in één stijl'): kop en regels van één gebied; de sonde, de melding tijdens het vliegen en de briefingstop gebruiken alle drie deze functies, dus dezelfde naam, volgorde, kleur en tekst */
export const laagNaam=f=>CTRL.includes(f.layer)?`Klasse ${f.cls} · ${tc(f.name).replace(/\b([a-z])$/,m=>m.toUpperCase())}`:tc(f.name)+(MEM[f.ident]?' (herdenking)':'');
export const rij=([c,k,t,u])=>`<span class="d ${c}${/^aan, als/.test(t)?' nt':''/* geen betekenis, dus zwart: groen is 'vrij' */}" data-k="${k}"><span class="k">${k}</span><span><b>${t}</b>${u||''}</span></span>`,laagRijen=(l,ac)=>laagDoe(l,ac).map(rij).join('');
export const blok=(kleur,pre,hoogte,naam,rijen)=>`<div class="lgn een"><div class="lg" style="border-left-color:${kleur}"><span class="h">${pre?`<span class="km">${pre}</span>${hoogte?' · ':''}`:''}${hoogte}</span><span class="w">${naam}</span>${rijen}</div></div>`;
/* anders = eigen regel voor Klaring (bv. 'geweigerd') */
export function gebiedRijen(f,F,ac){if(!F.includes(f))F=[...F,f];const g=CTRL.includes(f.layer)?f:governing(F)||null;return laagDoe({g,o:F.filter(q=>q===f||['P','RMZ','TMZ'].includes(q.layer))},ac).map(q=>[q[0],q[1],vanWie(g,f,q[1],q[2].replace(tc(f.name)+': ','').replace(/^(herdenking|TRA\w+|TSA\w+): /,'')),q[3]]);}
/* #209 (Christian 30 dec: 'Klaring nodig · Deelen Tower' stond onder Ginkel): hoort de klaring bij de CTR of TMA eromheen en niet bij dit gebied, dan staat erbij van welke */
const vanWie=(g,f,k,t)=>!g||g===f||k!=='Klaring'?t:t==='nodig'?'nodig in '+tc(g.name):t==='VFR mag hier niet'?`geen VFR in ${tc(g.name)} (klasse A)`:t;
/* alleen dit gebied en wat Klaring of Transponder bepaalt; andere gebieden krijgen hun eigen melding of stop */
export function gebiedBlok(f,F,ac,pre='',anders=null){const R=gebiedRijen(f,F,ac);
  return blok(f.color,pre,`${f.loTxt} – ${f.hiTxt}`,laagNaam(f),(anders?[anders,...R.filter(q=>q[1]!=='Klaring')]:R).map(rij).join(''));}
/* melding tijdens het vliegen: blok + (zo nodig) één zin + '▾ meer' + AIP + knop (geen uitleg over ← → en ▶: Christian 28 dec) */
export const GK='<!--gk-->',overKm=d=>`Over ${d.toFixed(1).replace('.',',')} km`;
export function meldBlok(f,kop,o={}){const i=AIPINFO[f.ident],u=o.uitleg??rtAdvice(f);
  return `${GK}${kop.replace('<div class="lgn','<div data-f="'+f.ident+'" class="lgn')}${o.zin?`<p class="rg">${o.zin}</p>`:''}<div class="vt">${!o.geen&&(u||i)?`<details class="mr"><summary aria-label="Meer uitleg"></summary><p class="rtadv">${u||''}</p>${u&&i&&i.freq?'':rtLine(i)}</details>`:''}${o.aip||''}</div>${o.knop?rtButton(f):''}`;}
export const laagH=a=>a===0?'grond':fmtAlt(a).replace(/ \(.*\)/,'');
/* #213 (Christian 30 dec: 'Ehtra14'): codes (alles met een cijfer erin: EHTRA14, EHD41A, LE3, L179), afkortingen en Romeinse cijfers blijven in hoofdletters, zoals in de AIP */
const HOOFD=/\b(?:Tmz|Rmz|Rtmz|Ctr|Tma|Atz|Cta|Tra|Tsa|Rpas|Uas|Nlr|Hns|Awy|Glv|[A-Z][a-z]*\d\w*|I{2,3}|I[vx]|Vi{0,3}|Xi{0,2}|Ii{1,2})\b/g;
export const tc=w=>w.toLowerCase().replace(/(^|[\s/-])([a-z'])/g,(m,a,b)=>a+b.toUpperCase()).replace(HOOFD,m=>m.toUpperCase());
export function rtLine(i){if(!i)return '';return i.freq?`<br>📻 ${unitS(i.unit)} <b>${i.freq}</b>`:i.unit?`<br>📻 Frequentie: ${i.unit}`:'';}// S1: Kleine-Brogel had geen frequentie → toon waar je hem vindt
export const unitS=u=>{const m=u.match(/(Tower|Arrival|Approach|Ground|Radio|MIL Info|Info)/);return m?m[1]:u;};
// Backlog 15 nov: 'schermvlieg-, lier-, ULV-terreinen: nee'. Bron: data/lvnl (tools/fetch_lvnl.py). Kabelhoogte staat niet in de data.
// Terreinen uit AIP ENR 5.5 (tools/build_enr55.py → blok #enr55): scherm/delta (lier), zweefvliegen (lierstart), modelvliegen, ULV.
// Christian 21 nov: hoogte tonen als cilinder (GND–bovengrens, ware straal). Gevaren gaan voor.
export const HGT={hg:{c:0x7a3ea8,icon:'🪁',lbl:'Lier',what:'Lierterrein',kort:'lierkabels, scherm- en deltavliegers',txt:'scherm- en deltavliegers met lierkabels, tot ±1 NM rond het terrein'},
  gld:{c:0x009e73,icon:'🪢',lbl:'Lierstart',what:'Zweefvliegveld',kort:'lierkabel en zweefvliegtuigen',txt:'lierstarts: staalkabel (tot ±1 NM rond het veld) en zweefvliegtuigen'},
  uas:{c:0xff9800,icon:'🛩',lbl:'Modelvliegen',what:'Modelvliegterrein',txt:'modelvliegtuigen en drones'},
  ulm:{c:0xff9800,icon:'🛺',lbl:'ULV',what:'ULV-terrein',kort:'ultralichte vliegtuigen',txt:'ultralichte vliegtuigen starten en landen'},
  gas:{c:0x7a5c2e,icon:'💨',lbl:'Gas afblazen',what:'Gasstation',kort:'gas afblazen: plots zware turbulentie',txt:'als er gas wordt afgeblazen: plots zware turbulentie en een haperende motor; zelden, maar niet te voorspellen'}};/* 25 dec: ENR 5.3 §1.1 'severe turbulence and engine power fluctuations', 'Avoid flying in and in close vicinity' */
/* ENR 5.5 geeft per terrein een eigen activiteitstijd; 22 terreinen wijken af van 'UDP'. Alleen als uitleg: het terrein blijft altijd zichtbaar en heet nooit 'niet actief' */
export const hgPag=h=>h.typ==='gas'?'ENR 5.3':'ENR 5.5',hgUren=h=>h.uren?h.uren+(/\d:\d/.test(h.uren)?' (lokale tijd)':''):'overdag (UDP)',hgWanneer=h=>h.typ==='gas'?'kan altijd, dag en nacht':h.uren?'mogelijk actief: '+hgUren(h):'mogelijk actief tijdens de UDP (daglichtperiode)';
const lier=h=>h.typ==='hg'||h.typ==='gld';
/* raakt een lierkabel je op deze hoogte (ft AMSL)? Rood = in het gebied zelf (Christian 26 dec); tot 500 ft erboven = let op. topA = bovengrens uit de AIP + maaiveld. Zonder hoogte (sonde): ja */
export const inLier=(h,alt=0)=>lier(h)&&!(alt>h.topA),lierTop=h=>Math.ceil(h.topA/50)*50;/* lierkabels = niet doorheen (rood); de rest = let op (oranje) */
export const terreinBlok=(h,pre='',alt=0)=>blok('#'+HGT[h.typ].c.toString(16).padStart(6,'0'),pre,`grond – ${h.top} ft ${h.ref}`,`${HGT[h.typ].what} ${h.nm}`,rij([inLier(h,alt)?'no':'op','Let op',h.nowinch?'zweefvliegtuigen':HGT[h.typ].kort||HGT[h.typ].txt,(h.nowinch?' (geen lierstarts)':'')+(lier(h)&&!inLier(h,alt)?` · tot ${lierTop(h)} ft AMSL, je zit erboven`:'')])+(h.com?rij(['cl','Radio',h.com,' · uitluisteren']):'')+h.shared.map(g=>rij([inLier(g,alt)?'no':'op','Ook hier',`${HGT[g.typ].what} ${g.nm}`,` · tot ${g.top} ft ${g.ref}`])).join(''));
export const obBlok=(o,pre,extra='')=>blok('#ff9800'/* #219: een obstakel is 'let op', dus overal oranje: rand, blokje, volume en routebriefing */,pre,`top ${o.top} ft (AMSL)`,o.nm,rij(['op','Let op','hoog obstakel',extra]));
