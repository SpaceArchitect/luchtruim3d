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
export const LCGLSL=`float lcH(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float lcN(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(lcH(i),lcH(i+vec2(1.0,0.0)),f.x),mix(lcH(i+vec2(0.0,1.0)),lcH(i+1.0),f.x),f.y);}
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
  /* Christian 8 dec: geen lappendeken van gelijke vierkantjes; grasland één kleur (percelen uit OSM: later, BACKLOG) */
#elif LC==5
  vec2 id=floor(p*28.0);c*=mix(1.0,0.9+0.16*lcH(id),near*fine);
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
