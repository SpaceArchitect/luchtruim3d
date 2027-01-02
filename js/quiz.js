/* De quiz 'Waar ben ik?' (#54). QZ = de lopende quiz of les (null = geen), ook gebruikt door js/leslink.js; andere modules zetten hem met zetQZ().
   maakQuiz(app) hangt de knoppen eraan en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {fmtAlt,laagNaam} from 'app/gebied';
import {FT,gx0,gn0,gx1,gn1} from 'app/geo';
import {ico,lijn} from 'app/iconen';
import {CTRL,isMil,governing,needsClr,applies,rNu,rmzLive} from 'app/regels';

export let QZ=null;
export const zetQZ=v=>{QZ=v;};
export function maakQuiz(app){
const {scene,camera,CITYXY,TOWNXY,$,oneMenu,featsAt,inNL,setRelax,tweenCam,setMode,freeStop,freeLine,short}=app;
// ---------- "WAAR BEN IK?"-QUIZ (BACKLOG #29, Christian 23 nov, OPDRACHT-23nov §E) ----------
// Stilstaan op een plek en hoogte, luchtruim verborgen, alleen landschap en herkenningspunten. Meerkeuze; daarna komt het luchtruim terug met de uitleg.
// Eén waarheid: de antwoorden komen uit dezelfde functies als de sonde (featsAt/applies/governing/freeStop/freeLine). Score alleen lokaal (l3d_quiz, geen ID).
const QZ_N=10,QZ_ALTS=[1000,1500,2000,2500,3000,4500],QZ_LALTS=[1000,1500,2000],QZ_PASS=7,QZ_LV=['Niveau 1: CTR en verboden gebieden','Niveau 2: TMA-trappen en klassen','Niveau 3: TRA/TSA, RMZ en TMZ'];
/* #30: oplopende moeilijkheid. Niveau 1 = CTR/P/R (of niets) op lage hoogte; 2 = TMA/CTA beslist (trappen, klasse); 3 = ook 'wat moet je regelen' bij RMZ/TMZ/TRA/TSA.
   Antwoorden blijven uit dezelfde sondefuncties (applies/governing/freeStop); het niveau kiest alleen plekken en hoogtes. */
const qzLvl=()=>{try{return Math.min(3,Math.max(1,(JSON.parse(localStorage.getItem('l3d_quiz'))||{}).lvl||1));}catch(_){return 1;}};
const qzDecider=(col,alt)=>{const at=applies(col,alt);return at.find(f=>f.layer==='P')||at.find(f=>f.layer==='R')||governing(at)||null;};
const QZ_REGEL=['Niets extra: vrij luchtruim','📻 Radio: eerst oproepen (RMZ)','📡 Transponder aan (TMZ)','⚠ Militair gebied: check NOTAM/AUP'];
function qzRegel(col,alt){const at=applies(col,alt);if(needsClr(governing(at))||at.some(f=>['P','R','PJA','UAS','D','ATZ'].includes(f.layer)))return null;/* 24 dec: 'niets extra: vrij' in een paradropzone of ATZ */
  const k=[at.some(f=>f.layer==='RMZ'),at.some(f=>f.layer==='TMZ'),at.some(isMil)];if(at.some(f=>f.layer==='TSA'&&!isMil(f)))return null;const n=k.filter(Boolean).length;
  return n>1?null:n===0?QZ_REGEL[0]:QZ_REGEL[1+k.indexOf(true)];}
const qzWhere=(col,alt)=>{const at=applies(col,alt);return at.find(f=>f.layer==='P')||at.find(f=>f.layer==='R')||governing(at)||null;};
const qzName=f=>f?CTRL.includes(f.layer)?laagNaam(f)/* zelfde naam als in de sonde en op de kaart: 'Klasse D · Deelen CTR' */:short(f):'Klasse G (geen gecontroleerd luchtruim)';
const qzCeil=a=>a===null?`Hoger dan ${fmtAlt(app.CAP)}`:a<=0?'Nergens: al vanaf de grond':`Tot ${fmtAlt(a)}`;
/* les-link (Boyd 8 dec): één vraag voor één plek, hoogte en soort; ook de les uit een link bouwt hiermee (geen tweede waarheid). null = hier niet te stellen. */
function qzAsk(kind,x,n,col,alt,shuf,strict){
    if(kind==='waar'){const ok=qzWhere(col,alt),near=[];for(let k=0;k<8;k++){const b=k*Math.PI/4;for(const f of featsAt(x+Math.sin(b)*9,n+Math.cos(b)*9))if(['CTR','TMA','CTA','P','R'].includes(f.layer))near.push(f);}
      const alts=[...new Set([...col.filter(f=>['CTR','TMA','CTA','P','R'].includes(f.layer)),...near].filter(f=>f!==ok).map(qzName))].filter(s=>s!==qzName(ok));
      if(ok)alts.push(qzName(null));if(alts.length<2)return null;return {kind,ask:`Je vliegt hier op <b>${fmtAlt(alt)}</b>. In welk luchtruim zit je?`,good:qzName(ok),opts:shuf([qzName(ok),...shuf(alts).slice(0,3)])};}
    else if(kind==='klaring'){const f=qzWhere(col,alt),O=['Nee, geen klaring nodig','Geen klaring, wel eerst oproepen (RMZ)','Ja, eerst klaring vragen','Nee: hier mag je helemaal niet in'];
      /* issue 131 (Christian 10 dec): in een actieve RMZ was 'Nee, vrij' goed, maar je moet eerst tweezijdig radiocontact hebben (SERA.6005(a), AIP ENR 2.1) → eigen antwoord.
         Termen van de instructeur (ONTWERP-les-link): 'geen klaring nodig', 'je vliegt hier', 'klaring vereist'. */
      const rmz=applies(col,alt).some(r=>rmzLive(r)||r.ident==='EHAARTMZ'/* RTMZ boven zee: radio verplicht */);
      if(f&&f.layer==='R'&&rNu(f.ident)!==true)return null;/* actief via NOTAM of buiten de vaste tijden: geen eenduidig antwoord */
      const mg=f&&(f.layer==='P'||f.layer==='R'||f.cls==='A')?[]:applies(col,alt).filter(q=>q.layer==='TRA'||q.layer==='TSA');/* 25 dec: in een TRA was 'Nee, geen klaring nodig' goed, maar actief = verboden zonder toestemming (ENR 5.2). De vraag zegt nu dat je dat hebt nagekeken */
      const g=f&&(['P','R'].includes(f.layer)||f.cls==='A')?O[3]:/* 24 dec: klasse A gaf 'ja, eerst klaring vragen'; VFR mag daar nooit in (ENR 1.2 §3.1) */needsClr(f)?O[2]:rmz?O[1]:O[0];return {kind,ask:`Je vliegt hier op <b>${fmtAlt(alt)}</b>.${mg.length?` ${mg.map(q=>q.ident.replace(/^EH/,'')).join(' en ')}: niet actief (gecheckt).`:''} Is klaring vereist?`,good:g,opts:O.slice()};}
    else if(kind==='regel'){const g=qzRegel(col,alt);if(!g||(strict&&g===QZ_REGEL[0]))return null;
      return {kind,ask:`Je vliegt hier op <b>${fmtAlt(alt)}</b>, zonder klaring. Wat moet je regelen?`,good:g,opts:QZ_REGEL.slice()};}
    else{const st=freeStop(col),a=st?st.a:null,good=qzCeil(a),cand=new Set();for(const f of col){for(const h of [f.lo,f.hi])if(h>0&&h<app.CAP&&h!==a)cand.add(qzCeil(h));}
      for(const h of [1500,2500,3500,6500])if(h!==a)cand.add(qzCeil(h));if(a!==null&&a>0)cand.add(qzCeil(0));cand.delete(good);if(cand.size<2)return null;
      return {kind,ask:'Hoe hoog mag je hier vliegen zonder klaring?',good,opts:shuf([good,...shuf([...cand]).slice(0,3)])};}
}
function qzMake(rnd,lvl=1){const pool=[...CITYXY,...TOWNXY].filter(c=>inNL(c.x,c.n)&&c.x>gx0+3&&c.x<gx1-3&&c.n>gn0+3&&c.n<gn1-3),qs=[],used=new Set();
  const pick=a=>a[Math.floor(rnd()*a.length)],shuf=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(rnd()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
  const kinds=lvl>=3?['waar','regel','klaring','regel','plafond']:['waar','klaring','plafond'];
  for(let t=0;t<1500&&qs.length<QZ_N;t++){const c=pick(pool);if(used.has(c.nm))continue;const col=featsAt(c.x,c.n).filter(f=>f.layer!=='LFA'),kind=kinds[qs.length%kinds.length],alt=pick(lvl===1?QZ_LALTS:QZ_ALTS);
    const strict=t<1200;/* lukt het niveau niet binnen de pogingen, dan vult een gewone vraag aan (altijd 10 vragen) */
    if(strict&&kind!=='regel'){const st=kind==='plafond'?freeStop(col):null,f=kind==='plafond'?(st?qzDecider(col,st.a):null):qzDecider(col,alt),L=f?f.layer:null;
      if(lvl===1&&L&&!['CTR','P','R'].includes(L))continue;
      if(lvl===2&&!['TMA','CTA'].includes(L))continue;}
    const q=qzAsk(kind,c.x,c.n,col,alt,shuf,strict);if(!q)continue;
    used.add(c.nm);qs.push({...q,x:c.x,n:c.n,alt:kind==='plafond'?0:alt,place:c.nm});}
  return qs;}
function qzStart(){if(app.MODE!=='map')setMode('map');oneMenu('quiz');$('panel').classList.add('hidden');$('info').style.display='none';
  let s=(Date.now()^0x9e3779b9)>>>0;const rnd=()=>{s=(s+0x6D2B79F5)>>>0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};
  const lvl=qzLvl();QZ={qs:qzMake(rnd,lvl),lvl,i:0,score:0,relax0:app.RELAX,answered:false};if(!QZ.qs.length){QZ=null;return;}
  document.body.classList.add('quiz');$('quiz').classList.remove('hidden');qzShow();}
function qzDot(q){if(!QZ.dot){QZ.dot=new THREE.Mesh(new THREE.SphereGeometry(.3,16,12),new THREE.MeshBasicMaterial({color:0xff2fd6}));QZ.stick=new THREE.Mesh(new THREE.CylinderGeometry(.06,.06,1,6),new THREE.MeshBasicMaterial({color:0x1c2024}));scene.add(QZ.dot,QZ.stick);}
  /* Christian 4 dec: 'bij vraag 3 ben ik ineens de sonde kwijt': bij 'hoe hoog zonder klaring' (geen hoogte) was de stip verborgen. Nu altijd een stip; zonder hoogte
     staat hij op de grond met een paal tot de bovenkant van de kaart, zoals de sonde in kaartmodus (de vraag gaat over de hele kolom). */
  const y=Math.max(.3,q.alt*FT*app.EXAG),top=q.alt>0?y:app.CAP*FT*app.EXAG;QZ.dot.position.set(q.x,y,-q.n);QZ.dot.visible=true;QZ.stick.scale.y=top;QZ.stick.position.set(q.x,top/2,-q.n);QZ.stick.visible=true;}
function qzShow(){const q=QZ.qs[QZ.i];QZ.answered=false;setRelax(true);$('relaxChip').style.display='none';qzDot(q);
  $('quizTxt').innerHTML=`<small>${QZ.les?'Vraag':'Niveau '+QZ.lvl+' · vraag'} ${QZ.i+1}/${QZ.qs.length} · ${q.place} · ${app.TIMELABEL.replace(/^nu:\s*/,'')}</small><br>${q.ask}`;
  $('quizOpts').innerHTML=q.opts.map((o,k)=>`<button class="qopt" data-k="${k}">${lijn(o)}</button>`).join('');$('quizNext').hidden=true;$('quizWhy').innerHTML='';app.lesTop();
  /* Christian 4 dec ('sonde kwijt'): de stip moet in het vrije stuk tussen de knoppen bovenin en de quizkaart staan. Camera schuift evenwijdig aan het beeld
     (zelfde kijkrichting) zodat de stip daar midden in valt, op elke schermvorm. */
  const d=innerWidth<=700?15:11,top=Math.max(q.alt,1500)*FT*app.EXAG,P=QZ.dot.position.clone(),p1=new THREE.Vector3(q.x-d*.55,Math.max(top*1.8,d*.8),-(q.n-d)),
    dir=P.clone().sub(p1),D=dir.length();dir.normalize();const right=new THREE.Vector3().crossVectors(dir,new THREE.Vector3(0,1,0)).normalize(),up=new THREE.Vector3().crossVectors(right,dir);
  const cTop=$('quiz').getBoundingClientRect().top||innerHeight*.7,yc=1-2*((64+cTop)/2)/innerHeight,h=D*Math.tan(camera.fov*Math.PI/360),sh=up.multiplyScalar(-yc*h);
  tweenCam(p1.add(sh),P.clone().add(sh),1200);}
function qzAnswer(k){if(!QZ||QZ.answered)return;const q=QZ.qs[QZ.i],pick=q.opts[k],good=pick===q.good;QZ.answered=true;if(good)QZ.score++;if(QZ.les){QZ.les.res.push(good);(QZ.les.pick=QZ.les.pick||[]).push(pick);app.lesTop();}
  for(const b of $('quizOpts').querySelectorAll('.qopt')){const o=q.opts[+b.dataset.k];b.disabled=true;if(o===q.good)b.classList.add('good');else if(o===pick)b.classList.add('bad');}
  setRelax(QZ.relax0);if(!QZ.relax0)$('relaxChip').style.display='none';const col=featsAt(q.x,q.n).filter(f=>f.layer!=='LFA'),fl=freeLine(col,q.x,q.n,[]);
  $('quizWhy').innerHTML=`${good?'<b class="qverdict">✓ Goed.</b>':'<b class="qverdict">✗ Niet goed.</b> Het juiste antwoord: <b>'+q.good+'</b>.'} <span class="free ${fl.cls}">Sonde ${q.place}: ${fl.txt}</span><small>Vereenvoudigd; de AIP is leidend.</small>`;
  $('quizNext').hidden=false;$('quizNext').textContent=QZ.i===QZ.qs.length-1?'Uitslag ▶':'Volgende ▶';
  {const Q=$('quiz');if(Q.scrollHeight>Q.clientHeight+2)Q.scrollTop=Q.scrollHeight;}/* 2 jan (rondgang): op een kleine iPhone stonden uitslag en Volgende buiten beeld */
  {const w=$('quizWhy').querySelector('.free').getBoundingClientRect(),n=$('quizNext').getBoundingClientRect(),over=w.bottom-n.top;if(over>0&&w.right>n.left)$('quiz').scrollTop+=over+2;}/* 25 dec: bij een lange vraag schoof de plakkende knop over de uitleg */}
function qzNext(){if(!QZ)return;if(!QZ.answered)return;QZ.i++;if(QZ.i<QZ.qs.length){qzShow();return;}if(QZ.les){app.lesEnd();return;}
  let m={};try{m=JSON.parse(localStorage.getItem('l3d_quiz'))||{};}catch(_){}m.best=Math.max(m.best||0,QZ.score);m.rounds=(m.rounds||0)+1;const up=QZ.score>=QZ_PASS&&QZ.lvl<3;m.lvl=up?QZ.lvl+1:QZ.lvl;try{localStorage.setItem('l3d_quiz',JSON.stringify(m));}catch(_){}
  QZ.done=true;if(QZ.dot){QZ.dot.visible=QZ.stick.visible=false;}$('quizTxt').innerHTML=`<b>${QZ.score} van ${QZ.qs.length} goed.</b> Beste score: ${m.best}.<br>${up?`${ico('ok','li')} ${QZ_LV[QZ.lvl]} vrijgespeeld.`:QZ.lvl<3?`Haal ${QZ_PASS} goed voor het volgende niveau.`:'Hoogste niveau.'}`;$('quizOpts').innerHTML='<button class="qopt" id="quizAgain">Nog een ronde</button>';$('quizWhy').innerHTML='';$('quizNext').hidden=false;$('quizNext').textContent='Klaar ✓';
  $('quizAgain').onclick=qzStart;}
function qzStop(){if(!QZ)return;const r=QZ.relax0,les=QZ.les;if(QZ.dot){scene.remove(QZ.dot,QZ.stick);QZ.dot.geometry.dispose();QZ.stick.geometry.dispose();QZ.dot.material.dispose();QZ.stick.material.dispose();}
  QZ=null;$('quiz').classList.add('hidden');document.body.classList.remove('quiz');setRelax(r);if(les)app.lesRestore(les);}
$('btnQuiz').onclick=qzStart;$('quizStop').onclick=qzStop;$('quizNext').onclick=()=>{if(QZ&&QZ.done)qzStop();else qzNext();};
$('quizOpts').onclick=e=>{const b=e.target.closest('.qopt[data-k]');if(b)qzAnswer(+b.dataset.k);};
return {qzLvl,QZ_REGEL,qzRegel,qzWhere,qzAsk,qzMake,qzStart,qzShow,qzStop};}
