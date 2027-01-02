/* De sonde (#54): tik een punt aan en zie wat erboven hangt. gebied() en gebiedMeld() maken het blok voor sonde, briefing, quiz en vliegmelding.
   maakSonde(app) hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {EXCL,AIPINFO} from 'app/aip';
import {fmtAlt,laagKl,lagenVan,laagNaam,laagRijen,gebiedBlok,meldBlok,laagH,terreinBlok,obBlok,HGT} from 'app/gebied';
import {LON0,LAT0,KX,KY,gx0,gn0,gx1,gn1} from 'app/geo';
import {ico,lijn} from 'app/iconen';
import {LSM} from 'app/leslink';
import {ntVerboden} from 'app/notam';
import {MEM,loOp,hiOp,memTxt,isMil,viaNotam,typeKey,governing,needsClr,exOn,applies,effLo,rtAdvice,R_AIP,R_WHEN,rNu,rTxt,tmzTxt} from 'app/regels';

export function maakSonde(app){
const {TYPE_TXT,camera,update,$,oneMenu,ray,pickHits,infoBelowHeader,winchNote,kolom,inNL,PLANE,PROBE,aupTxt,notamFor,notamHere,whereText,dpUnit,hudTick,obNear,hgNear}=app;
// ---------- sonde ----------
function probeAt(e){const v=new THREE.Vector2(e.clientX/innerWidth*2-1,-(e.clientY/innerHeight)*2+1);ray.setFromCamera(v,camera);
  const o=ray.ray.origin,d=ray.ray.direction,t=Math.abs(d.y)<1e-6?-1:-o.y/d.y;
  let x=o.x+d.x*t,n=-(o.z+d.z*t);
  /* #61 (Christian 3 dec): sonde = waar je op de grond klikt. Eerder gold de eerste geraakte volumewand/bovenvlak (25 nov), schuin bekeken tot 8 km verderop.
     Alleen een ENR 5.5-terrein (klein, eigen cilinder) gaat nog voor; wijst de klik boven de horizon, dan het geraakte volume. */
  {const ph=app.XS.pick?[]:pickHits(),hg=ph.find(q=>q.object.userData.h);if(hg&&(t<0||hg.distance<t*Math.hypot(d.x,d.y,d.z))){x=hg.object.userData.h.x;n=hg.object.userData.h.n;}
   else if(t<0){if(!ph[0])return;x=ph[0].point.x;n=-ph[0].point.z;}}if(x<gx0||x>gx1||n<gn0||n>gn1)return;
  if(app.XS.pick){app.XS.pick=false;$('xsHint').style.display='none';app.XS.b=[x,n];app.showXS();return;}
  if(app.RB.pick){app.rbAdd(x,n);return;}/* #61 routebriefing: punten aantikken */
  if(app.RB.open)return;/* #130: tik op de kaart tijdens de briefing/het meevliegen sluit de route niet (sluiten = ✕ of Esc) */
  if(LSM){app.lmAdd(x,n);return;}/* les-link deel 2: plekken voor de les aantikken */
  PROBE.user=true;PROBE.x=x;PROBE.n=n;PROBE.name=whereText(x,n);hudTick();showProbe();}
// exacte regel: tot welke hoogte zonder klaring, plus voorwaarden
// eerste hoogte (vanaf de grond) waar je niet zonder klaring in mag: P, R of klasse A–D; ook de quiz (#29) rekent hiermee
function freeStop(col){for(let a=0;a<app.CAP;a+=50){const at=applies(col,a);const g=governing(at);
    if(at.some(f=>f.layer==='P'))return {a,why:'verboden gebied ('+at.find(f=>f.layer==='P').name+')'};
    if(at.some(f=>f.layer==='R'))return {a,r:at.find(f=>f.layer==='R'),why:'beperkt gebied ('+at.find(f=>f.layer==='R').name+')'};
    if(needsClr(g))return {a,why:`${g.name}, klasse ${g.cls}`};}return null;}
/* 24 dec: hier is geen klaring voor nodig, maar 'vrij' is het ook niet. ATZ Budel: 'only for flights to and from Budel AD and circuit flights' (ENR 2.2); D-gebieden: 'Prohibited when activated' (ENR 5.1) */
const nietVrij=f=>/^EHBDATZ/.test(f.ident)||(f.layer==='D'&&!!R_AIP[f.ident]);
/* #210 (Christian 30 dec, Klundert: groen 'Vrij tot FL055' terwijl NOTAM Z0224/26 gold): een NOTAM die nu geldt staat vooraan in de kop, met hoogte, en dan is hij niet groen. Verboden (ntVerboden) telt als grens, net als een P-gebied. De quiz geeft [] mee: die gaat over het luchtruim uit de AIP. */
function freeLine(col,x,n,NT0){const quiz=!!NT0,NT=NT0||app.ntHier(x,n);
  if(!inNL(x,n))return {cls:'warn',txt:'Buiten Nederland: de luchtruimdata in dit prototype is hier onvolledig. Geen uitspraak mogelijk.'};
  let stop=freeStop(col);const zw=NT.filter(ntVerboden).sort((a,b)=>a.loFt-b.loFt)[0];if(zw&&zw.loFt<(stop?stop.a:app.CAP)||zw&&zw.loFt<=0)stop={a:Math.max(0,zw.loFt),nt:zw};
  const cond=[];const firstAt=l=>{const f=col.filter(f=>f.layer===l&&effLo(f,col)!==null&&effLo(f,col)<(stop?stop.a:app.CAP)).sort((p,q)=>effLo(p,col)-effLo(q,col))[0];return f?{...f,loTxt:effLo(f,col)<=0?'de grond':fmtAlt(effLo(f,col))}:null;};
  const tmz=firstAt('TMZ'),rmz=firstAt('RMZ'),mil=col.filter(f=>['TRA','TSA'].includes(f.layer)&&f.lo<(stop?stop.a:app.CAP));
  if(rmz)cond.push(`📻 RMZ vanaf ${rmz.loTxt}`);
  if(tmz)cond.push(`📡 TMZ vanaf ${tmz.loTxt}`);
  for(const m of mil)cond.push(`${m.loTxt}–${m.hiTxt}: ${isMil(m)?'militair gebied':MEM[m.ident]?'herdenkingsgebied':'dronegebied'} ${m.name}, verboden als het actief is (check NOTAM)`);
  {const lim=stop?stop.a:app.CAP,b=col.find(f=>/^EHBDATZ/.test(f.ident)&&f.lo<lim);if(b)cond.push(`ATZ Budel tot ${b.hiTxt}: alleen van en naar Budel`);
   for(const d of col.filter(f=>f.layer==='D'&&R_AIP[f.ident]&&f.lo<lim))cond.push(`${d.loTxt}–${d.hiTxt}: gevaarlijk gebied ${d.name}, verboden als het actief is (check NOTAM)`);}
  const bij=NT.filter(m=>m!==(stop&&stop.nt)&&m.loFt<(stop&&stop.a>0?stop.a:app.CAP)).sort((a,b)=>a.loFt-b.loFt);cond.unshift(...bij.map(m=>'⚠ '+app.ntKop(m)));
  /* #215 (panel 1 jan, alle vier: '✓ Vrij tot 3500 ft' zonder NOTAMs is het echte risico): ontbreken de NOTAMs, of zijn ze oud, dan geen ✓ en geen groen. Een missie vliegt op een vaste dag, de quiz gaat over de AIP: daar niet */
  const leeg=!quiz&&!app.MIS_T0&&(app.NOTAM.on?['fout','oud'].includes(app.NOTAM.st):app.ntMist());if(leeg)cond.unshift("⚠ NOTAM's ontbreken");
  /* 2 jan (rondgang): '✓ Vrij tot FL065 · 1200–2500 ft militair gebied, verboden als het actief is' sprak zichzelf tegen (ook grens 1: nooit 'vrij' over zo'n gebied). Ligt er zo'n gebied onder, dan alleen wat we zeker weten: geen klaring */
  const kan=mil.some(m=>!MEM[m.ident])||col.some(f=>f.layer==='D'&&R_AIP[f.ident]&&f.lo<(stop?stop.a:app.CAP)),vr=kan?'Geen klaring nodig tot':`${bij.length||leeg||stop&&stop.nt?'':'✓ '}Vrij tot`;
  let txt,cls;
  if(stop&&stop.a===0&&stop.nt){txt=`<b>Verboden vanaf de grond</b> — ${app.ntKop(stop.nt)}.`;cls='bad';}
  else if(stop&&stop.a===0&&stop.r){const nu=rNu(stop.r.ident);txt=`<b>Beperkt gebied vanaf de grond</b> — ${stop.r.name}: ${R_AIP[stop.r.ident]==='h'?'altijd verboden':nu?'nu verboden':'verboden als het actief is'}, tot ${stop.r.hiTxt}.`;cls=nu?'bad':'warn';}
  else if(stop&&stop.a===0){txt=`<b>Klaring nodig vanaf de grond</b> — ${stop.why}.`;cls=stop.why.startsWith('verboden')?'bad':'clr';if(stop.why.startsWith('verboden'))txt=`<b>Verboden vanaf de grond</b> — ${stop.why}.`;}
  else if(stop){if(stop.nt)cond.unshift('⛔ '+app.ntKop(stop.nt)+', verboden');txt=`${vr} <b>${fmtAlt(stop.a)}</b>`;cls=cond.length?'warn':'ok';}
  else{txt=`${vr} ≥ <b>${fmtAlt(app.CAP)}</b>`;cls=cond.length?'warn':'ok';}
  if(cond.length)txt+=' · '+cond.join(' · ');
  return {cls,txt};
}
/* #64 (Christian 3 dec, mijlpaal RT-groep): feedbackweg zonder server. Vooringevuld GitHub-issue (label feedback); alleen context die de gebruiker
   in het formulier ziet en zelf kan aanpassen: plek, tijd in de app, modus/toestel, schermgrootte, wat de sonde zegt. Geen ID's, geen localStorage. */
function fbCtx(src){const ll=(x,n)=>`${(LON0+x/KX).toFixed(3)}, ${(LAT0+n/KY).toFixed(3)}`,airac=(document.getElementById('foot')||{}).textContent||'';/* 6 dec: de bronregel staat nu in de voetregel (#82) */
  const L=[`Bron in de app: ${src}`,`Data: ${(airac.match(/AIRAC[^)]*/)||[''])[0]}`,
    `Modus: ${app.MODE==='fly'?'vliegen ('+app.ACTYPE+')':'kaart'}`,`Tijd in de app: ${app.TIMELABEL.replace(/<[^>]+>/g,'')}`,`Scherm: ${innerWidth}×${innerHeight} (${innerWidth>innerHeight?'liggend':'staand'})`];
  if(src==='sonde'){const col=kolom(PROBE.x,PROBE.n,true);L.push(`Sonde: ${PROBE.name} (${ll(PROBE.x,PROBE.n)})`,`Sonde zegt: ${freeLine(col,PROBE.x,PROBE.n).txt.replace(/<[^>]+>/g,'')}`);}
  else if(app.MODE==='fly')L.push(`Toestel: ${Math.round(PLANE.alt)} ft bij ${whereText(PLANE.x,PLANE.n).replace(/<[^>]+>/g,'')} (${ll(PLANE.x,PLANE.n)})`);
  return L;}
function fbUrl(src,tekst=''){const L=[tekst||'Wat klopt er niet, of wat kan beter?','','','---','_Automatisch ingevuld, pas gerust aan of haal weg:_',...fbCtx(src).map(r=>'- '+r)],t=src==='sonde'?`Klopt dit niet? Sonde ${PROBE.name}`:'Feedback';
  return 'https://github.com/SpaceArchitect/luchtruim3d/issues/new?labels=feedback&title='+encodeURIComponent(t)+'&body='+encodeURIComponent(L.join('\n'));}
{const b=$('btnFeedback');const up=()=>{b.href=fbUrl('menu');};b.addEventListener('pointerdown',up);b.addEventListener('focus',up);b.addEventListener('click',up);}
/* #121 (Christian 9 dec: sonde-lade 'een hele muur tekst, moet korter; directe links naar de AIP zoals bij de routeplanner'). Standaard sinds 12 dec (Christian: 'ja is goed'):
   per gebied kop + grenzen, één zin (wat doe je), een link naar de AIP-pagina (aipRef, zelfde als de routebriefing, #96: uniek per ident) en de radio kort.
   De lange TRA/TSA-uitleg één keer onderaan. Testpanel 11 dec: unaniem. */
const sqkOf=fs=>fs.some(f=>f.ident==='EHAMTMZ')?'7020 · 📻 uitluisterplicht 124.300'/* verplicht: AIP ENR 1.2 §4.2; Rotterdam is een advies (§8.2) */:fs.some(f=>f.ident==='EHRDTMZ')&&!fs.some(needsClr)?'7000 (advies: 7020 · 📻 <span class="vh">uitluisteren </span>124.300)':'7000';/* 24 dec: TMZ Schiphol Area = 7020 en 124.300 uitluisteren (ENR 1.2 §4.2); de app zei overal 7000 */

const zin1=t=>(t.match(/^.*?\.(?=\s|$)/)||[t])[0];/* eerste zin; 'ENR 2.2' is geen zinseinde */
function sondeOne(f){if(f.ident==='EHAAGLD087')return 'Zweefvlieggebied van vrijdag 17:00 tot maandag 09:00 en op feestdagen (AIP ENR 5.5). Alleen dan geldt TMZ D hier niet.';if(f.ident==='EHAACLIM21')return 'Klimgebied van paravliegtuigen: alleen za, zo en feestdagen, van het begin van de UDP tot 20:00 (zomer 21:00) (AIP ENR 5.5). Kijk goed uit.';if(MEM[f.ident])return memTxt(f.ident);const au=typeof aupTxt==='function'?aupTxt(f):'';if(f.layer==='TRA'||f.layer==='TSA')return (viaNotam(f)?'Militair: alleen actief via NOTAM. Dan verboden zonder toestemming.':isMil(f)?'Militair: actief volgens AUP/UUP of NOTAM'+(!au&&/^EHTRA1/.test(f.ident)?' (vaste tijden '+R_WHEN.m+')':'')+'. Dan verboden zonder toestemming.':'Drones: als het actief is (NOTAM), verboden zonder toestemming.')+(au?' '+au:'');if(/^EHAAGLD08[1-4]$/.test(f.ident))return 'Zweefvlieggebied, mogelijk actief binnen de UDP. Als het actief is, geldt hier klasse G in plaats van Schiphol TMA (AIP ENR 5.5). Vlieg je er niet te zweven: blijf er dan weg.';if((f.layer==='R'||f.layer==='D')&&R_AIP[f.ident])return rTxt(f.ident)+(au?' '+au:'');if(f.ident==='EHD70')return AIPINFO.EHD70.warn;if(au)return zin1(TYPE_TXT[typeKey(f)]||'')+' '+au;if(f.layer==='TMZ')return tmzTxt(f);const a=rtAdvice(f);if(a)return a.replace(/: roepnaam, type.*?route(?=\.)/,'')/* #121: de sonde blijft kort; wat je zegt staat bij de melding en de briefing */;const t=TYPE_TXT[typeKey(f)]||'';return typeKey(f)==='ATZB'?t:zin1(t);}
function sondeKort(f,col,l=null){/* l = de laag waarin dit gebied staat; loopt het gebied verder dan die laag, zeg dat (instructeur 26 dec: '3000 ft – FL055' en uitgeklapt '1500 ft – FL065' leek tegenstrijdig) */const g=col.g||0,heel=l&&(l.a!==loOp(f,g)||l.b<Math.min(hiOp(f,g),app.CAP)-1),agl=g>=50&&(f.loAgl||f.hiAgl)/* #19 */;const r=app.aipRef(f.ident,f.layer),i=AIPINFO[f.ident],ex=EXCL[f.ident]&&col.some(g=>EXCL[f.ident].includes(g.ident)&&exOn(g));
  return `<details class="item kort" style="border-left-color:${f.color}"><summary><span class="lim">${heel?'heel gebied: ':''}${f.loTxt} – ${f.hiTxt}</span> ${f.name}${f.cls?' · klasse '+f.cls:''}</summary>`+
   `<p>${agl?`Hier ligt de grond op ongeveer ${fmtAlt(Math.round(g/10)*10)}, dus dit geldt ${[...(f.loAgl?['vanaf '+fmtAlt(Math.round(loOp(f,g)/10)*10)]:[]),...(f.hiAgl?['tot '+fmtAlt(Math.round(hiOp(f,g)/10)*10)]:[])].join(' ')} boven zeeniveau. `:''}${sondeOne(f)}${notamFor(f)}${ex?' Het deel dat overlapt met '+col.filter(g=>EXCL[f.ident].includes(g.ident)&&exOn(g)).map(g=>g.name).join(', ')+' is uitgezonderd.':''}</p>`+
   `<p class="kl">${app.aipL(r)}${i&&i.freq?`<span class="rad"><span aria-hidden="true">📻</span> ${i.unit.replace(/\s*\(.*\)/,'')} ${i.freq} MHz</span>`:''}</p></details>`;}
/* #25 (Christian 1 dec: de kolom 'Boven de sonde' is verwarrend). Eén lijst zoals je omhoog kijkt: bovenaan hoog, onderaan de grond. Per laag: welke hoogte, welk luchtruim telt daar, wat moet jij doen. Vervangt lijst én kolom.
   Testpanel 24 dec: 3 van 4 rollen kozen deze boven de versie met een hoogtebalk ernaast (die is weg). */
document.body.classList.add('sondeV');

/* Christian 24 dec: elke laag dezelfde volgorde en opmaak → altijd Klaring en Transponder, daarna pas 'Let op'. [kleur, kop, wat, extra] */
/* 25 dec (losse AIP-toets): 'niet nodig' stond ook naast 'altijd verboden' (Oldebroek, EHR3) en in elk ander R-gebied. ENR 5.1: EHR3 'H24 - Prohibited'; de rest 'Prohibited when activated, unless permission'. ac = toestel (TMZ Schiphol Area: zweef vrijgesteld, ENR 1.2 §4) */
const wieVlieg=()=>app.MODE==='fly'?app.ACTYPE:app.RB.open?app.RB.ac:null,lagen=col=>lagenVan(col,app.CAP,wieVlieg());

/* de plek, de tijd en het toestel van nu erbij; de opmaak en de regels staan in js/gebied.js en js/regels.js */
function gebied(f,x,n,alt,pre='',anders=null){if(f.ident==='EHDP')dpUnit(x,n);return gebiedBlok(f,applies(kolom(x,n),alt),wieVlieg(),pre,anders);}
const gebiedMeld=(f,pre,o={})=>meldBlok(f,gebied(f,o.x??PLANE.x,o.n??PLANE.n,o.alt??PLANE.alt,pre,o.anders),{...o,knop:o.knop&&!app.RELAX,aip:app.aipA(f,'')});

function lagenHtml(col){const h=laagH,ac=wieVlieg();
  return `<div class="lgn">`+lagen(col).map(l=>`<details class="lg" style="border-left-color:${laagKl(l)}"><summary><span class="h">${h(l.a)} – ${h(l.b)}${l.b>=app.CAP?' en hoger':''}</span><span class="w">${l.g?laagNaam(l.g):'Klasse G'}</span>${laagRijen(l,ac)}</summary><div class="bin">${l.all.map(f=>sondeKort(f,col,l)).join('')||'<p>Geen bijzonder luchtruim. De gewone VFR-regels gelden (AIP ENR 1.2).</p>'}</div></details>`).join('')+'<div class="gr">Grond</div></div>';}
let OUD='';function showProbe(){if(app.MODE!=='map')return;/* 2 jan (rondgang): een nieuwe plek opende halverwege de vorige, met het antwoord uit beeld. Nu telkens vanaf boven, dan pas naar de grondlaag; het antwoord (.free) blijft plakken */const nu=PROBE.x+'|'+PROBE.n,nieuw=nu!==OUD;OUD=nu;dpUnit(PROBE.x,PROBE.n);if(app.selected||app.selHg){app.selected=app.selHg=null;update();}oneMenu('info');const col=kolom(PROBE.x,PROBE.n,true).sort((a,b)=>a.lo-b.lo||a.hi-b.hi);
  const fl=freeLine(col,PROBE.x,PROBE.n);
  const PB='<div class="pbtns"><button class="xsbtn" id="xsStart">📏 Doorsnede vanaf hier</button><button class="xsbtn" id="rbStart">🧭 Route vanaf hier</button></div>';
  /* NOTAMs, terreinen en obstakels: onder de lagen, zodat de lagen altijd op dezelfde plek beginnen */const EX=`${(()=>{const A=hgNear(PROBE.x,PROBE.n,2),K=A.find(q=>q.typ==='gld'||q.typ==='hg');/* 25 dec: een gasstation verdrong het lierterrein ernaast; lierkabels eerst */return [...new Set([K,A[0]].filter(Boolean))].map(h=>`<div class="hgnote">${terreinBlok(h,'Dichtbij')}${winchNote(h)?`<p class="tip">${winchNote(h).trim()}</p>`:''}<p>${[h,...h.shared].map(g=>{const r=app.aipRef(g.ident,'GLD');return app.aipL(r).replace('aria-label="','aria-label="'+HGT[g.typ].what+': ')}).join(' ')}</p></div>`).join('')})()}
   ${obNear(PROBE.x,PROBE.n,1,0).slice(0,2).map(o=>`<div class="hgnote">${obBlok(o,'Binnen 1 km')}<p>${app.aipL(app.aipRef('OB'+o.id,'OB'))}</p></div>`).join('')}
   ${notamHere(PROBE.x,PROBE.n)}`;
  const box=$('info');
  box.innerHTML=lijn(`<button class="close" aria-label="Sluiten">✕</button><h4 class="ptitle"><button id="zkOpen" aria-label="Sonde: ${PROBE.name}. Zoek een andere plaats">${ico('zoek','li')}<span>Sonde: ${PROBE.name}</span></button></h4>
   <div class="free ${fl.cls}">${fl.txt}</div>
   <div class="note">Wat geldt er op welke hoogte? Hoogtes in ft AMSL. Tik op een laag voor uitleg.</div>`+
   (inNL(PROBE.x,PROBE.n)?lagenHtml(col):col.length?col.map(f=>sondeKort(f,col)).join('')+(col.some(f=>f.layer==='TRA'||f.layer==='TSA')?`<details class="note trats"><summary>Wat is TRA/TSA?</summary><p>${TYPE_TXT.TRA.replace(/^Tijdelijk gereserveerd gebied \(militair\)\. /,'')}</p></details>`:''):'')+
   (col.length||inNL(PROBE.x,PROBE.n)?'':(inNL(PROBE.x,PROBE.n)?'<p>Hier ligt geen bijzonder luchtruim: klasse G.</p>':'<p>Buiten Nederland staat de luchtruimindeling (nog) niet in deze app. Kijk in de AIP van dat land.</p>'))+
   EX+PB+`<p class="note">Tijdstip: ${app.TIMELABEL.replace(/^nu:\s*/,'')}. Bron: eAIP LVNL AIRAC ${app.AIRAC.nr}${app.AIRAC.oud?`, <b>verlopen op ${app.AIRAC.to}</b>`:''}. Vereenvoudigd; controleer altijd de AIP en NOTAMs.</p><p class="fbline"><a class="fb" target="_blank" rel="noopener" href="${fbUrl('sonde')}">💬 Klopt dit niet? Meld het</a></p>`);
  /* de laag bij de grond is voor jou het belangrijkst: die moet meteen in beeld */const naarGrond=()=>{const e=box.querySelector('.lgn');if(e){const o=e.getBoundingClientRect().bottom-box.getBoundingClientRect().bottom+6;if(o>0)box.scrollTop+=o;}};
  const MOB=matchMedia('(max-width:700px),(max-height:500px)').matches;// mobiel: elke nieuwe sondeplek start ingeklapt tot één regel (Christian 14 nov)
  box.classList.toggle('mini',MOB);const fr=box.querySelector('.free');
  if(MOB){fr.insertAdjacentHTML('beforeend',' <button class="more" aria-expanded="false">▾ meer</button>');const mb=fr.querySelector('.more');
    mb.onclick=e=>{e.stopPropagation();const open=box.classList.toggle('mini')===false;mb.setAttribute('aria-expanded',open);mb.textContent=open?'▴ minder':'▾ meer';if(open)naarGrond();};
    fr.onclick=e=>{if(e.target!==mb)mb.click();};}
  {const L=lagen(col);box.querySelectorAll('details.lg').forEach((d,i)=>{const t=L[i].g||L[i].o[0]||null;d.ontoggle=e=>{if(e.target!==d||!d.isConnected)return;if(d.open){box.querySelectorAll('details.lg[open]').forEach(q=>{if(q!==d)q.open=false;});app.selected=t;}else if(app.selected===t)app.selected=null;update();};
    /* #140: een gebied binnen de laag openen licht precies dat volume op */d.querySelectorAll('.bin>details.kort').forEach((k,j)=>{const f=L[i].all[j];k.ontoggle=e=>{e.stopPropagation();if(!k.isConnected)return;if(k.open){box.querySelectorAll('details.kort[open]').forEach(q=>{if(q!==k)q.open=false;});app.selected=f;}else if(app.selected===f)app.selected=d.open?t:null;else return;update();};});});}
  box.querySelector('#zkOpen').onclick=e=>{e.stopPropagation();app.zkOpen();};box.style.display='block';infoBelowHeader();{const t=box.querySelector('.ptitle'),f=box.querySelector('.free');if(t&&f){const v=t.offsetHeight+(parseFloat(getComputedStyle(t).top)||0);f.style.setProperty('--vt',v+'px');requestAnimationFrame(()=>{box.style.scrollPaddingTop=v+f.offsetHeight+8+'px';});/* wat je met Tab of een schermlezer bereikt, schuift niet onder het plakkende antwoord (WCAG 2.4.11; testpoort 2 jan: 'Doorsnede' lag eronder) */}}/* onder de titel, die plakt ook */if(nieuw)box.scrollTop=0;naarGrond();if(innerWidth<=700)$('panel').classList.add('hidden');box.querySelector('.close').onclick=()=>{box.style.display='none';};}

return {probeAt,freeStop,nietVrij,freeLine,fbUrl,fbCtx,sqkOf,sondeOne,sondeKort,lagen,gebied,gebiedMeld,showProbe};}
