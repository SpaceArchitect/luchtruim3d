/* Zicht (1 jan, Chris: 'je ziet de nieuwe vlakken verschijnen'): objecten komen geleidelijk in beeld in plaats van met een sprong. Eén regel voor elke laag die per paar kilometer nieuwe objecten klaarzet.
   PUNT = GLSL: drempel per beeldpunt, een vast puntjespatroon; `if(zichtbaar<PUNT)discard;` vervaagt zonder doorzichtigheid, dus zonder sortering of extra tekenwerk (zoals de obstakels, OBZ).
   maakZicht(marge) geeft straal(c, at, klaar): hoever je nu tekent rond c (x,n), als er rond `at` tot `klaar` km objecten klaarstaan. Hij schuift elk beeld met je mee, komt nooit voorbij wat klaarstaat en
   verandert hooguit 50 m per beeld. Zet dus altijd `marge` km meer klaar dan je wilt zien, en ververs binnen die marge. Vangnet: d_geen_sprong. */
export const PUNT='fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(0.06711056,0.00583715))))';
export function maakZicht(marge=2,stap=.05){let r=null,was=null;return (c,at,klaar)=>{const doel=Math.max(0,klaar-marge),sprong=!was||Math.hypot(was[0]-c[0],was[1]-c[1])>3;/* een nieuwe missie hoeft niet geleidelijk */was=[c[0],c[1]];
  r=r===null||sprong?doel:r+Math.max(-stap,Math.min(stap,doel-r));return at?Math.min(r,Math.max(0,klaar-Math.hypot(at[0]-c[0],at[1]-c[1]))):0;};}
