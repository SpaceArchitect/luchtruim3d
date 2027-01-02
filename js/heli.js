/* Helikopter (#201, Christian 30 dec: 'realistisch bewegen', geen Hover-knop). Twee bedieningen, zoals in het echt: pijlen of kantelen zijn de stick (neus omlaag = versnellen, neus omhoog = afremmen tot je stilhangt),
   en de hendel links is de collective: hij blijft staan waar je hem zet, het midden houdt de hoogte vast. Het rekenen staat in js/vlucht.js (heliStap). maakHeli(app) bouwt de hendel; app = zie 'const APP' in index.html. */

export function maakHeli(app){
const {PLANE,$}=app,el=document.createElement('div'),knop=document.createElement('i');el.id='coll';el.tabIndex=0;
for(const [k,v] of Object.entries({role:'slider','aria-orientation':'vertical','aria-valuemin':-100,'aria-valuemax':100,'aria-label':'Hendel voor de hoogte'}))el.setAttribute(k,v);
el.innerHTML='<span>stijgen</span><span>dalen</span>';el.append(knop);$('ctrl').after(el);
let sleep=false,oud=NaN;
/* zet: −1 (dalen) tot 1 (stijgen); rond het midden klikt hij vast, zodat 'hoogte vasthouden' ook met een trillende hand lukt */
const zet=v=>{v=Math.max(-1,Math.min(1,v));PLANE.coll=Math.abs(v)<.14?0:v;teken();};
function teken(){const v=PLANE.coll||0;if(v===oud)return;oud=v;knop.style.top=50-v*36+'%';el.setAttribute('aria-valuenow',Math.round(v*100));el.setAttribute('aria-valuetext',v?(v>0?'stijgen ':'dalen ')+Math.round(Math.abs(v)*100)+'%':'hoogte vasthouden');}
const van=e=>{const r=el.getBoundingClientRect();zet((r.top+r.height/2-e.clientY)/(r.height*.36));};
el.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();sleep=true;try{el.setPointerCapture(e.pointerId);}catch(_){}app.stuurVerder('coll');van(e);});
el.addEventListener('pointermove',e=>{if(sleep)van(e);});
for(const t of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(t,()=>{sleep=false;});
el.addEventListener('keydown',e=>{const d={ArrowUp:.2,ArrowDown:-.2,Home:0,End:0}[e.key];if(d===undefined)return;e.preventDefault();e.stopPropagation();zet(d?(PLANE.coll||0)+(Math.abs(PLANE.coll||0)<.01?Math.sign(d)*.2:d):0);});
return {zet,teken};}
