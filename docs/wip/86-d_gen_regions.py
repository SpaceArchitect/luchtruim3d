# #86 vangnet (geparkeerd 7 dec). Registratie in det-lijst: ('reeks landelijk', d_gen_regions) na ('missiegenerator', d_generator)
async def d_gen_regions(a):  # #86 (Christian 5 dec, #39 punt 7): de gegenereerde reeks en de dagelijkse uitdaging niet alleen in Brabant. Klasse: over niveau 3–10
    # en over 7 dagen ligt een flink deel van de doelen buiten het kerngebied (Brabant/Rivierenland, 4,75–6,15° O, 51,2–52,15° N); niveau 1–2 blijft daarbinnen (beginners).
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    js = """(arr)=>{const v=window.__vfr,[x0,n0]=v.proj(4.75,51.2),[x1,n1]=v.proj(6.15,52.15),out=[];for(const [ac,L,seed] of arr){const m=seed?v.genDay(ac,seed):v.genMission(ac,L);if(!m){out.push([ac,L,seed,null,null]);continue}const nm=m.legs[m.legs.length-1],g=v.MPT()[nm];out.push([ac,L,seed,nm,!(g[0]>=x0&&g[0]<=x1&&g[1]>=n0&&g[1]<=n1)])}return out}"""
    r = await a.ev(js, [[ac, L, 0] for ac in ('glider', 'motor') for L in range(1, 11)])
    got = [x for x in r if x[3]]
    ok(len(got) == len(r), f'niveau zonder missie (de reeks mist een stap; testpoort 7 dec: zweef niveau 7): {[x[:2] for x in r if not x[3]]}')
    ok(not [x for x in got if x[1] <= 2 and x[4]], f'niveau 1–2 buiten het kerngebied (beginners): {[x for x in got if x[1] <= 2 and x[4]]}')
    out = [x for x in got if x[4]]
    ok(len(out) >= 6, f'reeks blijft in Brabant: maar {len(out)} van {len(got)} doelen buiten het kerngebied: {[(x[1], x[3]) for x in got]}')
    d = await a.ev(js, [['glider', 4, s] for s in range(20261207, 20261214)])
    dg = [x for x in d if x[3]]
    ok(len(dg) >= 5 and sum(1 for x in dg if x[4]) >= 3, f'dagelijkse uitdaging blijft in Brabant: {[(x[2], x[3], x[4]) for x in d]}')

