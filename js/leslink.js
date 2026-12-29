/* Lessen van een instructeur (#54): een les uit een link afspelen (in de quizkaart van js/quiz.js) en een les maken. LSM = de les die nu gemaakt wordt (null = geen).
   maakLes(app) hangt de knoppen eraan, start een les uit de link en geeft terug wat index.html nodig heeft. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {fmtAlt} from 'app/gebied';
import {LON0,LAT0,KX,KY,FT,proj,gx0,gn0,gx1,gn1} from 'app/geo';
import {lijn,klik} from 'app/iconen';
import {QZ,zetQZ} from 'app/quiz';
import {DAYS,localTime,hm} from 'app/tijd';

export let LSM=null;
let LM_MEM=null;
export function maakLes(app){
const {E2E,scene,camera,controls,CITYXY,TOWNXY,$,oneMenu,featsAt,inNL,applyTime,tweenCam,setMode,qzAsk,qzShow,qzStop}=app;
// ---------- LES-LINK (Boyd 8 dec; ontwerp en testplan: docs/ONTWERP-les-link.md) ----------
// Een instructeur deelt een link met 1–8 stops (plek, hoogte, soort vraag) rond zijn eigen veld; de leerling loopt ze af in de quizkaart.
// ?les=lon,lat,hoogte_ft,soort;…  soort: w = welk luchtruim, k = klaring nodig, p = hoe hoog zonder klaring, r = wat regelen · &tijd=<dag 0–6>-<uumm>[h] · &naam=<titel>
// De link bevat alleen plekken en soorten, nooit antwoorden: die komen uit qzAsk, dus uit dezelfde functies als de sonde. Geen server, niets opgeslagen (ook geen score).
const LES_MAX=8,LES_K={w:'waar',k:'klaring',p:'plafond',r:'regel'},LES_KTXT={waar:'welk luchtruim',klaring:'klaring nodig',plafond:'hoe hoog zonder klaring',regel:'wat regelen'};
const lesName=s=>s.replace(/[<>&"'`]/g,'').replace(/\s+/g,' ').trim().slice(0,40).replace(/[\uD800-\uDBFF]$/,'').trim();/* platte tekst; geen halve emoji (encodeURIComponent valt daarover) */
function lesParse(s){const u=new URLSearchParams(s),r=u.get('les');if(r===null)return null;const parts=r.split(';').filter(p=>p.trim()!=='');
  const all=parts.map(p=>{const c=p.split(','),lo=parseFloat(c[0]),la=parseFloat(c[1]);if(c.length<2||!isFinite(lo)||!isFinite(la)||Math.abs(lo)>180||Math.abs(la)>90)return null;
    const [x,n]=proj(lo,la);if(!inNL(x,n)||x<=gx0+3||x>=gx1-3||n<=gn0+3||n>=gn1-3)return null;const a=parseFloat(c[2]);
    return {x,n,alt:isFinite(a)?Math.min(9500,Math.max(500,Math.round(a/100)*100)):2000,kind:LES_K[(c[3]||'').trim()]||'waar'};});
  const stops=all.filter(Boolean).slice(0,LES_MAX),m=/^([0-6])-?(\d\d)(\d\d)(h?)$/.exec(u.get('tijd')||'');
  return {raw:r,stops,dropped:parts.length-stops.length,time:m&&+m[2]<24&&+m[3]<60?{dow:+m[1],min:+m[2]*60+ +m[3],hol:!!m[4]}:null,name:lesName(u.get('naam')||'')};}
function lesPlace(x,n){let b=null,d=1e9;for(const k of CITYXY){const e=Math.hypot(k.x-x,k.n-n);if(e<d){d=e;b=k;}}for(const k of TOWNXY){const e=Math.hypot(k.x-x,k.n-n);if(e<d){d=e;b=k;}}return b?(d>2?'bij ':'')+b.nm:'deze plek';}
function lesMake(L){let s=2166136261;for(let i=0;i<L.raw.length;i++)s=Math.imul(s^L.raw.charCodeAt(i),16777619)>>>0;/* zelfde link = zelfde volgorde van de antwoorden, voor elke leerling */
  const rnd=()=>{s=(s+0x6D2B79F5)>>>0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;},shuf=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(rnd()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
  return L.stops.map(p=>{const col=featsAt(p.x,p.n).filter(f=>f.layer!=='LFA'),q=qzAsk(p.kind,p.x,p.n,col,p.alt,shuf,false)||qzAsk('klaring',p.x,p.n,col,p.alt,shuf,false);/* soort hier niet te stellen (bv. te weinig afleiders) → 'klaring nodig?' kan altijd */
    return {...q,x:p.x,n:p.n,alt:q.kind==='plafond'?0:p.alt,place:lesPlace(p.x,p.n)};});}
function lesStart(L=LES_Q){if(!L)return;if(QZ)qzStop();if(app.MODE!=='map')setMode('map');oneMenu('quiz');$('panel').classList.add('hidden');$('info').style.display='none';
  const time0={m:app.TIMEMODE,c:app.CUSTOM};if(L.time&&L.stops.length){app.CUSTOM={...L.time};app.TIMEMODE='custom';applyTime();}
  zetQZ({qs:L.stops.length?lesMake(L):[],lvl:0,i:0,score:0,relax0:app.RELAX,answered:false,les:{L,res:[],time0}});
  document.body.classList.add('quiz');$('quiz').classList.remove('hidden');$('quiz').setAttribute('aria-label','Les');$('quiz').classList.add('les');$('quiz').querySelector('.qtop span').textContent=L.name?'Les: '+L.name:'Les van je instructeur';
  if(!QZ.qs.length){QZ.done=true;$('quizTxt').innerHTML='<b>Deze les-link klopt niet.</b> Er staat geen geldige plek in Nederland in. Vraag je instructeur om een nieuwe link.';$('quizOpts').innerHTML='';$('quizWhy').innerHTML='';$('quizNext').hidden=false;$('quizNext').textContent='Sluiten';return;}
  qzShow();}
function lesEnd(){QZ.done=true;lesTop();if(QZ.dot)QZ.dot.visible=QZ.stick.visible=false;const n=QZ.qs.length,R=QZ.les.res,d=QZ.les.L.dropped;
  $('quizTxt').innerHTML=`<b>${QZ.score} van ${n} goed.</b><ol class="lesres">${QZ.qs.map((q,i)=>`<li>${R[i]?'✓ goed':'✗ fout'} · ${q.place} · ${LES_KTXT[q.kind]}${R[i]?'':': <b>'+q.good+'</b>'+(QZ.les.pick&&QZ.les.pick[i]?' <small>(jij koos: '+QZ.les.pick[i]+')</small>':'')}</li>`).join('')}</ol><small>${d>0?`Let op: ${d} ${d===1?'plek':'plekken'} uit de link ${d===1?'is':'zijn'} overgeslagen. `:''}Vereenvoudigd; de AIP is leidend.</small>`;$('quiz').classList.add('lesend');$('quiz').scrollTop=0;
  /* 'Nog een keer' naast 'Klaar' in de bestaande knoppenrij: de uitslag blijft zo ook liggend en op de kleine iPhone in beeld */
  $('quizOpts').innerHTML='';$('quizWhy').innerHTML='';$('quizNext').hidden=false;$('quizNext').textContent='Klaar ✓';$('quiz').querySelector('.tourbtns span').innerHTML='<button class="xsbtn" id="quizAgain">Opnieuw</button><button class="xsbtn" id="lesShare">Deel uitslag</button>';$('quizAgain').onclick=()=>lesStart(QZ.les.L);$('lesShare').onclick=e=>lesShare(e.currentTarget);}
/* #104 (Christian 8 dec): 'Aanpassen' op elke les: opent de lesmaker met deze plekken. Alleen bij de eerste vraag (de instructeur hoeft de les niet af te maken) en bij de
   uitslag, waar hij de plaats van 'Stop' inneemt ('Klaar' doet daar hetzelfde): geen knop erbij tijdens het antwoorden. */
function lesTop(){const les=QZ&&QZ.les&&QZ.qs.length,end=!!(les&&QZ.done),on=!!(les&&(end||(QZ.i===0&&!QZ.answered)));let b=$('lesEdit');
  if(!b){if(!on)return;b=document.createElement('button');b.id='lesEdit';b.className='xsbtn';b.textContent='Aanpassen';b.setAttribute('aria-label','Deze les aanpassen in de lesmaker');b.onclick=()=>{if(QZ&&QZ.les)lmOpen(QZ.les.L);};$('quizStop').before(b);}
  b.hidden=!on;$('quizStop').hidden=end;}
/* de leerling deelt zelf zijn uitslag (deelmenu van de telefoon of klembord): geen server, geen naam, alleen tekst die hij zelf verstuurt */
function lesResultText(){const L=QZ.les.L,R=QZ.les.res;return `Les${L.name?' "'+L.name+'"':''} op luchtruim3d.nl: ${QZ.score} van ${QZ.qs.length} goed\n`+QZ.qs.map((q,i)=>`${i+1}. ${R[i]?'goed':'fout'} · ${q.place} · ${LES_KTXT[q.kind]}`).join('\n');}
function lesShare(b){const t=lesResultText(),done=()=>{b.textContent='Gekopieerd ✓';setTimeout(()=>{if(b.isConnected)b.textContent='Deel uitslag';},2000);},copy=()=>{try{navigator.clipboard.writeText(t).then(done,()=>prompt('Uitslag',t));}catch(_){prompt('Uitslag',t);}};
  if(navigator.share&&!E2E)navigator.share({text:t}).catch(e=>{if(e&&e.name!=='AbortError')copy();});else copy();}
function lesRestore(les){lesTop();$('quiz').classList.remove('lesend','les');$('quiz').querySelector('.tourbtns span').innerHTML='';$('quiz').setAttribute('aria-label','Waar ben ik?');$('quiz').querySelector('.qtop span').innerHTML=lijn('❓ Waar ben ik?');if(app.TIMEMODE!==les.time0.m||app.CUSTOM!==les.time0.c){app.CUSTOM=les.time0.c;app.TIMEMODE=les.time0.m;applyTime();}}
// ---------- LES-LINK deel 2: les maken (Boyd 8 dec; docs/ONTWERP-les-link.md) ----------
// De instructeur tikt plekken aan op de kaart en kiest per plek een hoogte en een soort vraag. De kaart toont wat de leerling te zien krijgt en wat de sonde
// als goed antwoord geeft (zelfde qzAsk). Er wordt niets verstuurd.
// #104 'Mijn lessen': elke les bewaart zichzelf, alleen op dit apparaat (localStorage l3d_lessen = [{t: gemaakt, q: '?les=…'}]). We bewaren de link zelf, dus bewaard = gedeeld
// en lesParse keurt ook een beschadigde opslag. Lukt opslaan niet (privévenster), dan blijft de lijst in het geheugen en zegt de lesmaker dat.
const LM_KEY='l3d_lessen';const LSM_ALTS=[500,1000,1500,2000,2500,3000,3500,4500,5500,6500,7500,8500,9500],LSM_MAT={stick:new THREE.MeshBasicMaterial({color:0x1c2024,transparent:true,depthWrite:false})},LSM_KOPT=[['w','Welk luchtruim?'],['k','Klaring nodig?'],['p','Hoe hoog zonder klaring?'],['r','Wat moet je regelen?']];
const lmStep=(a,up)=>up?LSM_ALTS.find(h=>h>a):LSM_ALTS.filter(h=>h<a).pop();/* een link mag elke 100 ft hebben (bv. 1200): dan naar de eerstvolgende stap */
const lmSnap=(x,n)=>proj(+(x/KX+LON0).toFixed(4),+(n/KY+LAT0).toFixed(4));/* op linkprecisie: wat de instructeur ziet = wat de leerling krijgt */
function lesLinkUrl(M=LSM){const t=localTime(),q=M.stops.map(p=>(p.x/KX+LON0).toFixed(4)+','+(p.n/KY+LAT0).toFixed(4)+','+p.alt+','+p.k).join(';');
  return location.origin+location.pathname+'?les='+q+(M.useTime?'&tijd='+t.dow+'-'+hm(t.min).replace(':','')+(t.hol?'h':''):'')+(lesName(M.name)?'&naam='+encodeURIComponent(lesName(M.name)):'');}
function lmEl(){let e=$('lesMk');if(!e){e=document.createElement('div');e.id='lesMk';e.className='hidden';e.setAttribute('role','dialog');e.setAttribute('aria-label','Les maken');document.body.appendChild(e);
    e.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b||!LSM)return;const s=LSM.stops[LSM.sel];if(b.id!=='lmDel'&&b.id!=='lmUndo'){LSM.undo=null;LSM.msg='';}
      if(b.dataset.t||b.dataset.w){const o=lmAll().find(o=>o.t===+(b.dataset.t||b.dataset.w));LSM.undoL=null;if(!o){lmRender();return;}
        if(b.dataset.t){lmLoad(o.L,o.t);const c=e.querySelector('.lmchip');if(c)c.focus();}else{lmPut(lmAll().filter(x=>x.t!==o.t));LSM.undoL=o;LSM.msg='Les gewist.';lmRender();$('lmUndo').focus();}return;}
      if(b.id==='lmUndo'&&LSM.undoL){lmPut([LSM.undoL,...lmAll()]);LSM.undoL=null;LSM.msg='';lmRender();return;}
      if(b.id==='lmList'){lmSwap(lmBlank());lmRender();const f=e.querySelector('.lmopen');if(f)f.focus();return;}
      if(b.id==='lmClose')lmClose();else if(b.dataset.i!==undefined){LSM.sel=+b.dataset.i;lmFly();lmRender();}
      else if(b.id==='lmDel'&&s){LSM.undo={s,i:LSM.sel};LSM.msg=`Plek ${LSM.sel+1} gewist.`;LSM.stops.splice(LSM.sel,1);LSM.sel=Math.min(LSM.sel,LSM.stops.length-1);if(!LSM.stops.length&&LSM.t){lmPut(lmAll().filter(o=>o.t!==LSM.t));LSM.q='';}/* laatste plek weg = les weg; Terugzetten bewaart hem weer */lmRender();if($('lmUndo'))$('lmUndo').focus();return;}
      else if(b.id==='lmUndo'&&LSM.undo){LSM.stops.splice(LSM.undo.i,0,LSM.undo.s);LSM.sel=LSM.undo.i;LSM.undo=null;LSM.msg='';lmRender();return;}
      else if((b.id==='lmUp'||b.id==='lmDn')&&s){const h=lmStep(s.alt,b.id==='lmUp');if(h){s.alt=h;lmRender();$(b.id).focus();}}
      else if(b.id==='lmTry'&&LSM.stops.length){lmSave(true);const L=lesParse(lmQ(LSM));lmClose();lesStart(L);}
      else if(b.id==='lmShare'||b.id==='lmBack'){LSM.share=b.id==='lmShare';LSM.msg='';lmRender();$(LSM.share?'lmCopy':'lmShare').focus();}
      else if(b.id==='lmCopy'&&LSM.stops.length)lmCopy(b);});
    e.addEventListener('change',ev=>{if(!LSM)return;const t=ev.target,s=LSM.stops[LSM.sel];if(t.id==='lmKind'&&s){s.k=t.value;lmRender();$('lmKind').focus();}else if(t.id==='lmTime'){LSM.useTime=t.checked;lmSave();}});
    e.addEventListener('input',ev=>{if(LSM&&ev.target.id==='lmName'){LSM.name=ev.target.value;lmSave();}});}
  return e;}
const lmBlank=()=>({stops:[],sel:-1,name:'',useTime:false,objs:[],msg:'',share:false,t:0,q:''}),lmQ=M=>lesLinkUrl(M).replace(/^[^?]*/,'');
function lmAll(){let a=LM_MEM;if(!a){try{a=JSON.parse(localStorage.getItem(LM_KEY)||'[]');}catch(_){a=[];}}
  return (Array.isArray(a)?a:[]).filter(o=>o&&typeof o.q==='string'&&o.t>0).map(o=>({t:+o.t,q:o.q,L:lesParse(o.q)})).filter(o=>o.L&&o.L.stops.length);}
function lmPut(a){a=a.map(o=>({t:o.t,q:o.q}));try{localStorage.setItem(LM_KEY,JSON.stringify(a));LM_MEM=null;}catch(_){LM_MEM=a;}}
/* na elke wijziging; leest de lijst eerst opnieuw (tweede tabblad). Een les uit een link komt pas in de lijst als je er iets aan verandert, hem test of de link kopieert (force). */
function lmSave(force){const M=LSM;if(!M||!M.stops.length)return;const q=lmQ(M);if(q===M.q&&(M.t||!force))return;const a=lmAll();M.t=M.t||Math.max(Date.now(),...a.map(o=>o.t+1));M.q=q;lmPut([{t:M.t,q},...a.filter(o=>o.t!==M.t)]);}
/* een les met een vaste tijd zet de klok op die tijd; bij het verlaten gaat hij terug, tenzij de instructeur zelf een andere tijd koos */
function lmSwap(M){const o=LSM;LSM=null;if(o&&o.setC&&app.TIMEMODE==='custom'&&app.CUSTOM===o.setC){app.CUSTOM=o.time0.c;app.TIMEMODE=o.time0.m;applyTime();}if(M&&o)M.objs=o.objs;LSM=M;}
function lmLoad(L,t){const M=lmBlank();M.stops=L.stops.map(p=>{const [x,n]=lmSnap(p.x,p.n);return {x,n,alt:p.alt,k:Object.keys(LES_K).find(k=>LES_K[k]===p.kind)};});M.sel=0;M.name=L.name;M.useTime=!!L.time;lmSwap(M);
  if(L.time){M.time0={m:app.TIMEMODE,c:app.CUSTOM};M.setC=app.CUSTOM={...L.time};app.TIMEMODE='custom';}
  M.q=lmQ(M);const own=t?null:lmAll().find(o=>o.q===M.q);M.t=t||(own?own.t:0);if(L.dropped)M.msg=`${L.dropped} ${L.dropped===1?'plek':'plekken'} uit de link overgeslagen.`;
  if(L.time)applyTime();lmRender();lmFly();}
function lmOpen(L){if(LSM)lmClose();if(app.MODE!=='map')setMode('map');oneMenu('lesMk');$('panel').classList.add('hidden');$('info').style.display='none';LSM=lmBlank();
  document.body.classList.add('lesmk');lmEl().classList.remove('hidden');if(L)lmLoad(L);else lmRender();lmLoop();}
function lmClose(){if(!LSM)return;lm3D(true);lmSwap(null);$('lesMk').classList.add('hidden');document.body.classList.remove('lesmk');}
function lmListHtml(a){return `<p class="lmhint">Nieuwe les: tik op de kaart. Of open er een:</p><div class="lmlist" role="group" aria-label="Mijn lessen">${a.map(o=>{const L=o.L,nm=L.name||'Les bij '+lesPlace(L.stops[0].x,L.stops[0].n).replace(/^bij /,''),k=L.stops.length;
    return `<div class="lmles"><button class="lmopen" data-t="${o.t}"><b>${nm}</b><span>${k} ${k===1?'plek':'plekken'}${L.time?' · '+DAYS[L.time.dow]+' '+hm(L.time.min)+(L.time.hol?' feestdag':''):''}</span></button><button class="xsbtn sec" data-w="${o.t}" aria-label="${nm} wissen">Wis</button></div>`;}).join('')}</div>`+
    (LSM.msg&&!LM_MEM?'':`<p class="lmhint lmsub">${LM_MEM?'Bewaren lukt niet in deze browser: kopieer de link van je les.':'Alleen op dit apparaat bewaard.'}</p>`);}
function lmAdd(x,n){[x,n]=lmSnap(x,n);LSM.msg='';LSM.undo=LSM.undoL=null;if(!LSM.stops.length)Object.assign(LSM,{t:0,q:'',name:'',useTime:false});/* eerste plek = nieuwe les */LSM.share=false;if(LSM.stops.length>=LES_MAX)LSM.msg=`Een les heeft maximaal ${LES_MAX} plekken.`;else if(!inNL(x,n)||x<=gx0+3||x>=gx1-3||n<=gn0+3||n>=gn1-3)LSM.msg='Kies een plek in Nederland.';
  else{const prev=LSM.stops[LSM.stops.length-1];LSM.stops.push({x,n,alt:prev?prev.alt:1500,k:prev?prev.k:'w'});LSM.sel=LSM.stops.length-1;}lmRender();}
function lmFly(){const s=LSM.stops[LSM.sel];if(!s)return;const d=controls.target.clone().sub(camera.position),D=d.length(),dir=d.clone().normalize(),T=new THREE.Vector3(s.x,0,-s.n),r=$('lesMk').getBoundingClientRect(),side=r.right<innerWidth*.6;
  /* schuif evenwijdig aan het beeld zodat de plek midden in het vrije stuk valt: naast de lesmaker (liggend) of erboven */
  const cx=side?(r.right+innerWidth)/2:innerWidth/2,cy=side?innerHeight/2:(64+r.top)/2,h=D*Math.tan(camera.fov*Math.PI/360),right=new THREE.Vector3().crossVectors(dir,new THREE.Vector3(0,1,0)).normalize(),up=new THREE.Vector3().crossVectors(right,dir),
    sh=right.multiplyScalar(-(2*cx/innerWidth-1)*h*camera.aspect).add(up.multiplyScalar((2*cy/innerHeight-1)*h));tweenCam(T.clone().sub(d).add(sh),T.clone().add(sh),700);}
/* genummerde stippen als DOM-chips bóven de labels (een stip in WebGL verdwijnt achter de luchtruimlabels, juist waar het interessant is); cijfer + kleur + rand voor de gekozen plek.
   Eigen lus van hooguit 8 projecties per frame, alleen zolang de lesmaker open is (nooit tijdens het vliegen). Palen in 3D alleen opnieuw gemaakt bij een wijziging. */
function lm3D(clear){for(const m of LSM.objs){scene.remove(m);m.geometry.dispose();}LSM.objs=[];let c=$('lesPins');if(clear){if(c)c.remove();return;}
  if(!c){c=document.createElement('div');c.id='lesPins';c.setAttribute('aria-hidden','true');document.body.appendChild(c);}
  c.innerHTML=LSM.stops.map((s,i)=>`<span class="lespin${i===LSM.sel?' sel':''}">${i+1}</span>`).join('');
  LSM.stops.forEach(s=>{const top=s.k==='p'?app.CAP*FT*app.EXAG:Math.max(.3,s.alt*FT*app.EXAG),st=new THREE.Mesh(new THREE.CylinderGeometry(.08,.08,1,6),LSM_MAT.stick);s.top=top;st.renderOrder=49;st.scale.y=top;st.position.set(s.x,top/2,-s.n);scene.add(st);LSM.objs.push(st);});lmPins();}
const LSM_V=new THREE.Vector3();
function lmPins(){const c=$('lesPins');if(!LSM||!c)return;LSM.stops.forEach((s,i)=>{const e=c.children[i];if(!e)return;LSM_V.set(s.x,s.top,-s.n).project(camera);e.style.display=LSM_V.z<1&&Math.abs(LSM_V.x)<1&&LSM_V.y>-1&&(1-LSM_V.y)/2*innerHeight>72?'':'none';/* niet over de bovenbalk */e.style.transform=`translate(${((LSM_V.x+1)/2*innerWidth).toFixed(1)}px,${((1-LSM_V.y)/2*innerHeight).toFixed(1)}px) translate(-50%,-50%)`;});}
function lmLoop(){if(!LSM)return;lmPins();requestAnimationFrame(lmLoop);}
function lmPreview(s){const col=featsAt(s.x,s.n).filter(f=>f.layer!=='LFA'),id=a=>a,kind=LES_K[s.k],q=qzAsk(kind,s.x,s.n,col,s.alt,id,false),q2=q||qzAsk('klaring',s.x,s.n,col,s.alt,id,false);return {q:q2,fallback:!q};}
function lmRender(){const e=lmEl(),n=LSM.stops.length,s=LSM.stops[LSM.sel],t=localTime(),tl=t.label.replace(/^nu:\s*/,'');lmSave();lm3D();const mine=n?[]:lmAll();
  const chips=n?`<div class="lmchips" role="group" aria-label="Plekken in deze les">${LSM.stops.map((p,i)=>`<button class="lmchip" data-i="${i}" aria-pressed="${i===LSM.sel}" aria-label="Plek ${i+1}: ${lesPlace(p.x,p.n)}">${i+1}</button>`).join('')}</div>${n<LES_MAX?'<span class="lmadd">+ tik op de kaart</span>':''}`:`<span>${mine.length?'Mijn lessen':'Les maken'}</span>`;
  let h=`<div class="qtop">${LSM.share?'<span>Les delen</span><button id="lmList" class="xsbtn sec">Mijn lessen</button>':chips+'<button id="lmClose" class="xsbtn sec">Sluiten</button>'}</div>`;
  if(LSM.msg)h+=`<p class="lmhint" role="status"><b>${LSM.msg}</b>${LSM.undo||LSM.undoL?' <button id="lmUndo" class="xsbtn sec">Terugzetten</button>':''}</p>`;
  if(mine.length)h+=lmListHtml(mine);
  else if(!n)h+=`<p class="lmhint">Tik op de kaart waar je leerling moet nadenken, bijvoorbeeld bij je eigen veld. Per plek kies je een hoogte en een vraag. Het antwoord komt uit de sonde.</p>`;
  else if(LSM.share)h+=`<div class="lmrow"><input type="text" id="lmName" maxlength="40" placeholder="Naam van de les (mag leeg)" aria-label="Naam van de les" value="${LSM.name.replace(/[<>&"']/g,'')}"></div>`+
      `<label class="lmtime"><input type="checkbox" id="lmTime"${LSM.useTime?' checked':''}><span>Vast op <b>${tl}</b> <span class="lmsub">· andere tijd: klok linksboven</span></span></label><p class="lmhint lmsub">Later aangepast? Deel dan de nieuwe link.</p>`+
      `<div class="tourbtns"><button id="lmBack" class="xsbtn sec" aria-label="Terug naar de plekken">◀<span class="lmw"> Terug</span></button><span class="lmend"><button id="lmTry" class="xsbtn sec">Test de les</button><button id="lmCopy" class="xsbtn">Link kopiëren</button></span></div>`;
  else{if(s){const P=lmPreview(s),isP=s.k==='p';
      h+=`<div class="lmrow"><select id="lmKind" aria-label="Soort vraag bij plek ${LSM.sel+1}">${LSM_KOPT.map(([k,tx])=>`<option value="${k}"${k===s.k?' selected':''}>${tx}</option>`).join('')}</select>`+
        (isP?'':`<span class="lmstep"><button id="lmDn" class="xsbtn" aria-label="Lager"${lmStep(s.alt,false)?'':' disabled'}>−</button><span class="lmalt" aria-live="polite">${fmtAlt(s.alt)}</span><button id="lmUp" class="xsbtn" aria-label="Hoger"${lmStep(s.alt,true)?'':' disabled'}>+</button></span>`)+
        `</div>`+
        (LSM.msg?'':`<div class="lmprev"><b>${LSM.sel+1} · ${lesPlace(s.x,s.n)}</b>${P.fallback?` · deze vraag kan hier niet. De leerling krijgt: ${P.q.ask.replace(/<[^>]+>/g,'')}`:''}<br>Goed antwoord op ${tl}: <b class="lmgood">${P.q.good}</b></div>`);}
    h+=`<div class="tourbtns">${s?`<button id="lmDel" class="xsbtn sec" aria-label="Plek ${LSM.sel+1} wissen">Wis plek</button>`:'<span></span>'}<button id="lmShare" class="xsbtn">Delen ▶</button></div>`;}
  const foc=document.activeElement&&document.activeElement.id==='lmName',pos=foc?document.activeElement.selectionStart:0;e.innerHTML=klik(h);if(foc&&$('lmName')){$('lmName').focus();$('lmName').setSelectionRange(pos,pos);}}
function lmCopy(b){lmSave(true);const u=lesLinkUrl(),done=()=>{b.textContent='Gekopieerd ✓';setTimeout(()=>{if(b.isConnected)b.textContent='Link kopiëren';},2000);},fb=()=>{prompt('Link naar deze les',u);};try{navigator.clipboard.writeText(u).then(done,fb);}catch(_){fb();}}
$('btnLesMk').onclick=()=>lmOpen();
const LES_Q=lesParse(location.search);
function lesFromUrl(){if(!LES_Q)return;if(app.GATE&&app.GATE.on){setTimeout(lesFromUrl,200);return;}const b=document.querySelector('#modal [data-ac=map]');if(b&&document.body.classList.contains('welcome')){b.click();setTimeout(()=>lesStart(),1000);}else lesStart();}/* zoals rbFromUrl: na de kaartknop draait setView nog 0,9 s */
if(LES_Q)setTimeout(lesFromUrl,300);
return {lesParse,lesMake,lesStart,lesEnd,lesTop,lesResultText,lesRestore,lesLinkUrl,lmOpen,lmClose,lmAdd,lmRender,LES_Q};}
