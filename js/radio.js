/* Radio (#54): klaring vragen en oproepen in korte rondes, met een goed en een minder goed antwoord (#161, #193).
   maakRadio(app) geeft de functies terug. app = zie 'const APP' in index.html. */
import {proj,insideRing} from 'app/geo';
import {AIPINFO,isInfo,MIL_ATC} from 'app/aip';
import {needsClr,VFR_BAN,rmzLive,CTR_FPL} from 'app/regels';
import {VFR_TA,fmtAlt,unitS} from 'app/gebied';
import {SCHERM,zonderMotor} from 'app/vlucht';

export function maakRadio(app){
// ---------- RT-blok: klaring aanvragen (suggestie Dinant, VCZ; Christian: ATC weigert vaak) ----------
const CALLSIGN='PH-ABC',ACNAME={para:'paraglider',ulv:'microlight',heli:'helicopter',glider:'glider',motor:'Cessna 172',balloon:'balloon'};
function posEN(x,n){let b=null,bd=1e9;for(const c of [...app.CITYXY,...app.TOWNXY]){if(c.nm==='Lommel')continue;const d=Math.hypot(c.x-x,c.n-n);if(d<bd){bd=d;b=c;}}
  if(bd<1.5)return 'overhead '+b.nm;const br=(Math.atan2(x-b.x,n-b.n)*180/Math.PI+360)%360;return Math.max(1,Math.round(bd/1.852))+' NM '+['north','northeast','east','southeast','south','southwest','west','northwest'][Math.round(br/45)%8]+' of '+b.nm;}
// 24 nov (Evoluon-bug): klaring aanvragen moet kunnen zolang je een klaringsgebied nadert of erin zit, niet alleen bij de eerste melding
/* 11 dec (CI, missie Twente 'dismiss'): na een weggetikte RMZ-melding was er geen oproepknop meer → wel voor een actieve RMZ op de koers, net als klaring */const clrBtn=(f,lbl)=>!app.RELAX&&f&&(needsClr(f)||rmzLive(f))&&!VFR_BAN(f)&&!app.cleared(f)&&AIPINFO[f.ident]&&AIPINFO[f.ident].freq?` <button class="nt mini" data-rt="open:${f.ident}" aria-label="${f.layer==='RMZ'?'Oproepen':'Klaring aanvragen'} bij ${unitS(AIPINFO[f.ident].unit)} ${AIPINFO[f.ident].freq}">📻 <span class="vk">${f.layer==='RMZ'?'Oproepen':'<span class="vr">Vraag </span>klaring'}</span>${lbl?' '+lbl:''}</button>`:'';

/* Christian 5 dec ('overprikkeld'): AIP ENR 1.2 §4: zweefvliegtuigen zijn vrijgesteld van de TMZ Schiphol Area → geen melding, tag of squawk voor zweef (sonde en routebriefing noemen de vrijstelling) */
const TMZ_FREE=f=>!!f&&f.layer==='TMZ'&&f.ident==='EHAMTMZ'&&(app.ACTYPE==='glider'||zonderMotor());
/* #93 (testpanel 6 dec): de knoppen aan het eind van een melding in één rij die onderaan de (scrollende) banner blijft staan; de tekst scrollt erachter */
function ntRow(h){let ml='';if(matchMedia('(max-width:380px),(max-height:500px)').matches)h=h.replace(/\s*·\s*<button class="mllink"[^>]*>[^<]*<\/button>/,m=>{ml=m.replace(/^\s*·\s*/,'');return '';});/* smal/liggend: 'overzicht ›' mee in de rij */
  return h.replace(/((?:\s*<button class="nt[^"]*"[^>]*>[^<]*<\/button>)+)\s*$/,(m,b)=>'<span class="ntrow">'+b+(ml?' '+ml:'')+'</span>');}

const rmzOk=(f,set)=>app.cleared(f)||set.some(g=>g!==f&&g.layer==='CTR'&&g.active!==false&&app.cleared(g));// Christian 21 nov: met klaring van de CTR-verkeersleiding (Deelen Tower) heb je al tweezijdig contact; dat dekt de RMZ die over de CTR ligt (vereenvoudigd)
const rzOf=here=>here.find(f=>rmzLive(f)&&!app.INSIDE.includes(f)&&!rmzOk(f,here));
/* alleen meldpunten van het veld dat je oproept: Rotterdam Tower kent WHISKEY van Eindhoven niet */
const RT_VELD={Eindhoven:'EHEH',Schiphol:'EHAM',Beek:'EHBK',Maastricht:'EHBK',Eelde:'EHGG',Lelystad:'EHLE',Rotterdam:'EHRD'};
function posRT(x,n,st='Eindhoven Tower'){const vd=/^De Kooy/.test(st)?'EHKD':RT_VELD[st.split(' ')[0]];let b=null,bd=1e9;for(const k in app.VRP){if(k==='EHEH'||(k.includes(':')?k.slice(0,4):'EHEH')!==vd)continue;const d=Math.hypot(app.VRP[k][0]-x,app.VRP[k][1]-n);if(d<bd){bd=d;b=k;}}// meldpunt van de kaart als het dichtbij is (panel 10, Joris)
  if(b&&bd<1.5)return 'overhead '+b.replace(/^.*:/,'');if(b&&bd<8){const br=(Math.atan2(x-app.VRP[b][0],n-app.VRP[b][1])*180/Math.PI+360)%360;return Math.max(1,Math.round(bd/1.852))+' NM '+['north','northeast','east','southeast','south','southwest','west','northwest'][Math.round(br/45)%8]+' of '+b.replace(/^.*:/,'');}return posEN(x,n);}
const RTOUT=new Map();
const rtBtn=(parts,k)=>`<button class="rt" data-rt="${k}">${parts.map(p=>`<span>${p}</span>`).join('<i>·</i>')}</button>`;
/* ENR 1.7 §1.1: VFR boven 3500 ft = flight level, ook op de radio */const rtLvl=a=>a>VFR_TA?'FL'+String(Math.round(a/100)).padStart(3,'0'):'altitude '+a+' ft';
const RTCLOSE='<button class="nt" data-rt="close" aria-label="Sluiten">✕</button>';
/* #161: AIP ENR 1.2 §3.2.5.3 (oversteken van een CTR): roepnaam en type · vliegregels · vertrek- en bestemmingsveld · positie · 'request crossing' met route en hoogte; 2 minuten vóór de grens.
   De app vliegt van punt naar punt, dus vertrek = het veld dat het dichtst bij het begin van de vlucht ligt en bestemming = het veld bij het laatste doel (nooit een veld in de CTR zelf: dan steek je niet over). Oefengegevens. */
const F_MIL=['EHGR','EHVK','EHDP','EHDL','EHWO','EHLW','EHKD','EHAM'];
function rtField(x,n,f,not){let b=null,bd=1e9;const L=app.ACTYPE==='balloon'?app.CITYXY.filter(c=>c.nm!=='Lommel').map(c=>[c.nm,c.x,c.n]):app.FIELDS.filter(([ic,nm,,,g])=>!F_MIL.includes(ic)&&(app.ACTYPE==='glider'?!!g||ic==='EHTL':!g&&ic!=='EHTL')).map(([,nm,lo,la])=>[nm,...proj(lo,la)]);
  const bs=f.ident.replace(/\d+$/,''),D=app.LAYERS.filter(g=>g.layer==='CTR'&&g.ident.replace(/\d+$/,'')===bs);/* alle delen van deze CTR (Lelystad 1 en 2, Maastricht) */
  for(const [nm,a,c] of L){if(nm===not||D.some(g=>g.rings.some(r=>insideRing([a,c],r))))continue;const d=Math.hypot(a-x,c-n);if(d<bd){bd=d;b=nm;}}return b;}
function rtPlan(f){const s=app.ST0||[app.PLANE.x,app.PLANE.n],P=app.MPT(),g=app.GOAL?app.goalNear(app.GOAL,app.PLANE.x,app.PLANE.n):null,e=app.MISSION&&P[app.MISSION.legs[app.MISSION.legs.length-1]]||g||[app.PLANE.x+40*Math.sin(app.PLANE.hdg*Math.PI/180),app.PLANE.n+40*Math.cos(app.PLANE.hdg*Math.PI/180)],from=rtField(s[0],s[1],f);
  return {from,to:rtField(e[0],e[1],f,from),via:app.GOAL&&app.GOAL.name?app.GOAL.name.replace(/<[^>]+>/g,'').replace(/^de /,''):''};}
/* hoogste hoogte voor VFR in een CTR volgens AD 2: Eelde 'at or below 1500 FT AMSL' (AD 2 EHGG); De Kooy oversteken 'at 1500 FT AMSL' (AD 2 EHKD §4.1) */const RT_MAX={EHGG:1500,EHKD:1500};
/* één ronde van het gesprek: kop met de stand, wat het station net zei, de vraag en twee antwoorden. fout = uitleg bij een verkeerde keuze, in dezelfde ronde */
const rtKop=()=>`📻 <b>${app.RT.st} ${app.RT.kop}</b> · ${app.RT.n+1}/${app.RT.N}<br>`;
function rtRonde(fout=''){const r=app.RT.R[app.RT.n],i1=isInfo(app.RT.st);app.NOTICE=rtKop()+(fout?`❌ ${fout}`:(app.RT.n===1?`<i>"${CALLSIGN}, ${app.RT.st}"</i><br>`:'')+r.t)+r.k.map((q,j)=>rtBtn(q[0],'pick:'+j)).join('')+(app.RT.n||fout?'':`<small class="rtnote">${i1?'Positie meteen: AIP ENR 1.2. ':''}${app.RT.note}</small>`)+RTCLOSE;app.hudTick();}
/* #193 (Christian 29 dec, uit de RT-cursus): eerst station + volledige roepnaam, het station antwoordt met beide roepnamen, dan pas het hele bericht. Bij Dutch MIL Info hoort je positie al in de eerste oproep (AIP ENR 1.2 §8.3) */
function rtClick(k){app.dpUnit(app.PLANE.x,app.PLANE.n);const [act,arg]=k.split(':');
  if(act==='close'){app.RT=null;app.NOTICE='';app.hudTick();return;}
  /* tijd verspringt terwijl je belt: klasse D wordt E (22:00, SUP 03/2022), de toren sluit of een andere eenheid neemt het over */
  const gone=f=>f.active===false?`${app.short(f)} is nu dicht.${f.viaRmz?` Er geldt een RMZ: roep ${f.viaRmz.unit} ${f.viaRmz.freq} op.`:''}`:f.layer!=='RMZ'&&!needsClr(f)?`${app.short(f)} is nu klasse ${f.cls}: geen klaring nodig.`:'',say0=s=>{app.NOTICE=`🕐 ${s}`;app.RT=null;app.hudTick();};
  if(act!=='open'&&app.RT){const s=gone(app.RT.f)||(((AIPINFO[app.RT.f.ident]||{}).unit||'Tower').replace(/\s*\(.*$/,'')!==app.RT.st?`Voor ${app.short(app.RT.f)} roep je nu een andere eenheid op: ${AIPINFO[app.RT.f.ident].unit} ${AIPINFO[app.RT.f.ident].freq}.`:'');if(s){say0(s);return;}}
  if(act==='open'){const f=app.LAYERS.find(g=>g.ident===arg);if(!f||VFR_BAN(f))return;const g0=gone(f);if(g0){if(app.NOTICE)say0(g0);return;}const i=AIPINFO[f.ident]||{},st=(i.unit||'Tower').replace(/\s*\(.*$/,''),isR=f.layer==='RMZ';
    const alt=Math.round(app.PLANE.alt/100)*100,where=posRT(app.PLANE.x,app.PLANE.n,st),req=isR?'entering radio mandatory zone':f.layer==='CTR'?(app.MISSION&&app.MISSION.land&&(app.MISSION.les||'').replace(/\d+$/,'')===f.ident.replace(/\d+$/,'')?'request to enter control zone for landing':'request crossing control zone'):'request crossing controlled airspace';
    /* Christian 29 dec: 'een hele muur tekst ineens' → korte rondes: contact, je bericht (oversteken: twee delen, ENR 1.2 §3.2.5.3), klaring teruglezen. Per ronde één keuze uit twee */
    const X=req==='request crossing control zone',pl=X?rtPlan(f):null,pos=isInfo(st)?[where]:[],ac=ACNAME[SCHERM||app.ACTYPE],
      R=[{t:'Eerste oproep:',k:[[[st,CALLSIGN,...pos],1],[[CALLSIGN,st,...pos],0]],f:'Eerst wie je roept (het station), dan wie je bent.',m:'eerst het station, dan je roepnaam'}];
    if(X)R.push({t:'Geef je bericht:',k:[[[CALLSIGN,ac,'VFR',`from ${pl.from} to ${pl.to}`],1],[[CALLSIGN,ac],0]],f:'Noem ook je vliegregels (VFR), vertrek en bestemming.',m:'oproep zonder vertrek en bestemming'},
      {t:'Geef je verzoek:',k:[[[where,req+(pl.via?' via '+pl.via:' direct'),rtLvl(alt),CALLSIGN],1],[[where,req,CALLSIGN],0]]/* loopt het gesprek eenmaal, dan komt de roepnaam achteraan (RT-lesblad van Christian, 30 dec; de AIP zegt er niets over) */,f:'Noem ook je route en je hoogte: dan weet de verkeersleider waar je heen gaat.',m:'oproep zonder route en hoogte'});
    else if(pos.length){const q=rtPlan(f);/* Dutch MIL Info = vluchtinformatie: ook vertrek en bestemming, geen ETA (Christian 30 dec). Positie zat al in de eerste oproep (ENR 1.2 §8.3) */R.push({t:'Geef je bericht:',k:[[[CALLSIGN,ac,'VFR',`from ${q.from} to ${q.to}`,rtLvl(alt),req],1],[[CALLSIGN,ac,req],0]],f:'Noem ook je vliegregels (VFR), vertrek, bestemming en hoogte.',m:'oproep zonder vertrek, bestemming en hoogte'});}
    else R.push({t:'Geef je bericht:',k:[[[CALLSIGN,'VFR '+ac,where],1],[[CALLSIGN,'VFR '+ac],0]],f:'Noem ook je positie: dan weet het station waar het je zoekt.',m:'oproep zonder positie'},
      {t:isR?'Meld wat je gaat doen:':'Geef je verzoek:',k:[[[rtLvl(alt),req],1],[[req],0]],f:'Noem ook je hoogte.',m:'oproep zonder hoogte'});
    for(const r of R)if(Math.random()<.5)r.k.reverse();
    app.RT={f,st,alt,R,n:0,X,N:R.length+(isR?0:1),kop:i.freq||'',note:(X?'Roep minstens 2 minuten vóór de grens op (AIP ENR 1.2). ':req.endsWith('landing')?'Noem in het echt ook de ATIS-letter, je route en wat je wilt (full stop'+(/^EHLE/.test(f.ident)?', AD 2 EHLE':'')+'). ':'')+(f.layer==='CTR'&&!f.viaRmz&&CTR_FPL.some(q=>f.ident.startsWith(q))?'Vliegplan verplicht. ':'')};rtRonde();return;}
  if(act==='pick'&&app.RT){const r=app.RT.R[app.RT.n],o=r&&r.k[+arg];if(!o)return;
    if(!o[1]){if(app.MISSION)app.MRT.push(r.m);rtRonde(r.f);return;}
    if(++app.RT.n<app.RT.R.length){rtRonde();return;}
    const f=app.RT.f;if(f.layer==='RMZ'){app.CLR.add(f.ident);app.WARNED.add(f.ident);app.NOTICE=`📻 <i>"${CALLSIGN}, ${app.RT.st}, roger"</i><br>✅ Opgeroepen. Blijf uitluisteren op <b>${(AIPINFO[f.ident]||{}).freq||''}</b> zolang je in ${app.short(f)} bent.<br><small>(vereenvoudigd)</small>`;app.RT=null;app.hudTick();return;}
    {const c=RTOUT.get(f.ident);if(!c||performance.now()-c.t>45000)RTOUT.set(f.ident,{t:performance.now(),o:(c&&c.o!=='yes')||Math.random()<.65?'yes':['traffic','expect entry in 10 minutes','runway change in progress'][Math.floor(Math.random()*3)]});}const out=app.MISSION&&app.MISSION.zelf&&f.ident===app.MISSION.les?'traffic'/* 24 dec: 4 van 4 spelers vroegen klaring en misten de les (eronder door). De verkeersleiding zegt hier dus nee; dat gebeurt in het echt ook */:RTOUT.get(f.ident).o;// zelfde antwoord bij direct opnieuw vragen; na ~45 s mag je het opnieuw proberen
    const area=f.layer==='CTR'?'control zone':'controlled airspace',info=isInfo(app.RT.st),who=info?`Antwoord van de <b>${MIL_ATC}</b>, niet van Info:<br>`:'',say=app.RT.say=info?CALLSIGN:CALLSIGN+', '+app.RT.st;
    if(out==='yes'){if(RT_MAX[f.ident])app.RT.alt=Math.min(app.RT.alt,RT_MAX[f.ident]);/* #193: op een hoogte hoort de QNH erbij, op een flight level niet. Hoogte en hoogtemeterinstelling lees je altijd terug (SERA.8015 e.1.iii). Oefenwaarde 1013: de app rekent overal met standaarddruk */const qnh=app.RT.alt>VFR_TA?[]:['QNH 1013'],mnt=`maintain ${rtLvl(app.RT.alt)}`;app.RT.clr=[`cleared to enter ${area}`,mnt,...qnh].join(', ');
      const rb=[[[`Cleared to enter ${area}`,mnt,...qnh,CALLSIGN],1],[['Roger',CALLSIGN],'roger'],qnh.length&&Math.random()<.5?[[`Cleared to enter ${area}`,mnt,CALLSIGN],'qnh']:[[`Cleared to enter ${area}`,...qnh,CALLSIGN],'alt']].sort(()=>Math.random()-.5);app.RT.rb=rb;
      app.NOTICE=rtKop()+`${who}<i>"${say}, ${app.RT.clr}"</i><br>Lees de klaring terug:`+rb.map((o,j)=>rtBtn(o[0],'rb:'+j)).join('')+RTCLOSE;}
    else{app.NOTICE=`🚫 📻 ${who}<i>"${say}, remain outside ${area}, ${out}"</i><br>${app.MISSION&&app.MISSION.zelf&&f.ident===app.MISSION.les?`Geweigerd. In deze missie krijg je geen klaring: daal op tijd onder ${f.loTxt}.`:`Geweigerd. Dat gebeurt: ${app.ACTYPE==='balloon'?`kies een hoogte waarop de wind je erlangs zet${f.lo>0?' of blijf eronder':''}, of vraag het`:`vlieg eromheen${f.lo>0?' of eronder':''}, of cirkel erbuiten en vraag het`} over een minuut opnieuw (📻 Klaring in de balk).`}<br><small>(vereenvoudigd)</small>`+RTCLOSE;app.RT=null;app.REFUSED.add(f.ident);app.REFW.delete(f.ident);}
    app.hudTick();return;}
  if(act==='rb'&&app.RT){const o=app.RT.rb[+arg];
    if(o[1]!==1){if(app.MISSION)app.MRT.push(o[1]==='roger'?'"roger" in plaats van readback':o[1]==='qnh'?'readback zonder QNH':'readback zonder hoogte');app.NOTICE=`❌ ${o[1]==='roger'?'"Roger" is niet genoeg: een klaring lees je terug.':o[1]==='qnh'?'Ook de QNH lees je terug: daarmee stel je je hoogtemeter in.':'Ook de hoogte hoort in je readback.'}<br><i>"${app.RT.say}, ${app.RT.clr}"</i>`+app.RT.rb.map((q,j)=>rtBtn(q[0],'rb:'+j)).join('')+RTCLOSE;app.hudTick();return;}
    app.CLR.add(app.RT.f.ident);app.CLRF[app.RT.f.ident]=(AIPINFO[app.RT.f.ident]||{}).freq;app.WARNED.add(app.RT.f.ident);app.NOTICE=`✅ Klaring voor <b>${app.short(app.RT.f)}</b>. Blijf op ${fmtAlt(app.RT.alt)}: hoger of lager kan ander luchtruim zijn.<br><small>(vereenvoudigd)</small>`;app.RT=null;app.hudTick();}}
return {clrBtn,TMZ_FREE,ntRow,rmzOk,rzOf,posRT,RTOUT,F_MIL,rtPlan,rtClick};}
