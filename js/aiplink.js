/* Links naar de eAIP van deze AIRAC (#54). maakAipLink(tekst) leest data/aiptxt.txt en geeft AIRAC (nummer en geldigheid), AIPREF (vindplaats per gebied) en
   aipRef(ident, soort), aipA(gebied) en aipP(gebied) terug: de vindplaats, een link in een zin en een link als regel. */

import {ico} from 'app/iconen';

export function maakAipLink(tekst){
const AIPREF={},AIRAC=(()=>{let ed='',eff='';for(const l of (tekst||'').trim().split('\n')){const p=l.split('|');if(p[0]==='#edition'){ed=p[1];eff=p[2];}else if(p[0])AIPREF[p[0]]=p[1].startsWith('SUP ')?{page:p[1],sup:p[2]}:{page:p[1],anchor:p[2],text:p[3],na:p[4]||''};}
  const d0=new Date(eff+'T00:00:00Z'),d1=new Date(d0.getTime()+27*864e5),fm=(d,y)=>d.toLocaleDateString('nl-NL',{day:'numeric',month:'short',...(y?{year:'numeric'}:{}),timeZone:'UTC'}).replace('.','');
  const m=ed.match(/AMDT (\d\d-\d{4})/);return {ed,nr:m?m[1]:'?',from:fm(d0,true),to:fm(d1,true),fromS:fm(d0),toS:fm(d1),eind:d1.getTime()+864e5,get oud(){return Date.now()>=this.eind;}/* #197: de volgende AIRAC is ingegaan */};})();/* geldigheid = 28 dagen (AIRAC-cyclus) */
const AIP_PAGE={GAS:'ENR 5.3',OB:'ENR 5.4',LFA:'ENR 5.2',CTR:'ENR 2.1',TMA:'ENR 2.1',CTA:'ENR 2.1',ATZ:'ENR 2.2',RMZ:'ENR 2.2',TMZ:'ENR 2.2',P:'ENR 5.1',R:'ENR 5.1',D:'ENR 5.1',TRA:'ENR 5.2',TSA:'ENR 5.2',UAS:'ENR 5.2',PJA:'ENR 5.5',GLD:'ENR 5.5',CLIMB:'ENR 5.5'};
/* link naar de eAIP van deze AIRAC; met tekstfragment (#:~:text=) scrolt de browser naar de eerste plek met die tekst en markeert hem. #211: die plek moet de eigen rij zijn; staat de naam eerder op de pagina,
   dan is na wat er direct op volgt (,-na). tools/build_aiptxt.py kiest en controleert dat. */
/* #152 (Christian 21 dec: 'zowel in kaart als vliegen directe klikbare links naar de juiste paragraaf in de AIP'): dezelfde link als in de sonde, ook in meldingen en in de tiklijst tijdens het vliegen.
   In een melding naast '▾ meer' (geen extra regel). Opent een nieuw tabblad; de vlucht staat dan al op pauze. */
/* Christian 28 dec: overal hetzelfde boekje als in de routeplanner, met alleen de vindplaats */
const aipL=(r,c='')=>`<a class="aipl${c}" target="_blank" rel="noopener" href="${r.url}" aria-label="Regels in de AIP, ${r.lbl}, opent in een nieuw tabblad">${ico('book')} ${r.lbl}</a>`;
const aipA=(f,pre=' · ')=>!f||!f.ident?'':pre+aipL(aipRef(f.ident,f.layer||'GLD'),' nta');
const aipP=(f,l)=>`<p class="kl">${aipL(aipRef(f.ident,l||f.layer))}</p>`;
function aipRef(ident,layer){const r=AIPREF[ident]||AIPREF[String(ident).replace(/U$/,'')]/* EHMCC2DU, EHMCEDU: bovenste deel van een gesplitst gebied */||{page:AIP_PAGE[/^EHVGAS/.test(ident)?'GAS':layer]||'ENR 2.1',anchor:'',text:''},enc=t=>encodeURIComponent(t).replace(/-/g,'%2D');
  if(r.sup)return {lbl:r.page,url:'https://eaip.lvnl.nl/'+encodeURIComponent(AIRAC.ed)+'/eSUP/'+r.sup+'/EH-SUP-en-GB.html',text:''};
  const url='https://eaip.lvnl.nl/'+encodeURIComponent(AIRAC.ed)+'/eAIP/'+encodeURIComponent('EH-'+r.page+'-en-GB.html')+(r.anchor||r.text?'#'+(r.anchor||''):'')+(r.text?':~:text='+enc(r.text)+(r.na?',-'+enc(r.na):''):'');
  const ad=r.page.match(/^AD 2 (EH[A-Z]{2})/);return {lbl:ad?'AD 2.17 '+ad[1]:r.page,url,text:r.text,na:r.na||''};}
return {AIPREF,AIRAC,aipL,aipA,aipP,aipRef};}
