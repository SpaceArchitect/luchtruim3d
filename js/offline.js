/* #215 (Christian 31 dec): zonder internet verder. sw.js bewaart een kopie van de hele site (pagina, modules, luchtruim en alle kaarttegels, ±3 MB); dit deel zet hem klaar en zegt eerlijk wat je ziet:
   offline, van welke AIRAC, en dat de NOTAMs ontbreken. Live gegevens komen nooit uit de kopie. maakOffline(app) geeft {voet, offline} terug. */
export function maakOffline(app){
const {AIRAC,NOTAM,laadLive}=app,KOPIE=document.documentElement.dataset.kopie||'';let NET=!KOPIE&&navigator.onLine!==false;
/* Christian 1 jan: 'de onderste regel leest toch niemand', die is alleen voor de disclaimer. Panel van vier: (1) volle zin op het startscherm, (2) klein label op de kaart, (3) in de sonde, ook ingeklapt (js/sonde.js: nooit '✓ Vrij' zonder NOTAMs), (4) in de pauzemelding bij vrij vliegen.
   Niets zweeft over knoppen, geen kruisje: het gaat pas weg als de NOTAMs er echt zijn. Niet 'geen NOTAMs', want dat leest als 'er zijn er geen'. #197: een verlopen AIRAC staat op dezelfde plekken, ook met internet */
const mist=()=>!NET&&!(NOTAM.on&&NOTAM.st==='ok');
let WAS=null;function voet(){const a=mist(),b=AIRAC.oud,k=a+'|'+b;if(k===WAS)return;WAS=k;const S=document.getElementById('offStart'),L=document.getElementById('offLbl');S.hidden=L.hidden=!a&&!b;
  S.innerHTML=(a?"<b>Offline: actuele NOTAM's ontbreken.</b> ":'')+(b?`<b>Luchtruim verlopen op ${AIRAC.toS}:</b> check de AIP.`:`Luchtruim volgens AIRAC ${AIRAC.from}.`);
  L.innerHTML=[a&&"⚠ Offline · NOTAM's ontbreken",b&&`⚠ Luchtruim verlopen op ${AIRAC.toS}`].filter(Boolean).join('<br>');}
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
return {voet,zet,lijst,mist};}
