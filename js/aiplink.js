/* Links naar de eAIP van deze AIRAC (#54). maakAipLink(tekst) leest data/aiptxt.txt en geeft AIRAC (nummer en geldigheid), AIPREF (vindplaats per gebied) en
   aipRef(ident, soort), aipA(gebied) en aipP(gebied) terug: de vindplaats, een link in een zin en een link als regel. */

export function maakAipLink(tekst){
const AIPREF={},AIRAC=(()=>{let ed='',eff='';for(const l of (tekst||'').trim().split('\n')){const p=l.split('|');if(p[0]==='#edition'){ed=p[1];eff=p[2];}else if(p[0])AIPREF[p[0]]={page:p[1],anchor:p[2],text:p[3]};}
  const d0=new Date(eff+'T00:00:00Z'),d1=new Date(d0.getTime()+27*864e5),fm=(d,y)=>d.toLocaleDateString('nl-NL',{day:'numeric',month:'short',...(y?{year:'numeric'}:{}),timeZone:'UTC'}).replace('.','');
  const m=ed.match(/AMDT (\d\d-\d{4})/);return {ed,nr:m?m[1]:'?',from:fm(d0,true),to:fm(d1,true),fromS:fm(d0),toS:fm(d1)};})();/* geldigheid = 28 dagen (AIRAC-cyclus) */
const AIP_PAGE={GAS:'ENR 5.3',OB:'ENR 5.4',LFA:'ENR 5.2',CTR:'ENR 2.1',TMA:'ENR 2.1',CTA:'ENR 2.1',ATZ:'ENR 2.2',RMZ:'ENR 2.2',TMZ:'ENR 2.2',P:'ENR 5.1',R:'ENR 5.1',D:'ENR 5.1',TRA:'ENR 5.2',TSA:'ENR 5.2',UAS:'ENR 5.2',PJA:'ENR 5.5',GLD:'ENR 5.5',CLIMB:'ENR 5.5'};
/* link naar de eAIP van deze AIRAC; met tekstfragment (#:~:text=) scrolt de browser naar de tekst en markeert hem. Alleen tekst die echt op die pagina staat (tools/build_aiptxt.py) */
/* #152 (Christian 21 dec: 'zowel in kaart als vliegen directe klikbare links naar de juiste paragraaf in de AIP'): dezelfde link als in de sonde, ook in meldingen en in de tiklijst tijdens het vliegen.
   In een melding naast 'Wat doe je?' (geen extra regel). Opent een nieuw tabblad; de vlucht staat dan al op pauze. */
function aipA(f,pre=' · '){if(!f||!f.ident)return '';const r=aipRef(f.ident,f.layer||'GLD');return `${pre}<a class="aipl nta" target="_blank" rel="noopener" href="${r.url}" aria-label="Regels in de AIP, ${r.lbl}, opent in een nieuw tabblad">AIP ${r.lbl} ↗</a>`;}
const aipP=(f,l)=>{const r=aipRef(f.ident,l||f.layer);return `<p class="kl"><a class="aipl" target="_blank" rel="noopener" href="${r.url}" aria-label="Regels in de AIP, ${r.lbl}, opent in een nieuw tabblad">Regels: AIP ${r.lbl} ↗</a></p>`;};
function aipRef(ident,layer){const r=AIPREF[ident]||AIPREF[String(ident).replace(/U$/,'')]/* EHMCC2DU, EHMCEDU: bovenste deel van een gesplitst gebied */||{page:AIP_PAGE[/^EHVGAS/.test(ident)?'GAS':layer]||'ENR 2.1',anchor:'',text:''},enc=t=>encodeURIComponent(t).replace(/-/g,'%2D');
  if(r.sup)return {lbl:r.page,url:'https://eaip.lvnl.nl/'+encodeURIComponent(AIRAC.ed)+'/eSUP/'+r.sup+'/EH-SUP-en-GB.html',text:''};
  const url='https://eaip.lvnl.nl/'+encodeURIComponent(AIRAC.ed)+'/eAIP/'+encodeURIComponent('EH-'+r.page+'-en-GB.html')+(r.anchor||r.text?'#'+(r.anchor||''):'')+(r.text?':~:text='+enc(r.text):'');
  const ad=r.page.match(/^AD 2 (EH[A-Z]{2})/);return {lbl:ad?'AD 2.17 '+ad[1]:r.page,url,text:r.text};}
return {AIPREF,AIRAC,aipA,aipP,aipRef};}
