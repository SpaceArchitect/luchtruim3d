/* Shadertekst van de grond (#54): reliëf, bodemsoorten en het in elkaar overlopen van de bomenlagen. Alleen tekst; de uniforms en materialen staan in index.html. */

export const TGLSL=`uniform sampler2D uTH;uniform vec4 uTB;uniform float uTS;uniform float uTK;uniform vec2 uTI;
vec2 terrUV(vec2 xz){return vec2((xz.x-uTB.x)/(uTB.z-uTB.x),1.0-((-xz.y)-uTB.y)/(uTB.w-uTB.y));}
float terrE(vec2 uv){return clamp(min(min(uv.x,1.0-uv.x),min(uv.y,1.0-uv.y))*40.0,0.0,1.0);}
float terrH(vec2 xz){if(uTS<=0.0)return 0.0;vec2 uv=terrUV(xz);if(uv.x<=0.0||uv.x>=1.0||uv.y<=0.0||uv.y>=1.0)return 0.0;return texture(uTH,uv).r*255.0*uTS*terrE(uv);}
float terrShade(vec2 xz){if(uTK<=0.0)return 1.0;vec2 uv=terrUV(xz);if(uv.x<=0.0||uv.x>=1.0||uv.y<=0.0||uv.y>=1.0)return 1.0;
  float l=texture(uTH,uv-vec2(uTI.x,0.0)).r,r=texture(uTH,uv+vec2(uTI.x,0.0)).r,s=texture(uTH,uv+vec2(0.0,uTI.y)).r,nn=texture(uTH,uv-vec2(0.0,uTI.y)).r;
  /* helling in m/m (cel 250 m, 1,25 m per waarde), voor de schaduw 3× overdreven (net als het luchtruim leesbaar, niet realistisch) */
  float k=255.0*1.25/(2.0*250.0)*3.0;vec3 nrm=normalize(vec3(-(r-l)*k,-(nn-s)*k,1.0));vec3 L=normalize(vec3(-0.55,0.6,0.58));
  float d=dot(nrm,L)/L.z;return mix(1.0,clamp(0.35+0.65*d,0.62,1.12),uTK*terrE(uv));}`;
/* #20 bodemsoorten (Christian 7 dec: 'zo veel mogelijk detail voor zo goedkoop mogelijk, MSFS 2004 moet haalbaar zijn'): detail per bodemsoort in de
   fragment shader, op wereldcoördinaten (km), zonder textuur of geometrie: bos = kruinen, heide = paars-bruin met grasplekken, zand = ribbels,
   grasland = lappendeken van percelen, bebouwing = blokjes. Vervaagt met de afstand (geen moiré), dus ver weg het oude egale beeld. lc in mat.userData. */
/* #110 (Christian 8 dec: 'heide moet op heide lijken'): bruine heide met paarse plekken, gele graspollen en zandige paadjes; hier en daar berken en jeneverbessen (treeMk). De varianten bloei/bruin
   zijn 22 dec vervallen (Christian zag geen verschil). */
export const HEIDE_GLSL=`float n=lcN(p*9.0),m=lcN(p*55.0),g=lcN(p*1.7+2.6)*0.7+lcN(p*6.0)*0.3;c=mix(vec3(0.3,0.215,0.155),vec3(0.4,0.235,0.38),smoothstep(0.36,0.6,g));c=mix(c,vec3(0.58,0.5,0.27),smoothstep(0.56,0.82,n)*0.7*mix(0.5,1.0,near));float pd=abs(lcN(p*3.1+vec2(lcN(p*7.0)*0.25))-0.5);c=mix(c,vec3(0.72,0.62,0.44),(1.0-smoothstep(0.006,0.02,pd))*0.6*near);c*=mix(1.0,0.82+0.34*m,near*fine);`;
/* ?grond=kaal = het landschap zonder kavels en straten (#107), om op je eigen telefoon te vergelijken en te meten (?fps=lab) */
const KAAL=typeof location!=='undefined'&&/[?&]grond=kaal\b/.test(location.search);
export const LCGLSL=`float lcH(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float lcN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(lcH(i),lcH(i+vec2(1.0,0.0)),f.x),mix(lcH(i+vec2(0.0,1.0)),lcH(i+1.0),f.x),f.y);}
/* #107: elke wijk heeft een eigen getal (0-1): de kleur van de daken. De grond en de huizen (js/bos.js) gebruiken hetzelfde getal */
float wijk(vec2 p){vec2 w=p+vec2(lcN(p*1.9),lcN(p*1.9+17.3))*0.35;return lcH(floor(w*1.7)+2.9);}
uniform sampler2D uST;uniform vec4 uSA;uniform vec3 uSC;uniform vec2 uSP;uniform float uSF[9];
/* #107: echte straten (js/straten.js): x = 1 midden op straat, 0 = 40 m of verder; y = hoeveel we hier weten (0 = blad niet geladen of te ver weg) */
vec2 straat(vec2 p){if(uSC.z<=0.0)return vec2(0.0);vec2 k=p*uSA.xz+uSA.yw,m=k-uSC.xy;float r=length(k-uSP);if(r>=1.0)return vec2(0.0);ivec2 b=ivec2(mod(floor(k),3.0));return vec2(texture(uST,k/3.0).r,step(0.0,min(min(m.x,3.0-m.x),min(m.y,3.0-m.y)))*uSF[b.y*3+b.x]*(1.0-smoothstep(0.65,1.0,r)));}
uniform sampler2D uKT;uniform vec4 uKA;uniform vec3 uKC;uniform vec2 uKP;uniform float uKF[9];
/* #100: echte percelen (js/percelen.js): rgb = tint (0,5 = gelijk), a = hoeveel perceel hier bekend is. Ze lopen naar de rand van de negen bladen toe over in de berekende kavels en een nieuw blad komt in een seconde op, dus je ziet nergens een blad verschijnen (Christian 1 jan) */
vec4 perceel(vec2 p){if(uKC.z<=0.0)return vec4(0.0);vec2 k=p*uKA.xz+uKA.yw,m=k-uKC.xy;float r=length(k-uKP);if(r>=1.0)return vec4(0.0);/* buiten de negen bladen niets opzoeken: dat scheelt rekentijd */vec4 t=texture(uKT,k/3.0);float in3=step(0.0,min(min(m.x,3.0-m.x),min(m.y,3.0-m.y)));ivec2 b=ivec2(mod(floor(k),3.0));t.a*=step(0.2*t.a,t.g);/* #233: elke perceelkleur heeft minstens 0,37 groen; zwart is dus altijd een fout (van het net, de browser of de grafische kaart) en telt als 'geen perceel' */return vec4(t.rgb/max(t.a,0.01)*2.0,t.a*in3*uKF[b.y*3+b.x]*(1.0-smoothstep(0.65,1.0,r)));}
vec3 lcDetail(vec3 c,vec2 xz,float d){float near=1.0-smoothstep(4.0,22.0,d),fine=1.0-smoothstep(1.5,7.0,d);vec2 p=vec2(xz.x,-xz.y);
#if LC==1
  float n=lcN(p*22.0)*0.55+lcN(p*65.0)*0.45*fine+0.45*(1.0-fine);c*=vec3(0.74,0.8,0.74);c*=mix(1.0,mix(0.72,1.1,n),near);
#elif LC==2
  ${HEIDE_GLSL}
#elif LC==3
  /* #102 (Christian 8 dec: Loonse en Drunense Duinen 'lelijk'): stuifzand als rustig duinveld i.p.v. ribbels/bolletjes. Zachte duinruggen (ruis op 2 schalen)
     met nep-schaduw (helling naar het licht NW, geen geometrie), lichte stuifkuilen en grijsgroene begroeide plekken (helm, korstmos); geen herhalend patroon. */
  vec2 q=p+vec2(lcN(p*1.3),lcN(p*1.3+7.1))*0.35;float h0=lcN(q*3.2)*0.65+lcN(q*8.5)*0.35,h1=lcN((q+vec2(-0.012,0.012))*3.2)*0.65+lcN((q+vec2(-0.012,0.012))*8.5)*0.35;
  float sh=clamp((h0-h1)*14.0,-0.16,0.16);c*=1.0+sh*mix(0.45,1.0,near);c=mix(c,c*vec3(1.05,1.04,1.0),smoothstep(0.55,0.8,h0));
  float gv=smoothstep(0.62,0.82,lcN(p*6.0+3.3))*0.55;c=mix(c,vec3(0.42,0.44,0.27),gv*mix(0.6,1.0,near));c*=mix(1.0,0.95+0.1*lcN(p*40.0),near*fine);
#elif LC==4
  vec4 tx=texture(uTH,terrUV(xz));float du=smoothstep(0.35,0.8,tx.g),sb=smoothstep(0.35,0.8,tx.b)*(1.0-du);
  if(du>0.0){float hb=lcN(p*14.0),gr=lcN(p*48.0);vec3 dc=mix(vec3(0.84,0.82,0.62),vec3(0.66,0.72,0.5),smoothstep(0.35,0.75,gr*0.6+hb*0.4));dc*=mix(1.0,0.86+0.24*hb,near);c=mix(c,dc,du);}
  c=mix(c,vec3(0.95,0.9,0.76),sb);if(du+sb>0.6)return c;
${KAAL?'':`  /* #107: verkaveling. Christian 8 dec wilde geen lappendeken van gelijke vierkantjes, daarom: blokken van ±1,5 km met een kromme rand, elk met een eigen richting, daarin lange smalle kavels van wisselende breedte
     en lengte, tinten dicht bij elkaar, hier en daar een akker en een sloot ertussen. Verzonnen indeling (geen percelen uit een kaart), alleen rekenwerk per pixel: geen textuur, geen driehoeken. */
  {float v=1.0-smoothstep(9.0,42.0,d);vec4 kv=v>0.0?perceel(p):vec4(0.0);if(kv.a>0.97)c*=mix(vec3(0.91,0.94,0.83),kv.rgb*mix(1.0,0.95+0.1*lcN(p*70.0),near*fine),v);else if(v>0.0){vec2 w=p+vec2(lcN(p*0.8),lcN(p*0.8+31.7))*0.9,b=w*0.55;b.x+=0.5*step(1.0,mod(floor(b.y),2.0));vec2 id=floor(b),f=fract(b);float h=lcH(id+3.7),an=(h-0.5)*2.4+0.35;
    vec2 q=mat2(cos(an),-sin(an),sin(an),cos(an))*p;float br=mix(0.085,0.24,lcH(id+9.1)),k=q.x/br+0.12*sin(q.x*9.0+h*6.0),i=floor(k),ln=mix(0.35,1.1,lcH(id+vec2(i,1.3))),m=q.y/ln+lcH(vec2(i,h*7.0)),j=floor(m);
    float t=lcH(vec2(i+id.x*7.0,j+id.y*13.0)+0.5),ak=step(0.74-0.3*lcN(p*0.12),lcH(vec2(t*91.0,h*17.0)));
    vec3 gras=mix(vec3(0.80,0.88,0.72),vec3(0.98,1.0,0.90),t),akker=t<0.45?vec3(1.02,0.95,0.78):t<0.75?vec3(0.87,0.80,0.70):vec3(0.96,1.0,0.66);vec3 g=mix(gras,akker,ak);
    g*=mix(1.0,0.94+0.12*lcN(vec2(q.x*60.0,q.y*5.0)),near*fine);
    float px=d*0.0016+0.0015,e=min(min(fract(k),1.0-fract(k))*br,min(fract(m),1.0-fract(m))*ln),r=min(min(f.x,1.0-f.x),min(f.y,1.0-f.y))*1.6;
    g*=1.0-0.30*(1.0-smoothstep(0.0,px+0.004,e))*min(1.0,0.006/px+0.15);g*=1.0-0.22*(1.0-smoothstep(0.004,px+0.012,r))*min(1.0,0.012/px+0.2);
    g=mix(g,kv.rgb,kv.a);c*=mix(vec3(0.91,0.94,0.83),g,v);}else c*=vec3(0.91,0.94,0.83);}`}
#elif LC==5
${KAAL?'  vec2 id=floor(p*28.0);c*=mix(1.0,0.9+0.16*lcH(id),near*fine);':`  /* #107: bebouwing. De straten zijn echt (OpenStreetMap, js/straten.js); tuinen, daken en tinten ertussen zijn rekenwerk per pixel. Verder weg, of waar het blad er nog niet is, alleen de kleur van het geheel. */
  c*=vec3(0.97,0.965,0.91);c*=mix(1.0,0.93+0.14*lcN(p*9.0),1.0-smoothstep(6.0,20.0,d));float v=1.0-smoothstep(8.0,18.0,d);vec2 s=v>0.0?straat(p):vec2(0.0);v*=s.y;if(v>0.0){float m=(1.0-s.x)*40.0,e=1.5+d*0.9,t=lcH(floor(p*vec2(62.0,71.0))),n=lcN(p*30.0);
    vec3 g=mix(vec3(0.60,0.67,0.50),vec3(0.72,0.73,0.61),n);/* tuinen en plantsoen */
    vec3 dk=wijk(p)<0.55?mix(vec3(0.62,0.42,0.35),vec3(0.76,0.55,0.46),t):mix(vec3(0.49,0.49,0.52),vec3(0.64,0.62,0.63),t);g=mix(g,dk,smoothstep(8.0-e,10.0+e,m)*(1.0-smoothstep(24.0-e,27.0+e,m))*mix(mix(0.35,0.9,step(0.3,t)),0.72,smoothstep(1.5,6.0,d)));
    g=mix(g,vec3(0.86,0.85,0.84),(1.0-smoothstep(4.5,5.5+e,m))*min(1.0,8.0/(5.0+e)));c=mix(c,g,v*0.9);}`}
#elif LC==7
  /* #107: kassen. De vlakken zijn echt (OpenStreetMap, data/kassen.txt) en de richting van het dak ook (langste gevel, in stappen van 22,5 graden in de roodwaarde); glasnokken, paden en tinten zijn rekenwerk per pixel. */
  float an=(floor(c.r*8.0)+0.5)*0.3927,kt=c.g;vec2 q=mat2(cos(an),-sin(an),sin(an),cos(an))*p;vec2 v=vec2(q.x/0.19,q.y/0.096),i=floor(v),f=fract(v);float t=lcH(i+1.7),e=d*0.0016;
  c=mix(vec3(0.50,0.60,0.63),vec3(0.80,0.87,0.89),kt*0.7+t*0.3);c=mix(c,vec3(0.40,0.52,0.38),step(0.88,lcH(i+8.3))*0.45);/* hier en daar zie je het gewas erdoor */
  float pad=min(min(f.x,1.0-f.x)*0.19,min(f.y,1.0-f.y)*0.096);c*=1.0-0.34*(1.0-smoothstep(0.002,0.005+e,pad))*min(1.0,0.006/(e+0.002));
  float nok=1.0-smoothstep(0.0016,0.0055,e);if(nok>0.0){float n=fract(q.y/0.012);c*=mix(1.0,mix(0.86,1.14,step(0.5,n))*(1.0-0.25*(1.0-smoothstep(0.0,0.12,min(n,1.0-n)))),nok);}
#endif
  return c;}`;
/* #158 (Christian 22 dec, A55: bomen verschijnen en verdwijnen). Oorzaak: de lagen (dichtbij, ver, horizon) stonden op eigen plekken en wisselden op afstand van een punt bij het toestel, dus ook vlak voor de camera.
   Nu: (1) een verre boom staat precies op de plek van één boom uit de laag ervoor (per 3×3 en 9×9 cellen één, willekeurig gekozen (pick) zodat er geen rijen ontstaan; zelfde soort, kleur en stand); (2) de lagen vullen elkaar aan: wat de ene krimpt, groeit de andere;
   (3) wisselen hangt af van de afstand tot de camera (uTL: x, n, begin, eind), 7,4–10,2 km. sF/sX = hoeveel een laag tekent op een plek. Vangnet: d_trees_steady. */
export const TREE_LOD=`float cheb(vec2 q){return max(abs(q.x),abs(q.y));}
float sF(vec2 p){return (1.0-smoothstep(uTL.z,uTL.w,length(p-uTL.xy)))*(1.0-smoothstep(4.9,5.75,cheb(p-uTC)));}
float sX(vec2 p){return 1.0-smoothstep(12.8,15.3,cheb(p-uTC));}
vec2 pick(vec2 c){return c*3.0+floor(vec2(lcH(c+5.3),lcH(c+8.1))*2.999);}
float sH(vec2 p){return 1.0-smoothstep(33.0,40.5,cheb(p-uTC));}
`;

/* #107 (proef, ?land=lucht): water en snelwegen zoals je ze uit een vliegtuig ziet. Water is van zichzelf donker groenblauw en spiegelt de lucht, meer naarmate je er vlakker overheen kijkt (sp); een rivier minder, daar spiegelt ook de oever in en zo blijft hij goed te vinden; dichtbij een lichte rimpel.
   Kaartblauw leek op de blauwe volumes van klasse C en D, kaartoranje op 'let op'. Alleen rekenwerk per pixel. */
export const LUCHT=typeof location!=='undefined'&&/[?&](land=lucht|proef=alles)\b/.test(location.search);
export const WATER=0x6fa8dc,SNELWEG=0xf0a33a,ASFALT=0x565a5f;
export const WTGLSL=`float wtH(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float wtN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(wtH(i),wtH(i+vec2(1.0,0.0)),f.x),mix(wtH(i+vec2(0.0,1.0)),wtH(i+1.0),f.x),f.y);}
vec3 waterK(vec2 xz,float d,float sp){vec3 v=normalize(cameraPosition-vec3(xz.x,0.0,xz.y));float f=pow(1.0-clamp(v.y,0.0,1.0),3.0),near=1.0-smoothstep(3.0,14.0,d);
  float g=wtN(xz*0.55)*0.6+wtN(xz*2.1)*0.4,r=(wtN(xz*vec2(34.0,58.0))-0.5)*near;
  vec3 diep=mix(vec3(0.25,0.39,0.47),vec3(0.31,0.46,0.53),g);if(sp<0.5)diep+=vec3(-0.06,-0.02,0.06);return mix(diep,vec3(0.66,0.78,0.87),clamp(0.06+sp*f+0.16*r,0.0,1.0));}`;
