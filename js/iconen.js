/* Lijn-iconen van de app (#61, #81): één icoonstijl, currentColor. Alleen tekst in, tekst uit. */
export const ICO={/* lijn-iconen (eigen tekening, 24×24, stroke = currentColor) */
  warn:'<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17v.5"/>',ban:'<circle cx="12" cy="12" r="9"/><path d="m5.6 5.6 12.8 12.8"/>',
  radio:'<path d="M4.5 14v-2.5a7.5 7.5 0 0 1 15 0V14"/><rect x="2.8" y="13" width="4" height="6" rx="1.8"/><rect x="17.2" y="13" width="4" height="6" rx="1.8"/><path d="M19.2 19c0 1.8-1.7 2.5-5.2 2.5"/>',xpdr:'<circle cx="12" cy="12" r="9"/><path d="M12 12 18 5.600"/><circle cx="8" cy="9.500" r="1"/>'/* radarscherm: de transponder antwoordt de radar (Christian 30 dec: het oude symbool, een hartslag in een kastje, was niet logisch) */,
  clr:'<path d="M9 21V10h6v11M7 10h10l-1-4H8l-1 4zM10 6V3h4v3"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',ok:'<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  chute:'<path d="M3 11a9 7 0 0 1 18 0M3 11l9 8 9-8M8 11l4 8 4-8"/>',book:'<path d="M4 5c3-1 5-1 8 1 3-2 5-2 8-1v14c-3-1-5-1-8 1-3-2-5-2-8-1V5zM12 6v14"/>',
  dl:'<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',link:'<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  play:'<path d="M7 4v16l13-8L7 4z"/>',prev:'<path d="m15 5-7 7 7 7"/>',next:'<path d="m9 5 7 7-7 7"/>',again:'<path d="M4 12a8 8 0 1 0 2.3-5.7M4 4v5h5"/>',x:'<path d="M6 6l12 12M18 6 6 18"/>',
  target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r=".8"/>',cap:'<path d="M2 9.5 12 5l10 4.5L12 14 2 9.5zM6 11.5V16c3.5 2.7 8.5 2.7 12 0v-4.5M22 9.5V15"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',moon:'<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>',cal:'<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>',
  copy:'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M4 16V6a2 2 0 0 1 2-2h10"/>',house:'<path d="M3 11.5 12 4l9 7.5M6 10v10h12V10M10 20v-6h4v6"/>',tool:'<path d="M14.5 6.5a4 4 0 0 1 5-3l-2.5 2.5 1 2 2 1 2.5-2.5a4 4 0 0 1-5.5 5L8 20.5a2 2 0 0 1-3-3l9-9z"/>',
  land:'<path d="M3 20h18M12 4v11M7.5 10.5 12 15l4.5-4.5"/>',slow:'<path d="M11 5v14L3 12l8-7zM21 5v14l-8-7 8-7z"/>',fast:'<path d="M13 5v14l8-7-8-7zM3 5v14l8-7-8-7z"/>',
  ruler:'<path d="m3 16 13-13 5 5L8 21l-5-5zM8 11l2 2M11 8l3 3M14 5l2 2"/>',chat:'<path d="M4 5h16v11H10l-4 4v-4H4V5z"/>',
  tel:'<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 18h2"/>',film:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3V9z"/>',help:'<circle cx="12" cy="12" r="9"/><path d="M9.5 9.500a2.5 2.5 0 1 1 3.5 2.300c-.7.3-1 .8-1 1.700M12 16.800v.2"/>',
  gear:'<path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.7"/><circle cx="8" cy="17" r="2.7"/>',monument:'<path d="M3 9l9-5 9 5H3zM5 9v8M10 9v8M14 9v8M19 9v8M3 20h18"/>',zon:'<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.400M18.4 5.6 17 7M7 17l-1.4 1.40"/>',
  home:'<path d="M3 11.5 12 4l9 7.500M6 10v10h12V10"/>',
  vlam:'<path d="M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 3-7 1 1 2 2 2 4 1-2 2-5 1-8z"/>',ulv:'<path d="M3 9h18M12 9v9M9 19h6M9 9l3-4 3 4"/>',
  mast:'<path d="M12 3v18M12 3 8 21M12 3l4 18M9.6 14h4.800M8.700 18h6.600"/>',wind:'<path d="M12 10v11M12 10V3M12 10l6 3.500M12 10l-6 3.500"/>',brug:'<path d="M2 17h20M6 17V6M18 17V6M2 13c2-1 3-4 4-7 2 5 10 5 12 0 1 3 2 6 4 7"/>',
  water:'<path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11z"/>',duin:'<path d="M2 19c4 0 5-9 9-9s5 9 11 9H2z"/>',stadion:'<ellipse cx="12" cy="9" rx="9" ry="4"/><path d="M3 9v6c0 2 4 4 9 4s9-2 9-4V9"/>',kantoor:'<path d="M5 21V4h9v17M14 9h5v12M3 21h18M8 8h3M8 12h3M8 16h3"/>',
  kerk:'<path d="M12 2v5M10 4h4M8 21V11l4-4 4 4v10M3 21v-6l5-3M21 21v-6l-5-3M2 21h20"/>',kasteel:'<path d="M4 21V7h3v2h3V7h4v2h3V7h3v14H4zM10 21v-5h4v5"/>',schotel:'<path d="M2 12c0-2 4.500-3 10-3s10 1 10 3-4.500 3-10 3-10-1-10-3zM7 9a5 4 0 0 1 10 0M12 15v6"/>',
  drone:'<circle cx="6" cy="6" r="3"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="18" r="3"/><path d="m8 8 8 8M16 8l-8 8"/>',vlieger:'<path d="M3 9 12 4l9 5-9 2-9-2zM12 11v3M10 17l2-3 2 3"/>',lier:'<circle cx="6" cy="17" r="3"/><path d="M8 15 21 4M9 20h12"/>',
  zoek:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
  route:'<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h6a3 3 0 0 0 0-6h-4a3 3 0 0 1 0-6h6"/>'};
export const ico=(k,c='')=>`<svg class="ic ${c}" viewBox="0 0 24 24" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICO[k]}</g></svg>`;
/* #81 (testpanel 6 dec: 'mix van emoji en iconen'): gekleurde emoji worden lijn-iconen, op één plek vlak vóór het tekenen. De teksten zelf (NOTICE, TASK) houden hun emoji; tekst binnen een tag blijft ongemoeid. */
const LIJN={'🗼':'mast','🌀':'wind','💨':'vlam','🛸':'schotel','🛩':'drone','🌉':'brug','💧':'water','🏜':'duin','🏟':'stadion','🏢':'kantoor','🏭':'kantoor','🔬':'kantoor','⛪':'kerk','🏰':'kasteel','🪁':'vlieger','🪢':'lier','🛺':'ulv','🎯':'target','📻':'radio','📡':'xpdr','⚠':'warn','❌':'x','✅':'ok','🎓':'cap','📘':'book','🚫':'ban','🕐':'clock','🕙':'clock','🌙':'moon','📋':'copy','📅':'cal','🔄':'again','🏘':'house','🔶':'clr','🛬':'land','🛠':'tool','📏':'ruler','🧭':'route','💬':'chat','📱':'tel','🎬':'film','❓':'help','⚙':'gear','🏛':'monument','🌤':'zon','⌂':'home','🎉':'ok'},LIJN_RE=new RegExp('<[^>]*>|(?:'+Object.keys(LIJN).join('|')+')\uFE0F?','gu');
/* snelle weg: de meeste teksten (1400 kaartlabels bij het laden) hebben geen emoji; dan de dure reeks alternatieven overslaan */
const EMO=/[\u2300-\u23FF\u2600-\u27BF\u274C\uD83C-\uD83E]/;
export const lijn=h=>klik(!EMO.test(h)?h:h.replace(LIJN_RE,m=>m[0]==='<'?m:ico(LIJN[m.replace('\uFE0F','')],'li')));
/* #175: 'Tik op de kaart' op een laptop met muis is 'Klik'; tekst binnen een tag blijft ongemoeid */
let MUIS=false;
export const zetMuis=v=>{MUIS=v;};
export const klik=h=>MUIS?h.replace(/<[^>]*>|\b([Tt])ik(?= (?:op|het|een|verder|je)\b)/g,(m,t)=>t?(t==='T'?'Klik':'klik'):m):h;
