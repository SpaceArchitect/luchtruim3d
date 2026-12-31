/* #198 (Christian 30+31 dec, A55: 'de nieuwe versie stottert nog steeds'). Meting ?fps=lab op zijn telefoon: scherpte 2 = 22 tot 25% van de beelden te laat (p95 45-50 ms), scherpte 1 = 0% (p95 18 ms), met alles aan.
   De telefoon komt dus pixels tekort, niet rekentijd. Daarom: komen er tijdens het vliegen te veel beelden te laat, dan een stap minder scherp, tot het vloeit. De tekst en de labels zijn gewone letters en blijven scherp.
   Helpt minder scherp niet (dan zit het niet in de pixels), dan terug naar scherp en verder afblijven.
   Bewaard op dit toestel (l3d_scherp: stand en datum, geen ID), zodat een volgende vlucht meteen goed begint; na een week weer vanaf scherp proberen. Nooit omhoog tijdens een sessie: dat gaf bij elke poging opnieuw gehaper. */
export const TRAPPEN=[2,1.7,1.4,1.2,1],TRAAG=20/* ms: bij 60 beelden per seconde is dit een gemist beeld */,VENSTER=90,WEEK=7*864e5;
export function maakScherpte({max,zet,lees=()=>null,schrijf=()=>{},nu=()=>Date.now()}){
  const T=[max,...TRAPPEN.filter(q=>q<max-.05)],S={T,i:0,n:0,traag:0,wacht:0,begin:null,vorig:false/* vorige venster ook iets te traag */,helpt:false/* minder scherp loste het op: nooit meer terug */,uit:T.length<2};
  const naar=i=>{S.i=i;S.n=S.traag=0;S.wacht=20/* het wisselen zelf telt niet mee */;zet(T[i]);};
  {const [d,t]=String(lees()||'').split('|').map(Number),i=d&&nu()-t>=0&&nu()-t<WEEK?T.findIndex(q=>q<=d+.01):-1;if(i>0){S.helpt=true;naar(i);}else if(i===0)S.uit=true;/* vorige keer bleek: ligt niet aan de scherpte */}
  const bewaar=()=>schrijf(T[S.i]+'|'+nu());
  /* raw = tijd sinds het vorige beeld (ms); vliegt = er wordt gevlogen en er loopt geen laadscherm */
  S.tik=(raw,vliegt)=>{if(S.uit)return;if(!vliegt){S.n=S.traag=0;S.wacht=20;return;}/* na pauze, melding of laden eerst even op gang komen */if(S.wacht>0){S.wacht--;return;}
    S.n++;if(raw>TRAAG)S.traag++;if(S.n<VENSTER)return;const deel=S.traag/S.n;S.n=S.traag=0;if(deel<=.06){S.vorig=false;if(S.i)S.helpt=true;return;}if(deel<=.15&&!S.vorig){S.vorig=true;return;}/* een korte hik is geen reden */S.vorig=false;
    if(S.begin===null)S.begin=deel;
    if(S.i<T.length-1){naar(Math.min(T.length-1,S.i+(deel>.15?2:1)));bewaar();}
    else{S.uit=true;if(!S.helpt&&deel>S.begin*.8){naar(0);bewaar();}}};
  return S;}
