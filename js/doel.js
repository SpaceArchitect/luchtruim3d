/* Het missiedoel in de wereld (#54): baken, ring, wegstrook en label in magenta.
   maakDoel(app) geeft de functies terug. app = zie 'const APP' in index.html. */
import * as THREE from 'three';
import {FT} from 'app/geo';
import {lijn} from 'app/iconen';
import {terr} from 'app/relief';

export function maakDoel(app){
// ---------- missiedoel in de wereld (Boyd 14 nov: "kon de A67 niet vinden") ----------
const goalViz=new THREE.Group();goalViz.visible=false;app.scene.add(goalViz);let GVK=null;
/* Christian 30 dec: niet meer goud, dat leek op 'let op'. Magenta ligt het verst van alle gebieds- en betekeniskleuren, en is de kleur van de koerslijn op een vliegtuig-GPS. */const DOEL_C=0xff2fd6;
const BEAMTX=(()=>{const c=document.createElement('canvas');c.width=4;c.height=128;const g=c.getContext('2d'),gr=g.createLinearGradient(0,0,0,128);gr.addColorStop(0,'rgba(255,47,214,0)');gr.addColorStop(.55,'rgba(255,47,214,.3)');gr.addColorStop(1,'rgba(255,47,214,.7)');g.fillStyle=gr;g.fillRect(0,0,4,128);return new THREE.CanvasTexture(c);})();
const beacon=new THREE.Mesh(new THREE.CylinderGeometry(.14,.32,1,24,1,true).translate(0,.5,0),new THREE.MeshBasicMaterial({map:BEAMTX,transparent:true,depthWrite:false,fog:false,side:THREE.DoubleSide}));beacon.renderOrder=3;
/* #159 (Christian 22 dec, Reusel: maar een stuk van de ring te zien): ring, golf en wegstrook lagen op een vaste hoogte (y=0,07), onder het reliëf. Nu volgen ze het reliëf (terr) en worden ze zoals
   wegen en bos direct na de grond getekend, zonder dieptetest: verderop is het grondraster grof (1,6 km) en stak het er anders alsnog doorheen. Bomen, toestel en luchtruim komen er gewoon overheen (d_goal_ring). */
const gFlat=o=>{const m=new THREE.MeshBasicMaterial({color:DOEL_C,transparent:false,blending:THREE.CustomBlending,blendSrcAlpha:THREE.OneFactor,blendDstAlpha:THREE.OneMinusSrcAlphaFactor,/* anders wordt het canvas daar doorzichtig en de ring lichtgeel */opacity:o,depthWrite:false,depthTest:false,fog:false,side:THREE.DoubleSide});m.userData.goal=1;return terr(m,false);},ribMat=gFlat(.85);
const ring=new THREE.Mesh(new THREE.RingGeometry(.9,1.25,64,2).rotateX(-Math.PI/2),gFlat(.8));ring.position.y=.07;ring.renderOrder=-.1;ring.frustumCulled=false;
const cap=new THREE.Mesh(new THREE.OctahedronGeometry(.45,0).scale(1,1.6,1),new THREE.MeshBasicMaterial({color:DOEL_C,fog:false}));const ripple=new THREE.Mesh(new THREE.RingGeometry(1.1,1.25,64).rotateX(-Math.PI/2),gFlat(.7));ripple.position.y=.08;ripple.renderOrder=-.1;ripple.frustumCulled=false;
app.driftLine.material.dispose();app.driftLine.material=gFlat(.95);app.driftLine.material.color.set(0x1c2024);/* Christian 26 dec: neutraal; oranje en rood betekenen iets anders *//* volgt het reliëf, zoals de doelring */
const goalLbl=app.addLabel('','goal',()=>cap.position.clone().add(new THREE.Vector3(0,.9*cap.scale.y,0)),0);goalLbl.isGoal=true;
function nearestOn(pts,x,n){let b=null,bd=1e9;for(let i=0;i+1<pts.length;i++){const [ax,an]=pts[i],[bx,bn]=pts[i+1],dx=bx-ax,dn=bn-an,L=dx*dx+dn*dn||1;let t=((x-ax)*dx+(n-an)*dn)/L;t=Math.max(0,Math.min(1,t));const px=ax+t*dx,pn=an+t*dn,d=Math.hypot(px-x,pn-n);if(d<bd){bd=d;b=[px,pn];}}return b||pts[0];}
function goalVizTick(t){const g=app.MODE==='fly'&&app.GOAL&&!app.RELAX?app.GOAL:null;
  if(g!==GVK){GVK=g;for(const c of [...goalViz.children]){goalViz.remove(c);if(c.userData.own)c.geometry.dispose();}
    if(g){goalViz.add(beacon,ring,cap,ripple);
      if(g.pts){const pos=[],W=.22;for(const gp of app.GLINES(g))for(let i=0;i+1<gp.length;i++){const [ax,an]=gp[i],[bx,bn]=gp[i+1],L=Math.hypot(bx-ax,bn-an)||1,ox=-(bn-an)/L*W,on=(bx-ax)/L*W,y=.06,K=Math.ceil(L/.25);/* stukjes ≤ 250 m (rastermaat van het reliëf) */
          for(let q=0;q<K;q++){const cx=ax+(bx-ax)*q/K,cn=an+(bn-an)*q/K,ex=ax+(bx-ax)*(q+1)/K,en=an+(bn-an)*(q+1)/K;pos.push(cx+ox,y,-(cn+on),ex+ox,y,-(en+on),ex-ox,y,-(en-on), cx+ox,y,-(cn+on),ex-ox,y,-(en-on),cx-ox,y,-(cn-on));}}
        const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));const rib=new THREE.Mesh(geo,ribMat);rib.userData.own=true;rib.renderOrder=-.1;rib.frustumCulled=false;goalViz.add(rib);}}}
  goalViz.visible=!!g;if(!g)return;
  const [gx,gn]=app.goalNear(g,app.PLANE.x,app.PLANE.n),gy=app.terrY(gx,gn),H=Math.max(gy+1.2,(Math.max(app.PLANE.alt,0)+800)*FT*app.EXAG);// top net boven je eigen hoogte: op de horizon zichtbaar
  beacon.position.set(gx,gy,-gn);beacon.scale.y=H-gy;ring.position.x=gx;ring.position.z=-gn;cap.position.set(gx,H,-gn);
  {const d=Math.hypot(gx-app.PLANE.x,gn-app.PLANE.n).toFixed(1).replace('.',',');const h=`🎯 ${g.name.replace(/^de /,'')} · ${d} km`;if(goalLbl.raw!==h){goalLbl.raw=h;goalLbl.el.innerHTML=lijn(h);goalLbl.w=0;}}
  const k=.5+.5*Math.sin(t/350);beacon.material.opacity=.75+.25*k;ring.scale.setScalar(1);const ph=(t/1600)%1;ripple.position.x=gx;ripple.position.z=-gn;ripple.scale.setScalar(1+ph*2.2);ripple.material.opacity=.7*(1-ph);cap.rotation.y=t/700;
  const dc=app.camera.position.distanceTo(cap.position),sc=Math.max(.8,dc/40);cap.scale.setScalar(sc);beacon.scale.x=beacon.scale.z=Math.max(1,dc/40);}
return {goalViz,beacon,cap,nearestOn,goalVizTick};}
