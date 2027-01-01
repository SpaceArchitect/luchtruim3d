/* Feedbackformulier in de app (#36, route A, besluit Christian 23 nov): één tik, geen account nodig. De ontvanger staat in feedback/worker.js en maakt er een openbaar issue van.
   Zolang ADRES leeg is, verandert er niets: 💬 opent het formulier van GitHub. ?feedback=1 toont het formulier als proef; er wordt dan niets verstuurd.
   Wat er meegaat, staat letterlijk in het formulier. Geen ID's. Alleen het antwoord op 'Vlieg je zelf?' blijft in de browser, zodat je het één keer invult. */
const ADRES='';/* het adres van de Worker, bv. https://luchtruim3d-feedback.<naam>.workers.dev (docs/FEEDBACK.md, stap 4) */
const PROEF=typeof location!=='undefined'&&/[?&]feedback=1\b/.test(location.search),VL_K='l3d_vlieger';
const VL=[['','Kies, als je wilt'],['zweef','Ja, zweefvliegen'],['ppl','Ja, motorvliegen (PPL)'],['ulv','Ja, ULV'],['ballon','Ja, ballon'],['para','Ja, paramotor of paraglider'],['nee','Nee']];
const CSS=`#fbDlg{position:absolute;inset:0 0 17px;background:rgba(20,24,28,.55);display:flex;align-items:center;justify-content:center;padding:12px;z-index:70;color:#1c2024}#fbDlg[hidden]{display:none}
#fbDlg .box{background:#fff;border-radius:14px;width:100%;max-width:460px;max-height:100%;overflow:auto;padding:14px 16px;box-shadow:0 10px 40px rgba(0,0,0,.3);font-size:14.5px;line-height:1.4;box-sizing:border-box}
#fbDlg .fbhd{display:flex;align-items:center;justify-content:space-between}#fbDlg h2{font-size:18px;margin:0}#fbDlg .fbhd button{width:44px;height:44px;padding:0;font-size:18px;margin:-6px -6px -6px 0}
#fbDlg label{display:block;font-weight:600;margin-top:10px}#fbDlg label span{font-weight:400}#fbDlg textarea,#fbDlg select,#fbDlg input[type=email]{display:block;width:100%;box-sizing:border-box;min-height:44px;margin-top:4px;padding:8px;border:1px solid #8a939c;border-radius:8px;font:inherit;font-size:16px;font-weight:400;background:#fff;color:#1c2024}#fbDlg textarea{min-height:96px;resize:vertical}
#fbDlg p{margin:8px 0 0}#fbDlg .klein{font-size:13px;color:#4a4f55}#fbDlg summary{min-height:32px;padding-top:8px;cursor:pointer}#fbDlg ul{margin:0;padding-left:18px;font-size:13px;overflow-wrap:anywhere}
#fbDlg .duim{display:flex;gap:8px;margin-top:10px}#fbDlg .duim button{flex:1;min-height:44px}#fbDlg .duim button[aria-pressed=true]{background:#0072b2;color:#fff;border-color:#0072b2}
#fbDlg .fbft{display:flex;gap:8px;justify-content:flex-end;position:sticky;bottom:-14px;margin:6px -16px -14px;padding:8px 16px 14px;background:#fff}#fbDlg .fbft button,#fbDlg .fbft a{min-height:44px;padding:8px 16px;box-sizing:border-box}#fbDlg .fbft .ja{background:#0072b2;color:#fff;border-color:#0072b2;font-weight:700}#fbDlg .fbft .ja:disabled{background:#4a5560;border-color:#4a5560}
@media (max-height:600px){#fbDlg textarea{min-height:64px}}#fbDlg .pot{position:absolute;left:-9999px}#fbDlg [role=alert]{color:#a4001d;font-weight:600}#fbDlg [role=alert]:empty{display:none}
.fbvraag{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:8px;font-size:13.5px}.fbvraag button{min-height:44px;min-width:56px;padding:6px 12px;border-radius:8px}`;

/* app = zie 'const APP' in index.html; fbUrl en fbCtx komen uit de sonde */
export function maakFeedback(app,{fbUrl,fbCtx}){
const AAN=!!ADRES||PROEF,$=app.$,F={open:false,src:'menu',duim:null,tekst:'',mail:'',t0:0,bezig:false,terug:null,ctx:[],kop:'',vraag:null};
const weg=AAN?(ADRES||(app.E2E?location.origin+'/feedback-proef':'')):'';
if(AAN){const s=document.createElement('style');s.textContent=CSS;document.head.append(s);const n=$('btnFeedback').nextElementSibling;if(n&&/GitHub/.test(n.textContent))n.textContent='Zonder account. Wat er meegaat, zie je in het formulier.';}
const vlieger=v=>{try{if(v===undefined)return localStorage.getItem(VL_K)||'';v?localStorage.setItem(VL_K,v):localStorage.removeItem(VL_K);}catch(_){}return '';};
function el(){let e=$('fbDlg');if(e)return e;e=document.createElement('div');e.id='fbDlg';e.hidden=true;document.body.append(e);e.addEventListener('click',ev=>{if(ev.target===e)return dicht();const b=ev.target.closest('button');if(!b)return;
    if(b.dataset.duim){F.duim=b.dataset.duim;e.querySelectorAll('[data-duim]').forEach(k=>k.setAttribute('aria-pressed',String(k===b)));$('fbTekst').focus();}else if(b.id==='fbX'||b.id==='fbKlaar')dicht();});
  e.addEventListener('submit',ev=>{ev.preventDefault();stuur();});return e;}
function open(src,duim=null){if(F.open)return;const M=src==='missie'?app.MISSION:null;if(app.MODE==='fly'&&!app.PAUSED)app.PAUSED=true;/* nooit invullen terwijl je doorvliegt */
  Object.assign(F,{open:true,src,duim,t0:performance.now(),bezig:false,terug:document.activeElement,ctx:[...fbCtx(src),...(M?[`Missie: ${M.title||M.name||''} (${M.id})`]:[])],kop:src==='sonde'?String(app.PROBE.name||''):M?String(M.title||M.name||M.id):''});
  for(const id of ['panel','a11y','timePop'])$(id).classList.add('hidden');const e=el();e.hidden=false;
  e.innerHTML=`<form class="box" role="dialog" aria-modal="true" aria-labelledby="fbKop" novalidate><div class="fbhd"><h2 id="fbKop">${src==='sonde'?'Klopt dit niet?':src==='missie'?'Was deze missie leerzaam?':'Feedback'}</h2><button type="button" id="fbX" aria-label="Sluiten">✕</button></div>
    ${src==='missie'?`<div class="duim">${[['goed','Ja'],['slecht','Nee']].map(([k,t])=>`<button type="button" data-duim="${k}" aria-pressed="${k===duim}">${t}</button>`).join('')}</div>`:''}
    <label>${src==='missie'?'Waarom? <span>(mag leeg)</span>':src==='sonde'?'Wat klopt er niet?':'Wat klopt er niet, of wat kan beter?'}<textarea id="fbTekst" maxlength="1500" rows="4"></textarea></label>
    <label>Vlieg je zelf?<select id="fbVl">${VL.map(([k,t])=>`<option value="${k}">${t}</option>`).join('')}</select></label>
    <label>E-mail <span>(alleen als we iets mogen terugvragen)</span><input type="email" id="fbMail" maxlength="254" autocomplete="email"></label>
    <div class="pot" aria-hidden="true"><label>Website<input type="text" id="fbPot" tabindex="-1" autocomplete="off"></label></div>
    <details><summary>Dit gaat automatisch mee</summary><ul id="fbMee"></ul></details>
    <p class="klein">Je bericht is voor iedereen te lezen op GitHub, zonder naam. Zet er dus geen persoonlijke gegevens in. Je e-mailadres komt er niet bij te staan; we wissen het als je melding klaar is, en anders na 90 dagen.</p>
    <p role="alert" id="fbFout"></p><div class="fbft"><button class="ja" id="fbStuur">Versturen</button></div></form>`;
  for(const r of F.ctx){const li=document.createElement('li');li.textContent=r;$('fbMee').append(li);}/* namen uit de data als tekst, nooit als HTML */
  $('fbTekst').value=F.tekst;$('fbMail').value=F.mail;$('fbVl').value=vlieger();$('fbTekst').focus();}
function dicht(){if(!F.open)return;if($('fbTekst')){F.tekst=$('fbTekst').value;F.mail=$('fbMail').value;vlieger($('fbVl').value);}F.open=false;$('fbDlg').hidden=true;if(F.terug&&F.terug.isConnected&&F.terug.focus)F.terug.focus();F.terug=null;}
const fout=t=>{$('fbFout').textContent=t;};
async function stuur(){if(F.bezig)return;const tekst=$('fbTekst').value.trim(),mail=$('fbMail').value.trim(),vl=$('fbVl').value;vlieger(vl);
  if(tekst.length<3&&!F.duim){fout('Schrijf eerst kort wat je wilt melden.');$('fbTekst').focus();return;}
  if(mail&&!$('fbMail').checkValidity()){fout('Dit e-mailadres klopt niet. Pas het aan of laat het leeg.');$('fbMail').focus();return;}
  F.bezig=true;fout('');const b=$('fbStuur');b.disabled=true;b.textContent='Versturen…';let r=null;
  const o={v:1,soort:F.src==='sonde'?'plek':F.src==='missie'?'missie':'algemeen',duim:F.duim,tekst,vlieger:vl||null,mail:mail||null,kop:F.kop,ctx:F.ctx,website:$('fbPot').value,open:Math.round(performance.now()-F.t0)};
  /* een snelle tikker mag niet voor robot doorgaan: de ontvanger wil 2 seconden zien */if(o.open<2100){await new Promise(k=>setTimeout(k,2100-o.open));o.open=2100;}
  if(weg)try{const c=new AbortController(),t=setTimeout(()=>c.abort(),15000);const a=await fetch(weg,{method:'POST',mode:'cors',credentials:'omit',referrerPolicy:'no-referrer',headers:{'Content-Type':'application/json'},body:JSON.stringify(o),signal:c.signal});r=await a.json().catch(()=>({}));r.ok=a.ok&&r.ok===true;clearTimeout(t);}catch(_){r=null;}
  F.bezig=false;if(!F.open||!b.isConnected){if(r&&r.ok)F.tekst=F.mail='';return;}
  if(weg&&!(r&&r.ok)){b.disabled=false;b.textContent='Opnieuw proberen';fout((r&&r.fout?'Het versturen lukte niet: '+r.fout+'.':'Het versturen lukte niet. Heb je internet?')+' Je tekst staat er nog.');
    if(!$('fbGh')){const a=document.createElement('a');a.id='fbGh';a.target='_blank';a.rel='noopener';a.className='xsbtn';a.textContent='Via GitHub';b.before(a);}$('fbGh').href=fbUrl(F.src==='sonde'?'sonde':'menu',tekst);return;}
  F.tekst=F.mail='';const f=$('fbDlg').querySelector('.box');f.innerHTML='<div class="fbhd"><h2 id="fbKop" tabindex="-1">Dank je wel</h2></div><p id="fbNa"></p><div class="fbft"><button type="button" class="ja" id="fbKlaar">Sluiten</button></div>';
  $('fbNa').textContent=weg?(Number.isInteger(r.nr)?`Je melding is binnen als nummer ${r.nr}.`:'Je melding is binnen.')+(mail&&r.contact===false?' Je e-mailadres kon niet bewaard worden, dus terugvragen kan niet.':''):'Dit is een proef: er is niets verstuurd.';$('fbKlaar').focus();}
/* na een missie: hooguit één keer per bezoek, en alleen in de eindmelding. Zelfde melding = zelfde antwoord, want de balk wordt elk beeld opnieuw gemaakt */
function vraag(n){if(!AAN||!app.MISSION||!/<b>Missie (geslaagd|mislukt)/.test(n)||F.vraag!==null&&F.vraag!==n)return '';F.vraag=n;return '<div class="fbvraag"><span>Leerzaam?</span><button type="button" data-fbduim="goed">Ja</button><button type="button" data-fbduim="slecht">Nee</button></div>';}
if(AAN){document.addEventListener('click',e=>{const d=e.target.closest('[data-fbduim]'),a=e.target.closest('a.fb');if(!d&&!a)return;e.preventDefault();e.stopPropagation();if(d){open('missie',d.dataset.fbduim);F.vraag='';}else open(a.closest('#info')?'sonde':'menu');},true);
  /* sneltoetsen van de app (W, S, spatie) werken niet achter het formulier; Tab blijft erin, Esc sluit */
  addEventListener('keydown',e=>{if(!F.open)return;e.stopPropagation();if(e.key==='Escape'){e.preventDefault();dicht();return;}if(e.key!=='Tab')return;
    const L=[...$('fbDlg').querySelectorAll('button,textarea,select,input,summary,a')].filter(x=>x.tabIndex>=0&&!x.disabled&&x.getClientRects().length),i=L.indexOf(document.activeElement);if(i<0||(e.shiftKey?i===0:i===L.length-1)){e.preventDefault();L[e.shiftKey?L.length-1:0].focus();}},true);}
return {F,open,dicht,vraag,AAN};}
