/* #215 (Christian 31 dec): zonder internet verder. sw.js bewaart een kopie van de hele site (pagina, modules, luchtruim en alle kaarttegels, ±3 MB); dit deel zet hem klaar en zegt in de voetregel eerlijk wat je ziet:
   offline, van welke AIRAC, en dat er geen NOTAMs zijn. Live gegevens komen nooit uit de kopie. maakOffline(app) geeft {voet, offline} terug. */
export function maakOffline(app){
const {AIRAC,NOTAM,laadLive}=app,KOPIE=document.documentElement.dataset.kopie||'';let NET=!KOPIE&&navigator.onLine!==false;
/* de voetregel is altijd in beeld, in elke modus. #197: na 28 dagen geldt een nieuwe AIRAC; is onze data dan nog de oude, dan staat dat er ook */
let WAS='';function voet(){const e=document.getElementById('ftAip');if(!e)return;document.getElementById('foot').classList.toggle('off',!NET);const nt=NOTAM.on&&NOTAM.st==='ok'?'':", geen NOTAM's";
  const h=!NET?`<b>Offline${nt}</b> · ${AIRAC.oud?`<b>verlopen op ${AIRAC.toS}</b>`:`AIRAC ${AIRAC.fromS}`}`:AIRAC.oud?`<b>data verlopen op ${AIRAC.toS}</b><span class="fs">, check de AIP</span>`:'';
  if(h!==WAS){if(!voet.van)voet.van=e.innerHTML;e.innerHTML=h||voet.van;WAS=h;}}
/* navigator.onLine zegt alleen dat er een netwerk is, niet of het werkt: vraag de site zelf ('net' gaat langs de kopie heen) */
async function peil(){if(NET&&navigator.onLine!==false)return;let ok=false;try{ok=(await fetch('manifest.webmanifest?net='+Date.now(),{cache:'no-store'})).ok;}catch(_){}
  if(ok&&!NET){NET=true;voet();laadLive();}}
addEventListener('offline',()=>{NET=false;voet();});addEventListener('online',peil);setInterval(()=>{if(!document.hidden)peil();voet();},6e4);voet();if(!NET)setTimeout(voet,3000);

/* klaarzetten: alleen op de echte site, of met ?sw=1 in een preview. ?sw=0 haalt alles weg. Pas ruim na het laden, zodat het niets ophoudt; 'gegevens besparen' aan = niet doen */
const q=new URLSearchParams(location.search).get('sw'),mag=q!=='0'&&(q==='1'||/^(www\.)?luchtruim3d\.nl$/.test(location.hostname));
const lijst=()=>{const M=JSON.parse(app.kaart).imports,T='vendor/three-0.160.0/addons/';return [...new Set([...Object.values(M).filter(u=>!u.endsWith('/')),T+'controls/OrbitControls.js',T+'utils/BufferGeometryUtils.js',...app.bestanden,'manifest.webmanifest','over.html','icons/favicon-48.png','icons/favicon.svg'].map(u=>new URL(u,document.baseURI).href))];};
async function zet(wacht=15000){if(!('serviceWorker' in navigator))return 'kan niet';await navigator.serviceWorker.register('sw.js',{updateViaCache:'none'});const r=await navigator.serviceWorker.ready;
  if(!NET||navigator.connection&&navigator.connection.saveData)return 'nu niet';await new Promise(z=>setTimeout(z,wacht));
  return new Promise(z=>{const c=new MessageChannel();c.port1.onmessage=e=>z(e.data);r.active.postMessage({doe:'bewaar',lijst:lijst(),kaart:app.kaart},[c.port2]);});}
if(mag)zet().then(a=>{zet.uit=a;},x=>{zet.uit='fout: '+x.message;});
else if(q==='0'&&'serviceWorker' in navigator){const t=new URL('./',document.baseURI).href;navigator.serviceWorker.getRegistrations().then(R=>R.forEach(r=>r.scope===t&&r.unregister()));if(window.caches)caches.keys().then(K=>K.forEach(k=>k.startsWith('l3d-')&&caches.delete(k)));}
return {voet,zet,lijst,offline:()=>!NET};}
