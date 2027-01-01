/* ⚙ Weergave (#54): bouwt het menu op uit de bestaande schakelaars (#77, #99). Draait één keer bij het laden.
   maakMenu(app): app = zie 'const APP' in index.html. */
import {lijn} from 'app/iconen';

export function maakMenu(app){
const {$}=app;
/* ⚙ kort (6 dec): bedient de bestaande schakelaars, zodat beide menu's hetzelfde doen */
{document.body.classList.add('menuKort');$('moreSet').open=false;
 const fire=(el,v)=>{if(el.type==='checkbox'){if(el.checked!==v){el.checked=v;el.dispatchEvent(new Event('change'));}}else{el.value=v;el.dispatchEvent(new Event('change'));el.dispatchEvent(new Event('input'));}};
 const segSync=()=>{const b=$('band').value;document.querySelectorAll('#segBand button').forEach(x=>{const on=x.dataset.v===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on);});const rijk=$('optLm').checked;document.querySelectorAll('#segScene button').forEach(x=>{const on=(x.dataset.v==='rijk')===rijk;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on);});$('optRead').checked=$('optBig').checked;const sh=showNow();document.querySelectorAll('#segShow button').forEach(x=>{const on=x.dataset.v===sh;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on);});};
 document.querySelectorAll('#segBand button').forEach(x=>x.onclick=()=>{fire($('band'),x.dataset.v);segSync();});
 const SHOW={alles:null,ctrtma:['ctr','tma','atz'],gevaar:['prd','mil','pja','uas','lfa'],zones:['zone']};/* #77 (instructeur 6 dec): één balk om per soort uit te leggen */
 const showNow=()=>{for(const [k,ids] of Object.entries(SHOW)){if(app.GROUPS.every(g=>$('g_'+g.id).checked===(!ids||ids.includes(g.id))))return k;}return '';};
 document.querySelectorAll('#segShow button').forEach(x=>x.onclick=()=>{const ids=SHOW[x.dataset.v];for(const g of app.GROUPS)fire($('g_'+g.id),!ids||ids.includes(g.id));segSync();});
 document.querySelectorAll('#segScene button').forEach(x=>x.onclick=()=>{const r=x.dataset.v==='rijk';fire($('optLm'),r);segSync();});
 $('optRead').onchange=e=>{fire($('optBig'),e.target.checked);fire($('optHC'),e.target.checked);};
 document.querySelectorAll('#quick [data-q]').forEach(x=>x.onclick=()=>$(x.dataset.q).click());

 /* #99 (Christian 8 dec: 'een hoop nutteloze knoppen', elke instelling één keer): variant ?menu=schoon, ter keuze naast het huidige menu.
    Zelfde elementen (ids en handlers blijven), alleen anders gegroepeerd; dubbele wegen verdwijnen uit beeld. Ontwerp: docs/ONTWERP-99.md */
 {/* 9 dec: schoon = standaard (Christian: ziet er goed uit); ?menu=kort = vorige versie */document.body.classList.add('menuSchoon');const q=$('quick'),more=$('moreSet'),row=id=>$(id).closest('.row');
  const sec=(t,...els)=>{const h=document.createElement('h3');h.textContent=t;const d=document.createElement('div');d.className='msec';d.append(h,...els.filter(Boolean));return d;};
  const hideWithHead=el=>{if(!el)return;let h=el.previousElementSibling;if(h&&h.tagName==='H3')h.style.display='none';el.style.display='none';const n=el.nextElementSibling;if(n&&n.classList.contains('note')&&!n.id?.startsWith('pg'))n.style.display='none';};
  /* weg uit beeld (blijven bestaan als bron van de toestand): Rustig/Rijk, 'Toon tot', 'Ik vlieg tot'-keuzelijst, 2e Feedback, Ander toestel (⌂ Home en het toesteltje doen dit), gecombineerde leesrij */
  hideWithHead(row('cap'));hideWithHead(row('band'));$('bandNote').style.display='none';
  q.querySelector('.qbtns').style.display='none';$('btnAc').style.display='none';
  /* luchtruim: de snelle keuze én de lagen per soort op één plek */
  const tg=$('toggles');tg.previousElementSibling.style.display='none';const lagen=document.createElement('details');lagen.className='lagen';const sm=document.createElement('summary');sm.textContent='Per soort aan/uit';lagen.append(sm,tg);
  $('showNote').after(lagen);$('segShow').previousElementSibling.textContent='Luchtruim';
  /* landschap: vier vinkjes, geen Rustig/Rijk ernaast */
  /* Landschap (Christian 9 dec): alleen Rustig/Rijk; reliëf altijd aan (ook bij Rustig); Rijk = herkenningspunten + iconische gebouwen */
  for(const id of ['optRelief','optLm'])row(id).classList.add('schoonWeg');
  /* lezen (Christian 9 dec): op elk toestel bovenaan in ⚙, geen Aa-knop in de bovenbalk meer */
  const nr=document.createElement('div');nr.className='row';nr.innerHTML='<input type="checkbox" id="optNight"><label for="optNight">Donker</label>';
  const lees=sec('Lezen',row('optBig'),row('optHC'),nr);lees.classList.add('leesSec');q.prepend(lees);
  /* nachtmodus (Christian 9 dec: 'derde knop voor lezen, nachtmodus?'): donkere UI, alleen lokaal onthouden (functioneel, geen ID) */
  try{$('optNight').checked=localStorage.getItem('l3d_nacht')==='1';}catch(_){}document.body.classList.toggle('night',$('optNight').checked);
  $('optNight').onchange=e=>{document.body.classList.toggle('night',e.target.checked);try{localStorage.setItem('l3d_nacht',e.target.checked?'1':'0')}catch(_){}};
  /* leren: drie knoppen naast elkaar, 'Les maken' nu vindbaar */
  const lr=document.createElement('div');lr.className='qbtns leren';for(const [id,t] of [['btnTour','🎬 Rondleiding'],['btnQuiz','❓ Waar ben ik?'],['btnLesMk','🎓 Les maken']]){$(id).innerHTML=lijn(t);$(id).classList.remove('xsbtn');lr.append($(id));}
  q.append(sec('Leren',lr));
  /* testronde 9 dec (4 testers, WCAG): uitleg korter, toetsenbordtips alleen met muis, Leren op één regel, Lezen naast elkaar, Relaxmodus bij Luchtruim */
  const notes=[...q.querySelectorAll('.flysec .note')];notes[0].textContent='×1 = echte snelheid.';notes[1].classList.add('kbOnly');
  $('band').closest('.row');$('segBand').nextElementSibling.textContent='Wat boven je hoogte begint, wordt vaag.';
  $('showNote').textContent='Gevaren = P, R, D, militair, para, drones, laagvliegen.';$('segScene').nextElementSibling.style.display='none';
  /* Christian 9 dec: overdrijvingsschuif weg, vast 6× (EXAG-standaard) */{const r=$('exag').closest('.row');r.previousElementSibling.style.display='none';r.nextElementSibling.style.display='none';r.classList.add('schoonWeg');}
  for(const [id,t] of [['btnTour','Rondleiding'],['btnQuiz','Waar ben ik?'],['btnLesMk','Les maken']])$(id).textContent=t;
  const rr=row('optRelax'),hh=rr.previousElementSibling;lagen.after(rr);rr.querySelector('label').textContent='Relaxmodus: luchtruim en meldingen verbergen';
  {let h=$('optRelief').closest('.row').previousElementSibling;while(h&&h.tagName!=='H3')h=h.previousElementSibling;if(h)h.style.display='none';}/* #177: kop 'Hulpmiddelen' is leeg */
  /* Christian 9 dec: Luchtruim = Alles · CTR/TMA · Verberg ('alleen RMZ/TMZ is de minst interessante laag'; panel: 'Uit' leest als 'vrij' → Verberg); = luchtruim en meldingen weg (was Relaxmodus) */
  const ss=$('segShow');ss.innerHTML='<button data-v="alles">Alles</button><button data-v="ctrtma">CTR/TMA</button><button data-v="uit">Verberg</button>';$('showNote').style.display='none';rr.classList.add('schoonWeg');
  const shSync=()=>{const sh=$('optRelax').checked?'uit':showNow();ss.querySelectorAll('button').forEach(x=>{const on=x.dataset.v===sh;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on);});};
  ss.querySelectorAll('button').forEach(x=>x.onclick=()=>{const v=x.dataset.v;fire($('optRelax'),v==='uit');if(v!=='uit'){const ids=SHOW[v];for(const g of app.GROUPS)fire($('g_'+g.id),!ids||ids.includes(g.id));if($('g_notam'))fire($('g_notam'),!ids);}shSync();});
  $('btnPanel').addEventListener('click',()=>setTimeout(shSync,0));$('optRelax').addEventListener('change',shSync);shSync();
  /* één stijl (Christian 9 dec: 'hokjes en knoppen door elkaar is lelijk; liever knoppen, makkelijker klikken'): elk vinkje is een aan/uit-knop (blauw + ✓ = aan); de checkbox blijft voor schermlezers */
  for(const r of $('toggles').querySelectorAll('.row')){const sw=r.querySelector('.sw'),lb=r.querySelector('label');if(sw&&lb)lb.prepend(sw);}
  /* meer: camera, overdrijving, hulpmiddelen, voortgang, over (+ één keer Feedback) */
  /* Christian 9 dec: Feedback zat te ver weggestopt → zichtbaar onder Leren (zonder 'Meer' open), één plek */const fb=$('btnFeedback'),fbn=fb.nextElementSibling;fbn.textContent='Opent een formulier op GitHub. Alleen plek, tijd en schermgrootte gaan mee, geen ID\'s.';q.append(fb,fbn);
  $('optHC').nextElementSibling.textContent='Contrast';/* Christian 9 dec: 'Hoog contrast' op twee regels */}
 $('btnPanel').addEventListener('click',()=>setTimeout(segSync,0));segSync();}
}
