/* Eén beeldtaal voor een gebied (#167, #54): kop, rijen, lagen en de melding met 'Wat doe je?'. Geeft HTML-tekst terug; wat van de app afhangt (plek, hoogte, toestel, AIP-link) komt binnen als argument. Sonde, melding en briefing gebruiken dezelfde functies. */
import {AIPINFO,isInfo} from 'app/aip';
import {MEM,memTxt,isMil,viaNotam,CTRL,governing,needsClr,applies,effLo,rtAdvice,R_AIP,rNu,VFR_BAN,rmzLive} from 'app/regels';

/* #47 (5 dec, AIP ENR 1.7 §1.1/§3.2/§3.4, AIRAC 12-2026): transitiehoogte VFR = 3500 ft in de hele Amsterdam FIR (IFR 3000 ft; was hier 3000). Boven 3500 ft kruist VFR op een FL bij de magnetische koers:
   000–179° FL055, 075, 095 …; 180–359° FL045, 065, 085 … (FL035 ligt onder de TL, die ≥ 4000 ft is). Vereenvoudigd: ware koers (variatie ±2°) en hoogte = FL (QNH 1013). */
export const VFR_TA=3500;
export function vfrLvl(alt,hdg){if(alt<=VFR_TA+100)return '';const b=hdg%360<180?5500:4500,f=x=>String(x/100).padStart(3,'0');if(alt<b-150)return 'FL'+f(b);
  const lo=b+Math.floor((alt-b)/2000)*2000;return alt-lo<=150||lo+2000-alt<=150?'':'FL'+f(lo)+'/'+f(lo+2000);}
export const fmtAlt=a=>{a=Math.floor(a/50)*50;return a>VFR_TA?'FL'+String(Math.floor(a/100)).padStart(3,'0')+' ('+a+' ft)':a+' ft';};
export function waarschuwing(f,erboven){const i=AIPINFO[f.ident]||{};
  return {P:`<b>verboden gebied</b>: hier nooit in. Vlieg eromheen${f.layer==='P'&&erboven(f)?', of ruim boven '+f.hiTxt:''}`,R:R_AIP[f.ident]==='s'?(rNu(f.ident)?'tijdelijk dronegebied, <b>nu actief</b>: verboden tot 500 ft boven de grond (AIP SUP 28/2026)':'tijdelijk dronegebied tot 500 ft boven de grond, ma–do verboden (AIP SUP 28/2026): check de NOTAMs'):R_AIP[f.ident]==='h'?'beperkt gebied, <b>altijd verboden</b> (H24)':rNu(f.ident)?'beperkt gebied, volgens de AIP <b>nu actief</b>: verboden zonder toestemming van '+(/[A-Z]/.test(R_AIP[f.ident])?'de militaire verkeersleiding':'MILATCC Schiphol'):rNu(f.ident)===false?'beperkt gebied, nu buiten de vaste tijden, maar kan via '+(/[A-Z]/.test(R_AIP[f.ident])?'AUP/UUP of ':'')+'NOTAM actief zijn: check dat':'beperkt gebied, wordt via NOTAM actief: check de NOTAMs',PJA:i.warn?i.warn.replace(/^Paradropzone/,'<b>Paradropzone</b>'):'<b>parachutisten</b> tot '+f.hiTxt+' · operator: zie AIP ENR 5.5',UAS:'<b>dronegebied</b> tot 600 ft, actief via NOTAM',TRA:'militair, kan actief zijn: check '+(viaNotam(f)?'de NOTAMs':'AUP/UUP en NOTAMs'),TSA:MEM[f.ident]?memTxt(f.ident).replace(/^./,c=>c.toLowerCase()):(isMil(f)?'militair':'drones')+', kan via NOTAM actief zijn: check de NOTAMs'}[f.layer]||f.layer;}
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
  const rz=has('RMZ')&&rmzLive(has('RMZ'))&&!(g&&g.layer==='CTR')?has('RMZ'):null,tz=o.find(f=>f.ident==='EHAMTMZ')||has('TMZ'),zee=o.some(f=>f.ident==='EHAARTMZ')/* twee TMZ's over elkaar: niet de eerste de beste */,let_=(c,t)=>R.push([c,'Let op',t,'']),M=o.filter(f=>f.layer==='TRA'||f.layer==='TSA'||R_AIP[f.ident]),nooit=M.find(f=>MEM[f.ident]||R_AIP[f.ident]==='s'),nu=M.some(f=>rNu(f.ident)||(NTS(f)||{}).nu),rzt=rz?` · RMZ: ook eerst oproepen${fr(rz)}`:'';
  if(has('P')||M.some(f=>R_AIP[f.ident]==='h'))R.push(['no','Klaring','verboden gebied','']);else if(g&&g.cls==='A')R.push(['no','Klaring','VFR mag hier niet','']);else if(nu)R.push(['no','Klaring',nooit?'nu verboden':'nu alleen met militaire toestemming',needsClr(g)?` · én klaring${fr(g).replace(' · ',' van ')}`:rzt]);else if(needsClr(g))R.push(['cl','Klaring','nodig',fr(g)]);else if(M.length)R.push(nooit?['no','Klaring','niet mogelijk als het actief is',rzt]:['op','Klaring','militaire toestemming als het actief is'/* 26 dec: één regel, anders past 'Wat doe je?' bij bredere letters niet in de briefingkaart; van wie staat in de uitleg */,rzt]);else if(rz)R.push(['cl','Klaring','niet nodig, wel eerst oproepen',fr(rz)]);else if(zee)R.push(['cl','Klaring','niet nodig, wel radio en vliegplan',' · Amsterdam Information, frequentie per sector (ENR 2.2)']);/* 24 dec (2 instructeurs): 'niet nodig' stond naast 'verboden als het actief is'. ENR 5.1/5.2: 'Prohibited when activated, unless permission' */else R.push(['ok','Klaring','niet nodig','']);
  /* ENR 2.2 (TMZ), AD 2 EHEH 2.22 (CTR Eindhoven) = verplicht; ENR 1.6 §2.1: heb je er een, dan staat hij altijd aan, ook waar hij niet verplicht is */
  /* AD 2 EHAM 2.22 §4.2.1: 'VFR flights without a mode S transponder will not be admitted to the Schiphol CTR' */const zv=tz&&tz.ident==='EHAMTMZ',cx=g&&(g.ident==='EHEH'||g.ident==='EHAM');
  R.push(zv&&ac==='glider'&&!cx?['ok','Transponder','niet verplicht voor zweef, wel aan als je er een hebt','']:tz||cx?['cl','Transponder','verplicht',zv?` · 7020, luister 124.300${ac?'':' (zweef vrijgesteld)'}`:'']:['ok','Transponder','aan, als je er een hebt','']);
  /* staat 'verboden als het actief is' al bij Klaring, dan hier alleen de status */const kort=R.some(q=>/^militaire toestemming|^nu alleen met|^niet mogelijk als/.test(q[2])),st=(f,nm)=>{const z=NTS(f);return z?`${nm}: ${kort||z.nu?'':'verboden als het actief is, '}${z.t}`:`${nm}: verboden als het actief is, check NOTAM`;},stk=f=>(NTS(f)||{}).nu?'no':'op';
  for(const f of o)if(f.layer==='R'||f.layer==='D')let_(R_AIP[f.ident]==='h'||rNu(f.ident)?'no':stk(f)/* rood = nu verboden; oranje = als het actief is (26 dec) */,R_AIP[f.ident]==='h'||rNu(f.ident)?`${tc(f.name)}: ${R_AIP[f.ident]==='h'?'altijd verboden':'nu verboden'}`:st(f,tc(f.name)));
  {const m=o.filter(f=>f.layer==='TRA'||f.layer==='TSA'),nm=f=>MEM[f.ident]?'herdenking':f.ident.replace(/^EH/,''),g=new Map();/* zelfde status = één regel */for(const f of m){const k=stk(f)+st(f,'§');g.set(k,(g.get(k)||[]).concat(nm(f)));}for(const [k,n] of g)let_(k.slice(0,2),k.slice(2).replace('§',n.join(', ')));}
  if(has('PJA'))let_('op','parachutisten, mogelijk actief');if(has('UAS'))let_('op','drones, als het actief is');if(has('ATZ'))let_('op',/^EHBDATZ/.test(has('ATZ').ident)?'alleen van en naar Budel':'verkeerszone vliegveld, blijf weg');
  if(has('GLD')||has('CLIMB'))let_('op',has('GLD')?'zweefvliegers':'klimmend paravliegtuig');return R;}
/* 26 dec (Christian: samenhang in de betekenis van de kleuren): wat betekent het hier voor jou? ok = vrij, cl = vragen, op = let op, no = niet doorheen. De routelijn, de balk tijdens het vliegen en de sonde rekenen alle drie hiermee.
   heb = klaring of oproep is al binnen: dan is vragen niet meer nodig. */
export function betekenis(g,o,ac,heb=false){const D=laagDoe({g:g||null,o},ac),k=D.find(q=>q[1]==='Klaring')[0],b=k==='cl'&&heb?'ok':k;return b==='ok'&&D.some(q=>q[1]==='Let op'&&!/zweefvliegers|klimmend/.test(q[2]))?'op':b;}
/* #167 (Christian 24 dec: 'dezelfde soort informatie in één stijl'): kop en regels van één gebied; de sonde, de melding tijdens het vliegen en de briefingstop gebruiken alle drie deze functies, dus dezelfde naam, volgorde, kleur en tekst */
export const laagNaam=f=>CTRL.includes(f.layer)?`Klasse ${f.cls} · ${tc(f.name).replace(/\b([a-z])$/,m=>m.toUpperCase())}`:tc(f.name);
export const rij=([c,k,t,u])=>`<span class="d ${c}" data-k="${k}"><span class="k">${k}</span><span><b>${t}</b>${u||''}</span></span>`,laagRijen=(l,ac)=>laagDoe(l,ac).map(rij).join('');
export const blok=(kleur,pre,hoogte,naam,rijen)=>`<div class="lgn een"><div class="lg" style="border-left-color:${kleur}"><span class="h">${pre?`<span class="km">${pre}</span>${hoogte?' · ':''}`:''}${hoogte}</span><span class="w">${naam}</span>${rijen}</div></div>`;
/* anders = eigen regel voor Klaring (bv. 'geweigerd') */
export function gebiedBlok(f,F,ac,pre='',anders=null){if(!F.includes(f))F=[...F,f];const g=CTRL.includes(f.layer)?f:governing(F)||null,R=laagDoe({g,o:F.filter(q=>q===f||['P','RMZ','TMZ'].includes(q.layer))},ac).map(q=>[q[0],q[1],q[2].replace(tc(f.name)+': ',''),q[3]]);/* alleen dit gebied en wat Klaring of Transponder bepaalt; andere gebieden krijgen hun eigen melding of stop */
  return blok(f.color,pre,`${f.loTxt} – ${f.hiTxt}`,laagNaam(f),(anders?[anders,...R.filter(q=>q[1]!=='Klaring')]:R).map(rij).join(''));}
/* melding tijdens het vliegen: blok + (zo nodig) één zin + 'Wat doe je?' + verder/AIP + knop */
export const GK='<!--gk-->',overKm=d=>`Over ${d.toFixed(1).replace('.',',')} km`;
export function meldBlok(f,kop,o={}){const i=AIPINFO[f.ident],u=o.uitleg??rtAdvice(f);
  return `${GK}${kop}${o.zin?`<p class="rg">${o.zin}</p>`:''}<div class="vt">${u||i?`<details><summary>Wat doe je?</summary><p class="rtadv">${u||''}</p>${u&&i&&i.freq?'':rtLine(i)}</details>`:''}<small>${o.verder||'▶ = verder'}${o.aip||''}</small></div>${o.knop?rtButton(f):''}`;}
export const laagH=a=>a===0?'grond':fmtAlt(a).replace(/ \(.*\)/,'');
export const tc=w=>w.toLowerCase().replace(/(^|[\s/-])([a-z'])/g,(m,a,b)=>a+b.toUpperCase()).replace(/\b(Tmz|Rmz|Ctr|Tma|Atz|Cta|Tra|Tsa)\b/g,m=>m.toUpperCase());
export function rtLine(i){if(!i)return '';return i.freq?`<br>📻 ${unitS(i.unit)} <b>${i.freq}</b>`:i.unit?`<br>📻 Frequentie: ${i.unit}`:'';}// S1: Kleine-Brogel had geen frequentie → toon waar je hem vindt
export const unitS=u=>{const m=u.match(/(Tower|Arrival|Approach|Ground|Radio|MIL Info|Info)/);return m?m[1]:u;};
// Backlog 15 nov: 'schermvlieg-, lier-, ULV-terreinen: nee'. Bron: data/lvnl (tools/fetch_lvnl.py). Kabelhoogte staat niet in de data.
// Terreinen uit AIP ENR 5.5 (tools/build_enr55.py → blok #enr55): scherm/delta (lier), zweefvliegen (lierstart), modelvliegen, ULV.
// Christian 21 nov: hoogte tonen als cilinder (GND–bovengrens, ware straal). Gevaren gaan voor.
export const HGT={hg:{c:0x7a3ea8,icon:'🪁',lbl:'Lier',what:'Lierterrein',txt:'scherm- en deltavliegers met lierkabels, tot ±1 NM rond het terrein'},
  gld:{c:0x009e73,icon:'🪢',lbl:'Lierstart',what:'Zweefvliegveld',txt:'lierstarts: staalkabel (tot ±1 NM rond het veld) en zweefvliegtuigen'},
  uas:{c:0xd55e00,icon:'🛩',lbl:'Modelvliegen',what:'Modelvliegterrein',txt:'modelvliegtuigen en drones'},
  ulm:{c:0xe69f00,icon:'🛺',lbl:'ULV',what:'ULV-terrein',txt:'ultralichte vliegtuigen starten en landen'},
  gas:{c:0x7a5c2e,icon:'💨',lbl:'Gas afblazen',what:'Gasstation',txt:'als er gas wordt afgeblazen: plots zware turbulentie en een haperende motor; zelden, maar niet te voorspellen'}};/* 25 dec: ENR 5.3 §1.1 'severe turbulence and engine power fluctuations', 'Avoid flying in and in close vicinity' */
export const hgPag=h=>h.typ==='gas'?'ENR 5.3':'ENR 5.5',hgWanneer=h=>h.typ==='gas'?'kan altijd, dag en nacht':'mogelijk actief tijdens de UDP (daglichtperiode)';
const lier=h=>h.typ==='hg'||h.typ==='gld';
/* raakt een lierkabel je op deze hoogte (ft AMSL)? 200 ft marge, net als de planner (#148). topA = bovengrens uit de AIP + maaiveld. Zonder hoogte (sonde): ja */
export const inLier=(h,alt=0)=>lier(h)&&!(alt>h.topA+200),lierTop=h=>Math.ceil(h.topA/50)*50;/* lierkabels = niet doorheen (rood); de rest = let op (oranje) */
export const terreinBlok=(h,pre='',alt=0)=>blok('#'+HGT[h.typ].c.toString(16).padStart(6,'0'),pre,`grond – ${h.top} ft ${h.ref}`,`${HGT[h.typ].what} ${h.nm}`,rij([inLier(h,alt)?'no':'op','Let op',HGT[h.typ].txt,(h.nowinch?' (geen lierstarts)':'')+(lier(h)&&!inLier(h,alt)?` · tot ${lierTop(h)} ft AMSL, je zit erboven`:'')])+(h.com?rij(['cl','Radio',h.com,' · uitluisteren']):'')+h.shared.map(g=>rij([inLier(g,alt)?'no':'op','Ook hier',`${HGT[g.typ].what} ${g.nm}`,` · ${HGT[g.typ].txt}, tot ${g.top} ft ${g.ref}`])).join(''));
export const obBlok=(o,pre,extra='')=>blok('#a3271c',pre,`top ${o.top} ft (AMSL)`,o.nm,rij(['op','Let op','hoog obstakel',extra]));
