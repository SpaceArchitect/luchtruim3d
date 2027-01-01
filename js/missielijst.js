/* 'Mijn missies' (#88, #103; uit index.html gehaald met #54): de lijst met alle missies en oefenvluchten per toestel, met sterren en slot.
   maakMissielijst(app) geeft de functies terug. app = zie 'const APP' in index.html. */


export function maakMissielijst(app){
const {$}=app;
/* #88 missieoverzicht (docs/ONTWERP-88.md). Reeks per toestel; status per regel: door (sterren) · volgende (eerste die nog niet door is) · op slot. */
let ML_AC='glider',ML_WAS=false;
function mlRows(ac){const done=app.misDone(),st=app.misStars(),rows=[];let open=true;
  const row=(id,nr,title,sub,goal,gen)=>{const pass=app.misPassed(id,done,st),state=pass?'pass':open?'next':'lock';if(!pass)open=false;rows.push({id,nr,title,sub,goal,gen,state,n:st[id]});};
  app.misSeries(ac).forEach((m,i)=>row(m.id,i+1,m.title,app.LVL[m.lvl]||'',m.goal,false));
  /* #103 (Christian 9 dec): Missies = de vaste reeks; Oefenvluchten = de gegenereerde, eigen kopje en nummering, pas in de lijst als alle missies ≥ 4 ⭐ hebben. Niet te maken niveaus (GEN null) overslaan, net als nextGen. */
  if(open)for(let L=1;L<=99&&open;L++){const id='gen-'+ac+'-'+L;if(app.GEN.get(ac+L)===null&&!app.misPassed(id,done,st))continue;row(id,L,'Oefenvlucht '+L,L<=2?'één keerpunt':L<=5?'twee keerpunten':'meerdere keerpunten','',true);}
  return rows;}
/* #103: de knop in de eindmelding noemt wat hij opent: de eerste regel zonder 4 ⭐ (zelfde regel als het blauwe kader in 'Mijn missies'). Alleen opslag lezen, geen nextMission() (zwaar). */
function misNextName(ac){if(app.RELAX)return '';if(app.GEN_HERE){const done=app.misDone(),st=app.misStars();let L=1;while(app.misPassed(app.genId(ac,L),done,st)||app.GEN.get(app.genKey(ac,L,0))===null)L++;return 'Oefenvlucht '+L;}
  const r=mlRows(ac).find(x=>x.state==='next');return r?r.title:'';}
const mlEsc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function mlRender(){document.querySelectorAll('#mlDlg [data-mlac]').forEach(b=>b.setAttribute('aria-selected',b.dataset.mlac===ML_AC?'true':'false'));
  const LOCK='<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';
  const stars=n=>n===undefined?'':`<i aria-hidden="true">${'★'.repeat(n)}<span class="e">${'☆'.repeat(5-n)}</span></i><span class="s1" aria-hidden="true">★</span> ${n}/5`;
  const rows=mlRows(ML_AC),g0=rows.findIndex(r=>r.gen),SEP=`<li class="mlsep">${g0<0?'Daarna: <b>oefenvluchten</b>, steeds moeilijker':'<b>Oefenvluchten</b> · steeds moeilijker'}</li>`;
  /* #88b */const sg=app.startGet(),BEG=app.isNieuw()&&!(sg.r&&sg.v)?'<li class="mlsep"><b>Beginnen</b> · mag je overslaan</li>'+[['tour','r','Rondleiding','De soorten luchtruim in 1 minuut'],['ev','v','Eerste vlucht','Sturen, klimmen, dalen en stilzetten']].map(([k,f,t,u])=>`<li class="${sg[f]?'pass':''}"><button data-start="${k}"><span class="mn">${sg[f]?'✓':'▸'}</span><span class="mt"><b>${t}</b><small>${u}</small></span><span class="ms">${sg[f]?'Gedaan':'▶'}</span></button></li>`).join(''):'';
  $('mlRows').innerHTML=BEG+`<li class="mlsep"><b>Missies</b> · ${app.MIS_PASS} van de 5 ⭐ opent de volgende</li>`/* testers 22 dec: kop boven elke groep, regel scrolt mee (liggend waren er maar 2 rijen te zien) */+rows.map((r,i)=>{
    const sub=r.state==='next'?`<span class="nx">Volgende</span> · ${r.n!==undefined?`nog ${app.MIS_PASS-r.n} ⭐ nodig om door te gaan`:mlEsc(r.goal||r.sub)}`/* #186: de grens van 4 ⭐ staat al in de kop; hier wat je leert */:mlEsc(r.sub)+(r.goal?`<span class="mg"> · ${mlEsc(r.goal)}</span>`:'');
    const lab=`${r.gen?'':r.nr+'. '}${r.title}, ${r.sub}. ${r.goal?r.goal+'. ':''}`+(r.state==='lock'?'Op slot: eerst de vorige met 4 van de 5 sterren.':r.state==='next'?'Volgende missie.'+(r.n!==undefined?` ${r.n} van 5 sterren.`:''):r.n!==undefined?`Gehaald, ${r.n} van 5 sterren.`:'Gehaald.');
    return (i===g0?SEP:'')+`<li class="${r.state}"><button data-mid="${r.id}" aria-label="${mlEsc(lab)}"${r.state==='lock'?' aria-disabled="true"':''}><span class="mn">${r.state==='lock'?LOCK:r.nr}</span><span class="mt"><b>${mlEsc(r.title)}</b><small>${sub}</small></span><span class="ms">${r.state==='lock'?'':r.state==='next'&&r.n===undefined?'▶':stars(r.n)||'✓'}</span></button></li>`;}).join('')+(g0<0?SEP:'');
  const nx=$('mlRows').querySelector('.next');if(nx)nx.scrollIntoView({block:'nearest'});}
function mlOpen(){ML_WAS=app.PAUSED;if(app.MODE==='fly')app.PAUSED=true;['panel','a11y','timePop'].forEach(id=>$(id).classList.add('hidden'));if(innerWidth<=700||app.MODE==='fly')$('info').style.display='none';
  ML_AC=app.MODE==='fly'||app.CHOSEN?app.VLIEG_KIST||app.ACTYPE:'glider';if(!app.misSeries(ML_AC).length)ML_AC='motor';$('mlDlg').hidden=false;mlRender();$('mlX').focus();if(app.MODE==='fly')app.hudTick();}
function mlClose(){if($('mlDlg').hidden)return;$('mlDlg').hidden=true;app.tilesProgress();}
document.addEventListener('click',e=>{if(e.target.closest('[data-mlopen]')){e.preventDefault();e.stopPropagation();mlOpen();}},true);
$('mlX').onclick=mlClose;$('mlDlg').addEventListener('click',e=>{if(e.target===$('mlDlg'))mlClose();});
document.querySelectorAll('#mlDlg [data-mlac]').forEach(b=>b.onclick=()=>{ML_AC=b.dataset.mlac;mlRender();});
$('mlRows').onclick=e=>{const s0=e.target.closest('[data-start]');if(s0){$('mlDlg').hidden=true;if(s0.dataset.start==='tour'){app.leaveWelcome();app.tourStart();}else{app.CHOICE='ev';document.querySelector(`#modal .acrow [data-ac=${ML_AC}]`).click();}return;}const b=e.target.closest('[data-mid]');if(!b||b.getAttribute('aria-disabled')==='true')return;
  app.PLAY_REQ={ac:ML_AC,id:b.dataset.mid};$('mlDlg').hidden=true;app.CHOICE='mis';app.PROBE.user=false;document.querySelector(`#modal .acrow [data-ac=${ML_AC}]`).click();};
addEventListener('keydown',e=>{if($('mlDlg').hidden)return;e.stopPropagation();/* geen sneltoetsen (spatie = ▶) achter het venster; Enter/spatie op een knop werkt gewoon */if(e.key==='Escape')mlClose();},true);
return {mlRows,misNextName,mlEsc,mlOpen};}
