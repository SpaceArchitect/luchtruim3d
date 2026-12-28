/* Voortgang als korte tekstcode met controlegetal (#34, #54): alleen coderen en decoderen; opslaan en samenvoegen doet index.html. */

// Geen server, geen ID's: de code bevat alleen missies, sterren en dagresultaten. Formaat: versie-byte + velden (tag, lengte, inhoud) + CRC-16,
// als Crockford-base32 in groepjes van 4. Nieuwe velden (5 sterren, hoedjes, livery) = nieuwe tag; een oudere versie slaat onbekende tags over.
export const PG_FIX=['vught','volkel','torens','lichtstad','lely','gilze','bvught','terlet','peel','tmag','maldeng','tmam','volkelm','bmaas','bgilze','btra','bwaal','arnhem','boost','zijvught','zijolde'];// vaste volgorde: alleen achteraan toevoegen
export const PG_AC=['glider','motor','balloon'],PG_A='0123456789ABCDEFGHJKMNPQRSTVWXYZ',PG_V=1,PG_E0=Date.UTC(2020,0,1);
export function pgCrc(b){let c=0xFFFF;for(const x of b){c^=x<<8;for(let k=0;k<8;k++)c=c&0x8000?((c<<1)^0x1021)&0xFFFF:(c<<1)&0xFFFF;}return c;}
export const pgDay=s=>/^\d{8}$/.test(s)?Math.round((Date.UTC(+s.slice(0,4),+s.slice(4,6)-1,+s.slice(6))-PG_E0)/864e5):-1;
export const pgDayS=d=>new Date(PG_E0+d*864e5).toISOString().slice(0,10).replace(/-/g,'');
export function pgVar(o,v){do{let b=v&127;v=Math.floor(v/128);o.push(v?b|128:b);}while(v);}
export function pgId(o,id){let m;const f=PG_FIX.indexOf(id);if(f>=0)return pgVar(o,3+f);
  if((m=/^gen-([a-z]+)-(\d+)$/.exec(id))&&PG_AC.includes(m[1])&&String(+m[2])===m[2]){pgVar(o,1);o.push(PG_AC.indexOf(m[1]));return pgVar(o,+m[2]);}
  if((m=/^day-(\d{8})-([a-z]+)$/.exec(id))&&PG_AC.includes(m[2])&&pgDay(m[1])>=0&&pgDayS(pgDay(m[1]))===m[1]){pgVar(o,2);o.push(PG_AC.indexOf(m[2]));return pgVar(o,pgDay(m[1]));}
  const u=[...new TextEncoder().encode(id)].slice(0,255);pgVar(o,0);o.push(u.length);o.push(...u);}
export function pgEncode(st,extra=[],ver=PG_V){// st = {l3d_missies:[..], l3d_sterren:{..}, l3d_dag:{..}}; extra/ver alleen voor tests
  const done=st.l3d_missies||[],stars=st.l3d_sterren||{},day=st.l3d_dag||{},ids=[...done,...Object.keys(stars).filter(i=>!done.includes(i))];
  const r1=[];pgVar(r1,ids.length);for(const id of ids){pgId(r1,id);r1.push(Math.min(15,Math.max(0,stars[id]|0))|(done.includes(id)?16:0));}
  const ds=Object.keys(day).map(k=>[pgDay(k),day[k]|0]).filter(([d])=>d>=0).sort((p,q)=>p[0]-q[0]),r2=[];pgVar(r2,ds.length);let p=0;for(const [d,n] of ds){pgVar(r2,d-p);r2.push(Math.min(15,Math.max(0,n)));p=d;}
  if(st.l3d_weergave){const r3=[];pgVar(r3,SET_IDS.length);pgVar(r3,setBits(st.l3d_weergave));extra=[[3,r3],...extra];}/* #128: aantal + bits */
  const b=[ver];for(const [t,r] of [[1,r1],[2,r2],...extra]){b.push(t);pgVar(b,r.length);b.push(...r);}const c=pgCrc(b);b.push(c>>8,c&255);
  let s='',acc=0,n=0;for(const x of b){acc=(acc<<8)|x;n+=8;while(n>=5){s+=PG_A[(acc>>(n-5))&31];n-=5;}acc&=(1<<n)-1;}if(n)s+=PG_A[(acc<<(5-n))&31];
  return 'L3D-'+s.match(/.{1,4}/g).join('-');}
export function pgDecode(code){// → {ok, st} of {ok:false, msg}; gooit nooit
  const bad={ok:false,msg:'Deze code klopt niet. Kopieer hem opnieuw, helemaal.'};
  let s=String(code||'').toUpperCase().replace(/[^0-9A-Z]/g,'');if(!s)return {ok:false,msg:'Plak eerst een code.'};
  if(s.startsWith('L3D'))s=s.slice(3);s=s.replace(/O/g,'0').replace(/[IL]/g,'1');if(s.length<6)return bad;
  const b=[];let acc=0,n=0;for(const ch of s){const v=PG_A.indexOf(ch);if(v<0)return bad;acc=(acc<<5)|v;n+=5;if(n>=8){b.push((acc>>(n-8))&255);n-=8;}acc&=(1<<n)-1;}
  if(n>=5||acc)return bad;/* restbits moeten nul zijn: anders afgeknipt of gewijzigd */
  if(b.length<3||pgCrc(b.slice(0,-2))!==((b[b.length-2]<<8)|b[b.length-1]))return bad;
  if(b[0]!==PG_V)return b[0]>PG_V?{ok:false,msg:'Deze code komt uit een nieuwere versie. Ververs de pagina en probeer opnieuw.'}:bad;
  const E=b.length-2;let i=1;const rd=()=>{if(i>=E)throw 0;return b[i++];},vr=()=>{let v=0,m=1,x;do{x=rd();v+=(x&127)*m;m*=128;}while(x&128&&m<2**35);return v;};
  const st={l3d_missies:[],l3d_sterren:{},l3d_dag:{}};
  try{while(i<E){const t=rd(),L=vr(),end=i+L;if(end>E)return bad;
      if(t===1){const k=vr();for(let q=0;q<k;q++){const ty=vr();let id=null;
          if(ty===0){const l=rd();const u=[];for(let z=0;z<l;z++)u.push(rd());id=new TextDecoder().decode(new Uint8Array(u));}
          else if(ty===1){const a=PG_AC[rd()],lv=vr();id=a?`gen-${a}-${lv}`:null;}
          else if(ty===2){const a=PG_AC[rd()],d=vr();id=a?`day-${pgDayS(d)}-${a}`:null;}
          else id=PG_FIX[ty-3]||null;/* missie uit een nieuwere versie: onbekend hier, overslaan */
          const f=rd();if(!id)continue;if(f&16)st.l3d_missies.push(id);if(f&15)st.l3d_sterren[id]=f&15;}}
      else if(t===2){const k=vr();let p=0;for(let q=0;q<k;q++){p+=vr();const n=rd()&15;if(n)st.l3d_dag[pgDayS(p)]=n;}}
      else if(t===3){const k=vr(),b=vr();st.l3d_weergave={};for(let q=0;q<Math.min(k,SET_IDS.length);q++)st.l3d_weergave[SET_IDS[q]]=Math.floor(b/2**q)%2;}
      if(i>end)return bad;i=end;}/* onbekende tag: overslaan */
  }catch(_){return bad;}
  return {ok:true,st};}
/* #128 (Raquel/Christian 9 dec): weergave-instellingen onthouden (lokaal, geen ID) en mee in de voortgangscode (tag 3). Eén lijst; alleen achteraan toevoegen, de plek = het bit in de code.
   Bewust niet: welke luchtruimsoorten je verbergt en 'Verberg'. Die staan bij elk bezoek weer aan (gevaren gaan voor, 'alles standaard aan'). */
/* de plaats in deze lijst is een bit in de code: nooit iets weghalen of verschuiven. optTape, optMini en optTour bestaan niet meer (#177), maar houden hun plaats, zodat oude codes blijven werken */
export const SET_IDS=['optTape','optMini','optLm','optTour','optBig','optHC','optNight','optHemel'],SET_K='l3d_weergave';
export const setBits=o=>SET_IDS.reduce((t,i,k)=>t+(o&&o[i]?2**k:0),0);
