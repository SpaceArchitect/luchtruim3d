/* Kaartbediening met vinger en muis (#168, #54). Weet niets van de app, behalve wat maakGebaren meekrijgt:
   el = het canvas · camera, controls (OrbitControls: alleen de grenzen) · grens = [x0,n0,x1,n1] van de kaart in km ·
   aan() = is de kaart nu te bedienen · pakt() = de gebruiker pakt de camera (lopende beweging stopt) · kies(e) = één tik op de kaart · minder() = 'minder beweging'. */
import * as THREE from 'three';

/* ---------- #168 kaart op een aanraakscherm: zelfde gebaren als Google Maps (Christian 24 dec) ----------
   één vinger = schuiven (de plek onder je vinger blijft eronder, met uitloop) · knijpen = zoomen rond je vingers · twee vingers draaien = draaien · twee vingers samen omhoog/omlaag = kantelen ·
   dubbeltik = inzoomen op die plek · dubbeltik en vasthouden, dan slepen = zoomen met één vinger · tik met twee vingers = uitzoomen · kompas = noorden boven.
   Muis (Christian 24 dec: 'ook net als Google Maps'): links slepen = schuiven · scrollen of knijpen op het trackpad = zoomen naar de muis · dubbelklik = inzoomen ·
   rechts slepen, of Ctrl/Shift + slepen = draaien (opzij) en kantelen (op en neer). Vliegen: ongewijzigd (rondkijken). OrbitControls houdt alleen de grenzen en het bijwerken over. */
export function maakGebaren({el,camera,controls,grens:[gx0,gn0,gx1,gn1],aan,pakt,kies,minder}){const P=new Map(),v3=()=>new THREE.Vector3(),gr=new THREE.Raycaster(),up=new THREE.Vector3(0,1,0);let g=null,fl=0,tikT=0,tikE=null,vorig=null,anim=0;
  const vd=()=>camera.position.distanceTo(controls.target);
  /* grondpunt onder een plek op het scherm; bij of boven de horizon: een vast, ver punt in die richting (geen sprongen) */
  function grond0(x,y){camera.updateMatrixWorld();gr.setFromCamera(new THREE.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),camera);const o=gr.ray.origin,d=gr.ray.direction,h=Math.hypot(d.x,d.z)||1e-6,cap=vd()*3,k=d.y<-1e-4?Math.min(cap,-o.y/d.y*h):cap;return new THREE.Vector3(o.x+d.x/h*k,0,o.z+d.z/h*k);}
  function schuif(w){const t=controls.target,x=Math.max(gx0-30,Math.min(gx1+30,t.x+w.x))-t.x,z=Math.max(-gn1-30,Math.min(-gn0+30,t.z+w.z))-t.z;t.x+=x;t.z+=z;camera.position.x+=x;camera.position.z+=z;camera.updateMatrixWorld();}
  function pak(A,x,y){schuif(A.clone().sub(grond0(x,y)));}
  function zoom(A,k){const d=vd();k=Math.max(controls.minDistance/d,Math.min(controls.maxDistance/d,k));for(const q of [camera.position,controls.target])q.sub(A).multiplyScalar(k).add(A);camera.updateMatrixWorld();}
  function draai(A,a){for(const q of [camera.position,controls.target])q.sub(A).applyAxisAngle(up,a).add(A);camera.lookAt(controls.target);camera.updateMatrixWorld();}
  function kantel(a){const o=camera.position.clone().sub(controls.target),s=new THREE.Spherical().setFromVector3(o);s.phi=Math.max(.02,Math.min(controls.maxPolarAngle,s.phi+a));camera.position.copy(controls.target).add(o.setFromSpherical(s));camera.lookAt(controls.target);camera.updateMatrixWorld();}
  function stop(){cancelAnimationFrame(fl);cancelAnimationFrame(anim);fl=anim=0;}
  function rustig(ms,f){stop();if(minder()){f(1);return;}const t0=performance.now();let was=0;(function st(){const q=Math.min(1,(performance.now()-t0)/ms),e=1-(1-q)**3;f(e-was);was=e;if(q<1)anim=requestAnimationFrame(st);})();}
  const zoomNaar=(x,y,k)=>{const A=grond0(x,y);rustig(260,de=>zoom(A,k**de));};
  const twee=()=>{const [a,b]=[...P.values()];return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.max(20,Math.hypot(b.x-a.x,b.y-a.y)),h:Math.atan2(b.y-a.y,b.x-a.x),a:{...a},b:{...b}};};
  const hoek=a=>Math.atan2(Math.sin(a),Math.cos(a));
  function begin(t0){if(P.size===1){const p=[...P.values()][0];g={k:'een',A:grond0(p.x,p.y),x0:p.x,y0:p.y,los:false,V:[[performance.now(),p.x,p.y]]};}
    else if(P.size===2){const t=twee();g={k:'twee',s:t,l:t,A:grond0(t.x,t.y),soort:'',draait:false,t0,max:0,n:{}};}else g=null;}
  el.addEventListener('pointerdown',e=>{if(!aan())return;const muis=e.pointerType!=='touch';stop();if(muis||e.isPrimary)P.clear();/* een vinger die nooit 'los' meldde, telt niet meer mee */pakt();P.set(e.pointerId,{x:e.clientX,y:e.clientY});if(P.size===2)GM.meer=true;else if(P.size===1)GM.meer=false;begin(e.timeStamp);
    if(muis&&(e.button||e.ctrlKey||e.shiftKey||e.metaKey)){g={k:'muis',x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY};GM.meer=true;return;}
    if(P.size===1&&vorig&&e.timeStamp-vorig.t<300&&Math.hypot(e.clientX-vorig.x,e.clientY-vorig.y)<40){clearTimeout(tikT);tikE=null;g={k:'dubbel',x0:e.clientX,y0:e.clientY,y:e.clientY,A:grond0(e.clientX,e.clientY),t0:performance.now(),sleept:false};}});
  addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p||!g||!aan())return;p.x=e.clientX;p.y=e.clientY;
    if(g.k==='een'){if(!g.los){if(Math.hypot(p.x-g.x0,p.y-g.y0)<=6)return;g.los=true;}pak(g.A,p.x,p.y);const t=performance.now();g.V.push([t,p.x,p.y]);while(g.V.length>2&&t-g.V[0][0]>90)g.V.shift();return;}
    if(g.k==='muis'){draai(controls.target.clone(),(g.x-p.x)*.3*Math.PI/180);kantel(-(p.y-g.y)*.3*Math.PI/180);g.x=p.x;g.y=p.y;return;}
    if(g.k==='dubbel'){if(!g.sleept&&Math.abs(p.y-g.y0)<=8)return;if(!g.sleept){g.sleept=true;g.y=g.y0+Math.sign(p.y-g.y0)*8;}/* alleen de drempel eraf: op een trage telefoon is de eerste stap groot en telt hij gewoon mee */zoom(g.A,Math.exp(-(p.y-g.y)*.009));g.y=p.y;return;}
    const t=twee(),s=g.s,my=t.y-s.y,mx=t.x-s.x,dh=hoek(t.h-s.h);g.max=Math.max(g.max,Math.hypot(t.a.x-s.a.x,t.a.y-s.a.y),Math.hypot(t.b.x-s.b.x,t.b.y-s.b.y));
    if(!g.soort){g.n[e.pointerId]=(g.n[e.pointerId]||0)+1;if(g.max<12)return;if(Object.keys(g.n).length<2&&g.n[e.pointerId]<3)return;/* de vingers melden zich na elkaar: wacht op de tweede (tenzij die echt stilligt) */const ya=t.a.y-s.a.y,yb=t.b.y-s.b.y;if(Math.sign(ya)!==Math.sign(yb)&&Math.min(Math.abs(ya),Math.abs(yb))<3&&g.max<24&&Math.abs(t.d-s.d)<8)return;/* één vinger beweegt al, de andere nog niet: even wachten */
      g.soort=ya*yb>0&&Math.abs(my)>Math.abs(mx)*1.2&&Math.abs(t.d-s.d)<Math.abs(my)*.6&&Math.abs(dh)<.2&&Math.abs(Math.sin(s.h))<.75?'kantel':'zoom';g.l=g.soort==='kantel'?{...s,y:s.y+Math.sign(my)*Math.min(12,Math.abs(my))}:s;g.h0=s.h;}
    if(g.soort==='kantel'){kantel(-(t.y-g.l.y)*.5*Math.PI/180);g.l=t;return;}
    zoom(g.A,g.l.d/t.d);let a=hoek(t.h-g.l.h);if(!g.draait){const tot=hoek(t.h-g.h0);if(Math.abs(tot)>.14){g.draait=true;}a=0;}if(a)draai(g.A,a);pak(g.A,t.x,t.y);g.l=t;});
  /* scrollen: rustig naar het doel toe (muiswiel = grote stappen, trackpad = kleine) */let wz=0,wA=null,wr=0;
  el.addEventListener('wheel',e=>{if(!aan())return;e.preventDefault();stop();pakt();const px=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?innerHeight:1);wz+=Math.max(-160,Math.min(160,px))*(e.ctrlKey?.008:.0022);wA=grond0(e.clientX,e.clientY);
    if(!wr){let t0=performance.now();(function st(){const t=performance.now(),k=minder()?1:1-Math.exp(-(t-t0+8)/70),d=wz*k;t0=t;wz-=d;if(aan())zoom(wA,Math.exp(d));if(Math.abs(wz)>.002&&aan())wr=requestAnimationFrame(st);else{wr=0;wz=0;}})();}},{passive:false});
  function los(e,weg){if(!P.delete(e.pointerId))return;const q=g;if(P.size===1){/* twee → één vinger: rustig verder schuiven */if(q&&q.k==='twee'&&!weg&&q.max<10&&e.timeStamp-q.t0<300)GM.uit=true;begin(e.timeStamp);if(g){g.los=true;}return;}
    if(P.size)return;g=null;if(weg||!q||!aan()){GM.uit=false;return;}
    if(GM.uit){GM.uit=false;zoomNaar(e.clientX,e.clientY,2);return;}
    if(q.k==='dubbel'){vorig=null;if(!q.sleept)zoomNaar(q.x0,q.y0,.5);return;}
    if(q.k==='een'&&q.los&&!minder()&&q.V.length>1){const n=performance.now(),a=q.V[0],b=q.V[q.V.length-1],dt=(b[0]-a[0])/1000;if(n-b[0]>60||dt<.01)return;const A=grond0(a[1],a[2]),B=grond0(b[1],b[2]),v=A.sub(B).multiplyScalar(1/dt),m=vd()*3;if(v.length()>m)v.setLength(m);if(v.length()<vd()*.05)return;
      let t0=n;(function gl(){const t=performance.now(),d=Math.min(.05,(t-t0)/1000);t0=t;schuif(v.clone().multiplyScalar(d));v.multiplyScalar(Math.exp(-4.5*d));if(v.length()>vd()*.02&&aan())fl=requestAnimationFrame(gl);})();}}
  addEventListener('pointerup',e=>los(e,false));addEventListener('pointercancel',e=>los(e,true));
  /* zeg de browser dat de kaart de aanraking zelf afhandelt: anders brak Chromium een gebaar vlak na uitzoomen halverwege af (24 dec) */for(const k of ['touchstart','touchmove'])el.addEventListener(k,e=>{if(aan()&&e.cancelable)e.preventDefault();},{passive:false});
  const GM={meer:false,uit:false,P,stop,
    /* één tik = sonde, maar pas als er geen tweede tik komt (anders zet dubbeltikken ook de sonde om) */
    tik(e){if(GM.meer||(g&&g.k==='dubbel'))return;if(tikE){clearTimeout(tikT);const q=tikE;tikE=null;kies(q);}const q={clientX:e.clientX,clientY:e.clientY,pointerType:'touch'};vorig={x:q.clientX,y:q.clientY,t:e.timeStamp};/* tijd van de tik zelf: op een trage telefoon komt het bericht later binnen */tikE=q;tikT=setTimeout(()=>{if(tikE===q){tikE=null;if(aan())kies(q);}},260);},
    noord(){const d=controls.target.clone().sub(camera.position),a=Math.atan2(d.x,-d.z),T=controls.target.clone();rustig(350,de=>draai(T,a*de));}};
  return GM;}
