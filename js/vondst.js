/* Vondsten (easter eggs; uit index.html gehaald met #54): het Token Monster en de sombrero.
   maakVondsten(app) zet de luisteraars klaar en geeft sombAttach (bij het laden) en sombTick (elk beeld) terug. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {maakSombrero} from 'app/toestellen';

export function maakVondsten(app){
const {$}=app;
/* Easter egg (Boyd 8 dec): 'oreo' typen, of 5× snel tikken op de makersregel (⚙ › Over), en het Token Monster vliegt over met een reclamesleep van koekjes,
   draait een looping en snoept de laatste op. Puur DOM/SVG, pas gebouwd bij de trigger en daarna weer weg: geen invloed op het luchtruim, de 3D-scène of de fps. Geen knop. */
(function(){let buf='',taps=[],busy=null;const T=11000,L0=3300,L1=5900,R=72,P0=[672,76],TAIL=[-76,-2],MOUTH=[-6,-34],CK0=[40,94];
  function egg(){if(busy)return busy;const rm=matchMedia('(prefers-reduced-motion: reduce)').matches;
    if(!$('eggCss')){const s=document.createElement('style');s.id='eggCss';s.textContent=
      '#egg{position:fixed;left:0;top:22vh;transform:translateX(-100%);width:clamp(420px,62vw,760px);z-index:250;pointer-events:none;animation:eggFly 11s linear forwards}'+
      '#egg svg{display:block;width:100%;height:auto;overflow:visible;animation:eggBob 1.6s ease-in-out infinite}'+
      '#egg .ck{animation:eggCk 1.1s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 0}#egg .pr{animation:eggPr .12s linear infinite;transform-box:fill-box;transform-origin:50% 50%}'+
      '#egg .wb{animation:eggWb .9s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 50%}#egg .bl{animation:eggBl 2.7s linear infinite;transform-box:fill-box;transform-origin:50% 50%}'+
      '#egg .bb{opacity:0;animation:eggBb 11s linear forwards}'+
      '@keyframes eggFly{from{opacity:1}to{opacity:1}}@keyframes eggBob{50%{transform:translateY(7px)}}'+
      '@keyframes eggCk{0%,100%{transform:rotate(-9deg)}50%{transform:translateY(4px) rotate(9deg)}}@keyframes eggPr{50%{transform:scaleY(.15)}}'+
      '@keyframes eggWb{from{transform:rotate(-5deg) translateY(-2px)}to{transform:rotate(4deg) translateY(3px)}}@keyframes eggBl{0%,88%,100%{transform:scaleY(1)}93%{transform:scaleY(.08)}}'+
      '@keyframes eggBb{0%,55%{opacity:0}57%,72%{opacity:1}75%,100%{opacity:0}}'+
      '#egg.still{left:50%;transform:translateX(-50%);animation:eggStill 5s linear forwards}@keyframes eggStill{0%,90%{opacity:1}to{opacity:0}}#egg.still *{animation:none!important}#egg.still .bb{opacity:1}';
      document.head.appendChild(s);}
    const ck=(x,i)=>`<g id="eggCk${i}"><g class="ck" style="animation-delay:${-i*.13}s"><line x1="${x}" y1="70" x2="${x}" y2="78" stroke="#7a6a5a" stroke-width="1.5"/>`+
      `<circle cx="${x}" cy="102" r="20" fill="#1f1510"/><circle cx="${x}" cy="98" r="20" fill="#f6f1e7"/>`+
      `<circle cx="${x}" cy="94" r="20" fill="#2e211a"/><circle cx="${x}" cy="94" r="14" fill="none" stroke="#4d3a2d" stroke-width="2" stroke-dasharray="3 3"/>`+
      `<circle cx="${x}" cy="94" r="5" fill="none" stroke="#4d3a2d" stroke-width="2"/></g></g>`;
    let cks='';for(let i=0;i<9;i++)cks+=ck(40+i*55,i);
    let fur='';for(let i=0;i<36;i++){const a=i/36*2*Math.PI,r=i%2?27:31;fur+=(i?'L':'M')+(r*Math.sin(a)).toFixed(1)+' '+(-r*Math.cos(a)).toFixed(1);}
    const d=document.createElement('div');d.id='egg';d.setAttribute('role','img');
    d.setAttribute('aria-label','Het Token Monster vliegt over met een reclamesleep van koekjes, draait een looping en snoept de laatste op. OM NOM NOM, over!');
    /* Eigen figuur: een blauwe harige munt met horentjes, vliegbril en tanden (geen bestaand personage). Vliegtuig lokaal rond (0,0). */
    d.innerHTML=`<svg viewBox="0 -150 780 300" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<path id="eggRope" d="" fill="none" stroke="#7a6a5a" stroke-width="1.8"/>${cks}
<g id="eggPl" transform="translate(${P0})"><g class="wb">
 <path d="M-20 -26 q -30 2 -50 -10 q 18 16 46 20 z" fill="#D55E00"/>
 <path d="M-76 -2 L-68 -36 L-50 -36 L-40 -6 Z" fill="#D55E00" stroke="#8a3a00" stroke-width="2"/>
 <g transform="translate(-8,-36)">
  <path d="M-14 -24 l-6 -14 l12 8 z M14 -24 l6 -14 l-12 8 z" fill="#f2e6c8" stroke="#8a7a50" stroke-width="1.2"/>
  <path d="${fur}Z" fill="#2F7FD8" stroke="#1d4f8c" stroke-width="2" stroke-linejoin="round"/>
  <circle r="21" fill="none" stroke="#9cc7f5" stroke-width="1.5" stroke-dasharray="2 3"/>
  <text y="22" text-anchor="middle" font-size="6.5" font-weight="700" fill="#cfe4fb" font-family="system-ui,sans-serif">TOKEN</text>
  <path d="M-30 -15 Q 0 -20 30 -15 L30 -7 Q 0 -12 -30 -7 Z" fill="#6b4a2b" stroke="#3f2a16" stroke-width="1"/><rect x="24" y="-15" width="5" height="8" fill="none" stroke="#c9a24a" stroke-width="1.5"/>
  <circle cx="-10" cy="-10" r="10" fill="#d9eefc" fill-opacity=".75" stroke="#b8862b" stroke-width="4"/><circle cx="10" cy="-10" r="10" fill="#d9eefc" fill-opacity=".75" stroke="#b8862b" stroke-width="4"/>
  <circle cx="-10" cy="-10" r="12" fill="none" stroke="#6b4a2b" stroke-width="1.2"/><circle cx="10" cy="-10" r="12" fill="none" stroke="#6b4a2b" stroke-width="1.2"/><path d="M-1 -12 q 1 -3 2 0" fill="none" stroke="#b8862b" stroke-width="3"/>
  <g class="bl"><circle cx="-8" cy="-9" r="3.8" fill="#111"/><circle cx="12" cy="-9" r="3.8" fill="#111"/><circle cx="-7" cy="-10.5" r="1.2" fill="#fff"/><circle cx="13" cy="-10.5" r="1.2" fill="#fff"/></g><path d="M-16 -14 q 3 -4 7 -4 M4 -14 q 3 -4 7 -4" fill="none" stroke="#fff" stroke-width="1.8" opacity=".8"/>
  <path d="M-15 3 q 15 18 30 0 z" fill="#3a0d0d"/><path d="M-12 4 l3 4 l3 -4 l3 4 l3 -4 l3 4 l3 -4 l3 4 l3 -4" fill="none" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></g>
 <path d="M-76 -4 Q -66 -18 -32 -18 L40 -18 Q 72 -16 78 0 Q 72 16 40 18 L-32 18 Q -66 14 -76 -4 Z" fill="#E69F00" stroke="#8a5d00" stroke-width="2"/>
 <path d="M18 -18 L28 -34 L36 -34 L32 -18 Z" fill="#9ad0f0" stroke="#4a8ab0" stroke-width="1.5" opacity=".85"/>
 <path d="M-60 4 L48 0 Q 58 4 48 10 L-54 14 Z" fill="#D55E00" stroke="#8a3a00" stroke-width="2"/>
 <circle cx="78" cy="0" r="6" fill="#444"/><ellipse class="pr" cx="83" cy="0" rx="3" ry="26" fill="#666" opacity=".55"/>
 <line x1="18" y1="16" x2="14" y2="36" stroke="#444" stroke-width="2.5"/><circle cx="14" cy="40" r="7" fill="#222"/><circle cx="14" cy="40" r="3" fill="#888"/>
</g></g>
<text id="eggNom" x="0" y="0" text-anchor="middle" font-size="18" font-weight="800" fill="#D55E00" stroke="#fff" stroke-width="3" paint-order="stroke" font-family="system-ui,sans-serif" opacity="0">NOM!</text>
<g class="bb"><rect x="575" y="-42" width="170" height="30" rx="12" fill="#fff" stroke="#333" stroke-width="1.5"/><path d="M660 -12 l2 10 l8 -10 z" fill="#fff" stroke="#333" stroke-width="1.5"/>
 <rect x="659" y="-14" width="12" height="3" fill="#fff"/><text x="660" y="-22" text-anchor="middle" font-size="14" font-weight="700" fill="#111" font-family="system-ui,sans-serif">OM NOM NOM, over!</text></g>
</svg>`;
    if(rm)d.classList.add('still');document.body.appendChild(d);
    const pl=d.querySelector('#eggPl'),rope=d.querySelector('#eggRope'),c0=d.querySelector('#eggCk0'),nom=d.querySelector('#eggNom'),fly=d.getAnimations()[0];
    /* Looping tussen L0 en L1: het toestel draait een cirkel (straal R) boven zijn baan; halverwege schiet het achterste koekje in een boog naar de bek. */
    const rot=([x,y],a)=>[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)];
    function pose(t){const k=Math.max(0,Math.min(1,(t-L0)/(L1-L0))),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2,f=e*2*Math.PI;
      return {x:P0[0]+R*Math.sin(f),y:P0[1]-R+R*Math.cos(f),a:-f,k};}
    /* Baan over het scherm: u(s)=s−A/2π·[sin 2π(s−c) − sin(−2πc)], snelheid 1−A·cos 2π(s−c): overal vloeiend, het traagst (25%) midden in de looping (c). */
    const C=(L0+L1)/2/T,A=.75,u=s=>s-A/(2*Math.PI)*(Math.sin(2*Math.PI*(s-C))-Math.sin(-2*Math.PI*C));let W=0;
    function frame(t){if(!rm){W=W||d.offsetWidth;d.style.transform=`translateX(${(-W+(innerWidth+W)*u(Math.min(1,t/T))).toFixed(1)}px)`;}const p=pose(t),at=(v)=>{const r=rot(v,p.a);return [p.x+r[0],p.y+r[1]];};
      pl.setAttribute('transform',`translate(${p.x.toFixed(1)},${p.y.toFixed(1)}) rotate(${(p.a*180/Math.PI).toFixed(1)})`);
      const m=at(MOUTH),q=Math.max(0,Math.min(1,(p.k-.3)/.32)),eaten=q>=1,tl=at(TAIL);
      if(q>0&&!eaten){const s=q*q*(3-2*q),x=CK0[0]+(m[0]-CK0[0])*s,y=CK0[1]+(m[1]-CK0[1])*s-140*Math.sin(Math.PI*q);
        c0.setAttribute('transform',`translate(${(x-CK0[0]).toFixed(1)},${(y-CK0[1]).toFixed(1)}) rotate(${(q*540).toFixed(0)} ${CK0[0]} ${CK0[1]})`);}
      c0.style.display=eaten?'none':'';
      const nt=eaten?(t-(L0+(L1-L0)*.62))/700:-1;nom.setAttribute('opacity',nt>=0&&nt<1?(1-nt).toFixed(2):'0');
      if(nt>=0&&nt<1){nom.setAttribute('x',m[0].toFixed(0));nom.setAttribute('y',(m[1]-20-20*nt).toFixed(0));}
      rope.setAttribute('d',`M${(40+55*Math.min(1,q*3)).toFixed(1)} 70 Q 260 82 480 70 T ${tl[0].toFixed(1)} ${tl[1].toFixed(1)}`);}
    frame(rm?L1+800:0);
    if(!rm&&fly){const tick=()=>{if(!d.isConnected)return;frame(+fly.currentTime||0);requestAnimationFrame(tick);};requestAnimationFrame(tick);}
    busy=new Promise(res=>{d.addEventListener('animationend',e=>{if(e.target===d){d.remove();busy=null;res();}});});
    return busy;}
  addEventListener('keydown',e=>{const t=e.target.tagName;if(['INPUT','SELECT','TEXTAREA'].includes(t)||e.ctrlKey||e.metaKey||e.altKey||e.key.length!==1)return;
    buf=(buf+e.key.toLowerCase()).slice(-4);if(buf==='oreo'){buf='';egg();}});
  const c=$('credits');if(c)c.addEventListener('click',()=>{const n=performance.now();taps=taps.filter(x=>n-x<3000);taps.push(n);if(taps.length>=5){taps=[];egg();}});
  window.__egg=egg;})();
/* Sombrero (Christian 9 dec, vervangt de hoedentoren #32): easter egg. Typ 'sombrero' (of tik op een telefoon 5× snel op je toestel) → een echte Mexicaanse
   sombrero op je toestel, tot je het nog eens doet (#154; onthouden op dit toestel). Op 1 april draagt elk toestel de hele dag een sombrero. Eén lowpoly mesh per toestel (vertexkleuren, één draw call), al bij het laden
   aan het toestel gehangen en verborgen: warmGPU tekent hem onder het laadscherm mee, dus tijdens het vliegen niets nieuws naar de GPU (d_no_new_gpu). Vangnet d_sombrero */
const SOMB={on:false,meshes:{},taps:0};try{localStorage.removeItem('l3d_sombrero');/* #184: een hoed die vóór 27 dec per ongeluk is opgezet, bleef bewaard. Oude sleutel eenmalig weg; wie hem zelf opzet, krijgt de nieuwe */SOMB.on=localStorage.getItem('l3d_hoed')==='1';}catch(_){}

Object.assign(SOMB,maakSombrero());
const HAT_AT={glider:[0,.11,-.43+.22,.8],motor:[0,.167,-.12+.185,.8],balloon:[0,1.41,0,1.5]}/* #132: zelfde verschuiving als cg25 */;// anker (bovenop kap / vleugel / ballonkroon) + schaal
const april1=()=>{const d=new Date();return d.getMonth()===3&&d.getDate()===1;};
function sombAttach(){for(const k of Object.keys(HAT_AT)){const m=app.models[k],a=HAT_AT[k];if(!m||SOMB.meshes[k])continue;const h=new THREE.Mesh(SOMB.geo,SOMB.mat);h.name='sombrero';h.position.set(a[0],a[1],a[2]);h.scale.setScalar(a[3]);h.visible=false;m.add(h);SOMB.meshes[k]=h;}}
function sombrero(){SOMB.on=!SOMB.on;try{SOMB.on?localStorage.setItem('l3d_hoed','1'):localStorage.removeItem('l3d_hoed');}catch(_){}}
function sombTick(){const on=april1()||SOMB.on;for(const k in SOMB.meshes)SOMB.meshes[k].visible=on;}
/* Telefoon: 5× tikken op je toestel, kort achter elkaar (Christian 26 dec: 'verschijnt soms onverwacht'). Telde 5 aanrakingen binnen 4 s, ook het begin van een veeg of knijp; rondkijken zette hem dus op.
   Nu alleen echte tikken: één vinger, korter dan 0,3 s, minder dan 12 px bewogen, en hooguit 0,4 s na de vorige. Al het andere begint opnieuw bij nul. */
SOMB.neer=null;SOMB.nul=()=>{SOMB.taps=0;SOMB.neer=null;};SOMB.nul();
addEventListener('pointerdown',e=>{const t=e.timeStamp;/* moment van aanraken, ook als de app even hapert */if(!e.isPrimary||SOMB.neer||e.target.closest&&e.target.closest('button,a,input,select,label,#panel,#info,#modal')/* wel als een doorzichtige balk (#ctrl) over het toestel ligt (kleine iPhone) */){SOMB.nul();return;}
  const r=typeof app.acRect==='function'&&app.acRect();if(!r||e.clientX<r[0]-12||e.clientX>r[2]+12||e.clientY<r[1]-12||e.clientY>r[3]+12){SOMB.nul();return;}
  if(SOMB.taps&&t-SOMB.op>400)SOMB.taps=0;SOMB.neer={t,x:e.clientX,y:e.clientY};},true);
addEventListener('pointerup',e=>{const d=SOMB.neer,t=e.timeStamp;if(!d)return;SOMB.neer=null;if(t-d.t>300||Math.hypot(e.clientX-d.x,e.clientY-d.y)>12){SOMB.nul();return;}SOMB.op=t;if(++SOMB.taps>=5){SOMB.nul();sombrero();}},true);
addEventListener('pointercancel',()=>SOMB.nul(),true);
addEventListener('keydown',e=>{if(e.key.length!==1||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;SOMB.buf=((SOMB.buf||'')+e.key.toLowerCase()).slice(-8);if(SOMB.buf==='sombrero'){SOMB.buf='';sombrero();}});
return {SOMB,sombAttach,sombrero,sombTick};}
