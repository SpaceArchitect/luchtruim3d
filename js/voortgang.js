/* Voortgang overzetten (#54): de code tonen, kopiëren en plakken. Het formaat staat in js/voortgangscode.js.
   maakVoortgang(app) hangt de knoppen eraan. app = zie 'const APP' in index.html. */
import {pgEncode,pgDecode,SET_K} from 'app/voortgangscode';

export function maakVoortgang(app){
const {$,dayStreak,setApply,setSave}=app;
// ---------- VOORTGANGSCODE (#34, 4 dec): voortgang als korte tekstcode met controlegetal; plakken op een ander apparaat = overzetten ----------

function pgState(){const g=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(k));return v&&typeof v==='object'?v:d}catch(_){return d}};return {l3d_missies:g('l3d_missies',[]),l3d_sterren:g('l3d_sterren',{}),l3d_dag:g('l3d_dag',{}),...(g(SET_K,null)?{l3d_weergave:g(SET_K,null)}:{})};}
function pgImport(code){// samenvoegen: gehaalde missies erbij, per missie/dag de beste sterren. Eerst alles controleren, dan pas schrijven
  const r=pgDecode(code);if(!r.ok)return r;const cur=pgState(),inn=r.st;
  const m=[...cur.l3d_missies];for(const id of inn.l3d_missies)if(!m.includes(id))m.push(id);
  const s={...cur.l3d_sterren};for(const id in inn.l3d_sterren)s[id]=Math.max(s[id]|0,inn.l3d_sterren[id]);
  const d={...cur.l3d_dag};for(const k in inn.l3d_dag)d[k]=Math.max(d[k]|0,inn.l3d_dag[k]);
  const old={};try{for(const k of ['l3d_missies','l3d_sterren','l3d_dag'])old[k]=localStorage.getItem(k);
    localStorage.setItem('l3d_missies',JSON.stringify(m));localStorage.setItem('l3d_sterren',JSON.stringify(s));localStorage.setItem('l3d_dag',JSON.stringify(d));}
  catch(_){try{for(const k in old)old[k]===null?localStorage.removeItem(k):localStorage.setItem(k,old[k]);}catch(_){}return {ok:false,msg:'Opslaan lukt niet in deze browser (privévenster?). Er is niets gewijzigd.'};}
  if(inn.l3d_weergave){setApply(inn.l3d_weergave);setSave();}/* #128: je weergave komt mee; oude codes hebben hem niet en laten alles zoals het is */
  return {ok:true,msg:`Voortgang overgezet: ${inn.l3d_missies.length} missies, ${Object.values(inn.l3d_sterren).reduce((t,n)=>t+n,0)} ⭐. Wat hier al stond, blijft staan.`};}
function pgShow(){const st=pgState(),n=Object.values(st.l3d_sterren).reduce((t,x)=>t+(x|0),0),r=dayStreak();
  $('pgSum').textContent=`${st.l3d_missies.length} missies gehaald · ${n} ⭐ · reeks ${r} ${r===1?'dag':'dagen'}`;$('pgCode').value=pgEncode(st);}
$('btnPanel').addEventListener('click',()=>{if(!$('panel').classList.contains('hidden')){$('pgMsg').textContent='';pgShow();}});
$('pgCopy').onclick=async()=>{pgShow();const c=$('pgCode').value;let okc=false;try{await navigator.clipboard.writeText(c);okc=true;}catch(_){}
  if(!okc){try{$('pgCode').select();okc=document.execCommand('copy');}catch(_){}}
  $('pgMsg').textContent=okc?'✓ Gekopieerd. Plak de code op je andere apparaat.':'Kopiëren lukt niet vanzelf: selecteer de code en kopieer hem.';};
$('pgGo').onclick=()=>{const r=pgImport($('pgIn').value);$('pgMsg').textContent=r.msg;$('pgMsg').classList.toggle('err',!r.ok);if(r.ok){$('pgIn').value='';pgShow();$('pgMsg').textContent=r.msg;}};
return {pgImport};}
