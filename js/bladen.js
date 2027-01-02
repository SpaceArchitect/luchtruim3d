/* #100/#107 (1 jan 2027): kaartbladen op de grond. De 3 x 3 bladen rond je liggen samen in één textuur die rondloopt: blad i staat altijd op plek i mod 3. Vlieg je een blad verder, dan komen er drie nieuwe bij,
   één per beeld. Ophalen en uitpakken gebeurt buiten de hoofdlus. Een nieuw blad begint onzichtbaar en komt in een seconde op (Christian 1 jan: je mag een blad niet zien verschijnen).
   Wat er op een blad staat, bepaalt wie dit gebruikt: percelen.js (plaatjes) en straten.js (lijnen).
   maakBladen({renderer, plek, aan, basis, maat, format, U, pak, toon}): maat = {dx, dy, px, deel}: een blad in graden en beeldpunten, en hoeveel bladen per richting in één bestand zitten;
   U = {A, C, P, F}: de uniforms voor de grond; pak(antwoord, i, j) = uitpakken (mag wachten), toon(inhoud of null) = tekenen in het stuk dat al klaarstaat. Geeft {PC, tick, klaar}; plek() = [x, n] waar je bent. */
import * as THREE from 'three';
import {proj} from 'app/geo';

export function maakBladen({renderer,plek,aan,basis,ext,maat,format=THREE.RGBAFormat,U,pak,toon}){
 const P=maat.px,K=maat.deel||1,PC={rt:new THREE.WebGLRenderTarget(P*3,P*3,{format,depthBuffer:false,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,magFilter:THREE.LinearFilter,wrapS:THREE.RepeatWrapping,wrapT:THREE.RepeatWrapping}),slot:Array(9).fill(''),wacht:new Map(),rij:[],ij:null,mis:new Map(),geladen:0,bytes:0},
  [x0,n0]=proj(0,0),[x1,n1]=proj(1,1),sx=(x1-x0)*maat.dx,sn=(n1-n0)*maat.dy,md=i=>((i%3)+3)%3,KL=new THREE.Color(),vast=new Map();
 U.A.value.set(1/sx,-x0/sx,1/sn,-n0/sn);
 function teken(i,j,inh){const rt=PC.rt,oud=renderer.getRenderTarget(),a=renderer.getClearAlpha();renderer.getClearColor(KL);
  rt.viewport.set(md(i)*P,md(j)*P,P,P);rt.scissor.copy(rt.viewport);rt.scissorTest=true;const ac=renderer.autoClear;renderer.autoClear=false;renderer.setRenderTarget(rt);renderer.setClearColor(0,0);toon(inh);renderer.setRenderTarget(oud);renderer.autoClear=ac;renderer.setClearColor(KL,a);
  const s=md(j)*3+md(i);PC.slot[s]=i+'_'+j;U.F.value[s]=0;}
 const weg=inh=>{if(inh&&inh.close)inh.close();};
 /* 404 = dat blad bestaat niet; elke andere fout is het net of de server: later opnieuw */
 const lees=r=>{if(r.ok)return r.blob();if(r.status===404)return null;throw Error(r.status);};
 /* een bestand met meer bladen wordt één keer opgehaald; de laatste zes blijven staan */
 function bestand(k){if(K===1)return fetch(basis+k+ext).then(lees);let b=vast.get(k);if(!b){b=fetch(basis+k+ext).then(lees).catch(e=>{vast.delete(k);throw e;});vast.set(k,b);if(vast.size>6)vast.delete(vast.keys().next().value);}return b;}
 const ver=(i,j)=>Math.abs(i-PC.ij[0])>1||Math.abs(j-PC.ij[1])>1;
 async function haal(i,j){const k=i+'_'+j;if(PC.wacht.has(k))return;PC.wacht.set(k,1);let inh=null,mis=false;try{if(!PC.lijst)PC.lijst=fetch(basis+'bladen.txt').then(r=>{if(!r.ok)throw Error(r.status);return r.text();}).then(t=>new Set(t.trim().split(/\s+/))).catch(e=>{PC.lijst=null;throw e;});/* zonder internet: geen bladen, en later opnieuw proberen (#215) */const f=Math.floor(i/K)+'_'+Math.floor(j/K);const b=(await PC.lijst).has(f)?await bestand(f):null;if(b){PC.bytes+=b.size;inh=await pak(b,i,j);}}catch(_){mis=true;}PC.wacht.delete(k);PC.geladen++;if(mis){const n=(PC.mis.get(k)||[0,0])[1]+1;PC.mis.set(k,[performance.now()+Math.min(6e4,4e3*2**n),n]);return;}PC.mis.delete(k);if(ver(i,j))weg(inh);else PC.rij.push([i,j,inh]);}
 /* hooguit één blad per beeld tekenen */
 function tick(alles,dt=1){const on=aan();U.C.value.z=on&&PC.ij?1:0;if(!on)return false;const [x,n]=plek(),i=Math.floor((x-x0)/sx),j=Math.floor((n-n0)/sn);U.P.value.set((x-x0)/sx,(n-n0)/sn);for(let s=0;s<9;s++)if(PC.slot[s])U.F.value[s]=Math.min(1,U.F.value[s]+(alles?1:dt));
  if(!PC.ij||PC.ij[0]!==i||PC.ij[1]!==j){PC.ij=[i,j];U.C.value.set(i-1,j-1,1);/* oude bladen meteen vrijgeven (4 MB per stuk): wie sneller van plek wisselt dan er getekend wordt, hield ze anders allemaal vast (2 jan: testmachine zonder geheugen) */PC.rij=PC.rij.filter(q=>!ver(q[0],q[1])||weg(q[2]));for(let b=-1;b<2;b++)for(let a=-1;a<2;a++)if(PC.slot[md(j+b)*3+md(i+a)]!==(i+a)+'_'+(j+b)){const al=PC.rij.filter(q=>q[0]===i+a&&q[1]===j+b);PC.slot[md(j+b)*3+md(i+a)]='';if(!al.length)PC.rij.unshift([i+a,j+b,null,1]);if(!al.some(q=>!q[3]))haal(i+a,j+b);/* wat al klaarligt niet nog eens wissen of ophalen: hooguit 9 x wissen + 9 x tekenen */}}
  /* een blad dat door het net mislukte, wordt opnieuw opgehaald zolang je er nog bent: na 8, 16, 32 en dan elke 60 s, of meteen als het net terug is (claude_chris 2 jan: een gemiste tegel bleef voorgoed weg) */
  if(PC.mis.size){const nu=performance.now();for(const [k,[t]] of PC.mis){const [a,b]=k.split('_').map(Number);if(Math.abs(a-i)>1||Math.abs(b-j)>1)PC.mis.delete(k);else if(nu>=t&&!PC.wacht.has(k))haal(a,b);}}
  while(PC.rij.length){const [a,b,inh,wis]=PC.rij.shift();teken(a,b,inh);if(wis)PC.slot[md(b)*3+md(a)]='';if(!alles)break;}
  return true;}
 /* raakt de telefoon de grafische kaart kwijt (te weinig geheugen, lang op de achtergrond), dan is de kaart met bladen daarna leeg: alles opnieuw tekenen */
 renderer.domElement.addEventListener('webglcontextrestored',()=>{PC.slot.fill('');PC.rij=[];if(PC.ij)PC.ij=[1e9,1e9];});
 addEventListener('online',()=>{for(const q of PC.mis.values())q[0]=0;});
 return {PC,tick,klaar:()=>!PC.wacht.size&&!PC.rij.length};}
