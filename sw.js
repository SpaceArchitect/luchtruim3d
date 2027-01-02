/* #215 (Christian 31 dec): Luchtruim 3D zonder internet. Deze service worker bewaart één complete kopie van de site en gebruikt die alleen als het net het niet doet.
   Afspraken:
   - Met internet komt alles altijd van de site zelf, nooit uit de kopie. Terugdraaien op main werkt dus meteen, ook bij wie deze worker al heeft.
   - Een kopie is compleet of hij bestaat niet: eerst alles ophalen, dan pas het merk erop en de vorige weg.
   - Nooit een oude kopie van het luchtruim bij een nieuwe pagina: dan stond er de verkeerde AIRAC bij. Start de pagina uit de kopie, dan komt alles daaruit; anders alleen wat een versie in zijn naam heeft en de kaarttegels.
   - Alleen eigen bestanden. NOTAMs, EAUP, EasyVFR en de teller gaan er niet doorheen. Geen gegevens van de gebruiker.
   Pagina-kant: js/offline.js. Vangnet: d_offline. */
const NAAM='l3d-',MERK='__merk',WACHT=10000,PAG='__pagina/',uitKopie=new Set(),vanNet=new Set();
const thuis=()=>self.registration.scope,index=()=>thuis()+'index.html';
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));

async function kopie(){for(const k of (await caches.keys()).filter(k=>k.startsWith(NAAM)).sort().reverse()){const c=await caches.open(k),m=await c.match(thuis()+MERK);if(m)return {k,c,m:await m.json()};}return null;}

async function pagina(e){const net=fetch(e.request);net.catch(()=>{});
  const r=await Promise.race([net,new Promise(z=>setTimeout(z,WACHT))]).catch(()=>null);if(r&&r.status<500){vanNet.add(e.resultingClientId);return r;}
  const K=await kopie();if(!K)return r||net;
  const q=await K.c.match(index());if(!q)return r||net;uitKopie.add(e.resultingClientId);await merkPagina(K.c,e.resultingClientId);
  return new Response((await q.text()).replace('<html',`<html data-kopie="${K.m.t}"`),{headers:{'Content-Type':'text/html; charset=utf-8'}});}
/* Het toestel mag deze worker op elk moment stoppen; dan is zijn geheugen leeg (testpoort 2 jan: het luchtruim laadde offline niet meer). Welke pagina uit de kopie kwam, staat daarom ook in de kopie. */
async function merkPagina(c,id){for(const q of await c.keys()){const i=q.url.indexOf(PAG);if(i>0&&!await self.clients.get(q.url.slice(i+PAG.length)))await c.delete(q);}await c.put(thuis()+PAG+id,new Response(''));}
async function komtUitKopie(id){if(uitKopie.has(id))return true;if(!id||vanNet.has(id))return false;const K=await kopie();if(K&&await K.c.match(thuis()+PAG+id)){uitKopie.add(id);return true;}vanNet.add(id);return false;}
async function deel(e,pad){if(await komtUitKopie(e.clientId)){const K=await kopie(),q=K&&await K.c.match(e.request.url);if(q)return q;return fetch(e.request);}
  let r=null,f=null;try{r=await fetch(e.request);if(r.status<500)return r;}catch(x){f=x;}
  if(/^(data\/osm-nl|js|vendor|icons)\/|^over\.html$/.test(pad)){const K=await kopie(),q=K&&await K.c.match(e.request.url);if(q)return q;}
  if(r)return r;throw f;}
self.addEventListener('fetch',e=>{const u=new URL(e.request.url),t=thuis();if(e.request.method!=='GET'||!u.href.startsWith(t)||u.searchParams.has('net'))return;const pad=(u.origin+u.pathname).slice(t.length);
  if(e.request.mode==='navigate'&&(pad===''||pad==='index.html'))e.respondWith(pagina(e));else if(/^(data|js|vendor|icons)\/|^over\.html$/.test(pad))e.respondWith(deel(e,pad));});

let bezig=null;
async function bewaar(lijst,kaart){const haal=u=>fetch(u,{cache:'no-cache'}),r=await haal(index());if(!r.ok)return 'fout';const html=await r.clone().text();
  if(!html.includes(kaart))return 'anders';/* er is net een nieuwe versie gekomen: de lijst van deze pagina past daar niet bij. Volgende keer */
  const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(html+(r.headers.get('last-modified')||'')+lijst.join())),v=[...new Uint8Array(b)].slice(0,8).map(x=>x.toString(16).padStart(2,'0')).join('');
  const oud=await kopie();if(oud&&oud.m.v===v)return 'zelfde';
  const k=NAAM+Date.now(),c=await caches.open(k);
  try{await c.put(index(),r);const L=[...lijst];
    await Promise.all([1,2,3,4].map(async()=>{for(let u;(u=L.shift());){const x=await haal(u);if(x.ok)await c.put(u,x);else if(!(x.status===404&&/\/data\/osm-nl\//.test(u)))throw Error(u+': '+x.status);}}));
    if(await (await haal(index())).text()!==html)throw Error('nieuwe versie tijdens het ophalen');
    await c.put(thuis()+MERK,new Response(JSON.stringify({v,t:new Date().toISOString()})));
  }catch(x){await caches.delete(k);return 'fout: '+x.message;}
  for(const q of await caches.keys())if(q.startsWith(NAAM)&&q!==k)await caches.delete(q);return 'bewaard';}
self.addEventListener('message',e=>{const d=e.data||{};if(d.doe!=='bewaar')return;const t=thuis(),L=d.lijst.filter(u=>u.startsWith(t));bezig=bezig||bewaar(L,d.kaart).catch(x=>'fout: '+x.message).finally(()=>{bezig=null;});e.waitUntil(bezig.then(a=>{if(e.ports[0])e.ports[0].postMessage(a);}));});
