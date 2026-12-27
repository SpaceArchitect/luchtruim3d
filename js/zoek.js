/* Zoeken op plaats, vliegveld of VFR-meldpunt (#81, speelronde 26 dec: 3 van 4 zochten Volkel met schuiven en zoomen). Alleen rekenen: lijst erin, beste treffers eruit.
   Hoofdletters, accenten, streepjes en apostrofs tellen niet mee ('den bosch', 's hertogenbosch', 'ijmuiden'). Volgorde: begint met wat je typt, dan een later woord; vliegvelden en grote plaatsen eerst. */
export const plat=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[\u2019'`]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const SOORT={af:0,c:1,t:2,v:3,m:4};
export function maakZoek(items){const L=items.map(o=>({...o,p:plat(o.zoek||o.nm),e:plat(o.kort||o.nm)}));
  return (q,max=6)=>{const z=plat(q);if(!z)return [];const T=[];for(const o of L){const w=o.p===z||o.e===z?0:o.p.startsWith(z)?1:(' '+o.p).includes(' '+z)?2:-1;if(w>=0)T.push([w,o]);}
    return T.sort((a,b)=>(a[0]===0?0:1)-(b[0]===0?0:1)||SOORT[a[1].k]-SOORT[b[1].k]||a[0]-b[0]||a[1].nm.length-b[1].nm.length||a[1].nm.localeCompare(b[1].nm,'nl')).slice(0,max).map(t=>t[1]);};}
