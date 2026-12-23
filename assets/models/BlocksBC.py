"""Diagonal office slab, bent shopping street wing and bridge to block A.
The slab's local axes run from the south corner towards the court and across to A.
"""
from ornament import *
from site_levels import base


def materials(m):
    m.mat("Cream", "Concrete", (204, 200, 192))
    m.mat("Stone", "Limestone", (192, 187, 178))
    m.mat("Glass", "Glass", (118, 133, 140), .16)
    m.mat("Green", "Glass", (62, 84, 84), .14)
    m.mat("Rail", "Glass", (164, 193, 193), .14, .62, shadow=False)
    m.mat("Spandrel", "Glass", (111, 126, 133), .15)
    m.mat("Shop", "Glass", (54, 68, 72), .12)
    m.mat("Mauve", "SmoothPlastic", (124, 109, 107))
    m.mat("Fin", "Metal", (131, 116, 111))
    m.mat("Eave", "Metal", (91, 83, 83))
    m.mat("Joint", "Metal", (58, 61, 62))
    m.mat("Bronze", "Metal", (145, 119, 92), .12)
    m.mat("Roof", "Concrete", (172, 168, 163))
    m.mat("Plant", "Metal", (190, 190, 187))
    m.mat("Solar", "Glass", (30, 39, 58), .14)
    m.mat("Lattice", "Metal", (218, 207, 189))


def strip(e, a, b, d, z):
    return [e.plan(a, d), e.plan(b, d), e.plan(b, z), e.plan(a, z)]


def rail(m, r, y):
    m.wall("Rail", r, y, y + 1.12)
    m.wall("Rail", offset(r, -.045), y, y + 1.12, inward=True)
    m.moulding("Plant", r, [(-.07, y + 1.09), (.03, y + 1.09), (.03, y + 1.15), (-.07, y + 1.15)])
    for e in edges(r):
        for t in bays(e.L, 2.25)[1:-1]:
            m.panel("Plant", e, t - .016, t + .016, y, y + 1.09, .035)


def sash(m, e, a, b, y, h, d, opened):
    """Top-hung vent. A dark reveal remains visible behind the tilted glass."""
    m.panel("Joint", e, a, b, y, y+h, d)
    p = d + (.29 if opened else .06)
    a += .068
    b -= .068
    y += .065
    top = y+h-.13
    m.quad("Glass", e.at(a,y,p), e.at(a,top,d+.04), e.at(b,top,d+.04), e.at(b,y,p))
    if opened:
        m.rib("Joint", e, a-.05,b+.05,y-.07,y,d,p+.02,"fb")
        m.tri("Joint",e.at(a,y,d),e.at(a,top,d),e.at(a,y,p))
        m.tri("Joint",e.at(b,y,p),e.at(b,top,d),e.at(b,y,d))


def piers(m, e, n, y0, y1, glass="Glass", pier=1.06, depth=.5, vents=True, pads=None, cap=.4):
    """Precast units with an asymmetric reveal, seam and narrow chamfer at the face."""
    pad, pad1 = pads or (min(.68, .065*e.L),)*2
    p = (e.L-pad-pad1)/n
    pier = min(pier, cap*p)
    mid = (y0+y1)*.5
    m.panel(glass, e, 0,e.L,y0,y1,-depth)
    # Lintel and sill bands close every window inside the stone frame.
    for u,v in ((y0,y0+.22),(y1-.5,y1)):
        m.rib("Cream",e,0,e.L,u,v,-depth,-.03,"ftb")
    for f in (.06,.3,.415,.59,.71,.9):
        y = y0+(y1-y0)*f
        m.panel("Joint",e,0,e.L,y-.031,y+.031,-depth+.045)
    for i in range(n+1):
        x = pad + i*p
        a,b = (x-pier/2 if i else 0), (x+pier/2 if i<n else e.L)
        s = min(.24,.1*p) if i else 0
        m.rib("Cream", e, a,b,y0,y1,-depth,.015,"r")
        m.quad("Cream",e.at(a-s,y0,-depth),e.at(a-s,y1,-depth),e.at(a,y1,.015),e.at(a,y0,.015))
        m.panel("Cream",e,a,b,y0,y1,.015)
        m.panel("Roof",e,a,b,mid-.025,mid+.025,.05)
        if b-a > .6:
            m.fin("Stone",e,b-.14,.11,y0,y1,.015,.084)
        if vents and i < n and i%3 == 1:
            for f in (.065, .718):
                sash(m,e,b+.035,b+p-pier-s-.025,y0+f*(y1-y0),.218*(y1-y0),-depth+.087,i%6==1)


def cornice(m, r, y, height, reach, key="Eave", inset=1):
    m.moulding(key,r,[(-inset,y),(reach-.25,y+.09),(reach-.25,y+.21),(reach,y+.21),
                      (reach,y+height),(-inset,y+height)])
    m.wall("Joint",offset(r,reach+.038),y+.26,y+.32)


def local(u, v):
    return 241.4 + (u + v) / sqrt(2), 102.7 + (v - u) / sqrt(2)


# Traced plan and rectified satellite view agree on a body 20.4 m wide. The front
# plane of the south-west end stands 9 m before the rear one.
S, T, U, V, W, X = [local(*p) for p in ((2.4, -1.4), (2.4, -13.4), (11.5, -13.4), (11.5, -21.8), (83, -21.8), (83, -1.4))]
SLAB = ccw([S, T, U, V, W, X])
K0 = local(65, -21.8)
BEND = ccw([K0, (257.6, 30.7), (235, 30.3), (235.3, 10.6), (266.5, 11), W])
# The projecting wing is part of the podium perimeter, with no wall across the join.
LINK = [local(u, v) for u, v in [(22.8, -1.4), (22.8, 41.7), (52, 41.7), (52, -1.4)]]
POD = ccw([S,T,U,V,W,X]+LINK[::-1])
LEVELS = (27.5, 35.8, 44.6, 52.9, 61.6, 70.2, 78.7)
WING = (18.9, 30.5, 39, 43.5, 48, 52, 61)


def bronze(m, e, levels, n):
    """Tower grid: fins stand half a bay in from both corners, every third bay has a vent in each storey."""
    m.panel("Glass",e,0,e.L,levels[0]-1.35,levels[-1]+1.4)
    pitch = e.L/n
    for k, (lo,hi) in enumerate(zip(levels, levels[1:])):
        for i in range(n):
            t = (i+.5)*pitch
            m.fin("Fin",e,t,.36,lo,hi,0,.58)
            if i:
                m.panel("Joint",e,t-pitch/2-.028,t-pitch/2+.028,lo,hi,.077)
            if i%3==1:
                for j in range(2):
                    sash(m,e,t+.18,t+pitch*.5,lo+(hi-lo)*(j*.5+.2),(hi-lo)*.2,.13,(k+j+i)%5==1)
        for j in range(2):
            h = (hi-lo)/2
            y = lo+h*j
            m.panel("Spandrel",e,0,e.L,y+h*.84,y+h,.041)
            for f in (.2,.4,.62,.84,.995):
                m.panel("Joint",e,0,e.L,y+h*f-.022,y+h*f+.022,.086)
    # Fin tails hang below the lowest ledge, short upstands follow the parapet glass.
    for i in range(n):
        t = (i+.5)*pitch
        m.fin("Fin",e,t,.36,levels[0]-1.35,levels[0],0,.58,"b")
        m.panel("Fin",e,t-.09,t+.09,levels[-1],levels[-1]+1.4,.06)


def wing(m, e, n):
    """Bent block: wide bays below, half bays in the three rows under the open loggia."""
    p = (e.L-.5)/n
    m.panel("Glass",e,0,e.L,WING[0],WING[-1])
    for k,(lo,hi) in enumerate(zip(WING, WING[1:])):
        half = k in (3,4,5)
        c = 2 if half else 1
        w = .3 if half else .52
        for i in range(n*c+1):
            t = .25+i*p/c
            m.fin("Fin",e,min(max(t,w/2),e.L-w/2),w,lo,hi,0,.55)
            if i<n*c and (i%6 in (2,3) if half else i%3==1):
                sash(m,e,t+w/2+.03,t+p/c-w/2-.03,lo+.55,1.3,.1,(i+k)%5==0)
        tall = hi-lo>5.5
        for f in ((.12,.3,.48,.52,.7,.88) if tall else (.24,.8)):
            y = lo+(hi-lo)*f
            m.panel("Joint",e,0,e.L,y-.024,y+.024,.064)
        if tall:
            m.panel("Spandrel",e,0,e.L,(lo+hi)/2-.17,(lo+hi)/2+.17,.03)
    for i in range(n+1):
        t = min(max(.25+i*p,.26),e.L-.26)
        m.rib("Fin",e,t-.2,t+.2,61.1,69.7,-.35,.55,"flrk")


def grid(m):
    E = edges(SLAB)
    for x,z,n in [(238,95,4),(237,89,3),(232,83,3),(262,49,25),(293,34,7),(272,70,28)]:
        bronze(m, nearest(E,x,z), LEVELS, n)
    for y in LEVELS:
        # The blade projects past the fins, with a thin bright arris.
        m.moulding("Fin",SLAB,[(0,y-.16),(.74,y-.09),(.74,y+.09),(0,y+.12)])
        m.wall("Mauve",offset(SLAB,.772),y+.02,y+.075)
    m.moulding("Plant",SLAB,[(-.12,80.06),(.06,80.06),(.06,80.18),(-.12,80.18)])
    m.flat("Eave",SLAB,LEVELS[0]-1.35,False)
    m.wall("Eave",offset(SLAB,-.14),78.7,80.1,inward=True)
    m.flat("Roof",SLAB,78.7)
    m.collider(SLAB,LEVELS[0]-1.35,78.7)
    # The south face of the bent block has five bays, then the smooth lift wall with one glass slot.
    E = edges(BEND)
    south, diag = nearest(E,246,30), nearest(E,264,36)
    west = Edge(south.plan(south.L-16.8),south.q) if south.q[0]<south.p[0] else Edge(south.p,south.plan(16.8))
    blank = Edge(south.p,south.plan(south.L-16.8)) if south.q[0]<south.p[0] else Edge(south.plan(16.8),south.q)
    for e,n in ((nearest(E,275,18),8),(nearest(E,251,11),10),(nearest(E,235,20),6),(west,5)):
        wing(m,e,n)
    for y in WING:
        m.moulding("Fin",BEND,[(0,y-.24),(.6,y-.2),(.6,y+.12),(0,y+.16)])
        m.wall("Joint",offset(BEND,.63),y-.06,y-.01)
    lift(m,blank,diag)
    m.flat("Eave",BEND,WING[0],False)
    m.flat("Roof",BEND,61.05)
    m.collider(BEND,WING[0],61.05)
    # A flat mauve pier runs from the ground to the roof where the two bodies meet.
    e = nearest(edges(SLAB),293,34)
    pier = strip(e,e.L-1.7,e.L+.5,-1,1.2) if hypot(e.q[0]-W[0],e.q[1]-W[1])<1 else strip(e,-.5,1.7,-1,1.2)
    m.prism("Mauve",pier,0,80.6)
    m.collider(pier,0,80.6)


def lift(m, blank, diag):
    d = .74
    for e,a,b in ((blank,0,blank.L+.0),(diag,0,diag.L)):
        slot = (diag.L-3.9,diag.L-2.1) if e is diag and hypot(diag.q[0]-257.6,diag.q[1]-30.7)<1 else ((2.1,3.9) if e is diag else None)
        spans = [(a,b)] if not slot else [(a,slot[0]),(slot[1],b)]
        for u,v in spans:
            m.panel("Mauve",e,u,v,0,71.3,d)
            for t in bays(e.L,3.2,u,v)[1:-1]:
                m.panel("Joint",e,t-.02,t+.02,0,71.3,d+.045)
            for y in np.arange(4,71,4.35):
                m.panel("Eave",e,u,v,y-.02,y+.02,d+.05)
        if slot:
            u,v = slot
            m.panel("Glass",e,u,v,0,71.3,d-.4)
            for t,s in ((u,1),(v,-1)):
                m.rib("Joint",e,t,t,0,71.3,d-.4,d,"r" if s>0 else "l")
            for y in np.arange(1.4,71,1.45):
                m.panel("Joint",e,u,v,y-.03,y+.03,d-.35)
    # Return at the west end of the lift wall.
    e = blank
    t = e.L if hypot(e.p[0]-257.6,e.p[1]-30.7)<1 else 0
    if t: m.rib("Mauve",e,t,t+.05,0,71.3,0,d,"fr")
    else: m.rib("Mauve",e,-.05,0,0,71.3,0,d,"fl")


def podium(m):
    m.flat("Eave",POD,5.45,False)
    m.wall("Eave",POD,5.45,6.12)
    m.wall("Stone",POD,6.12,6.63)
    E = edges(POD)
    counts = {nearest(E,x,z): n for x,z,n in [(238,95,5),(232,83,3),(250,92,8),(271,101,12),(293,34,7),(292,78,12)]}
    link = nearest(E,271,101)
    for e in E:
        n = counts.get(e, round(e.L/3.15))
        for a,b in ((6.63,13.8),(14.96,22.51)):
            pads = None
            if e is link:
                # Twelve windows start at the inner corner; a blank panel ends the wing beside block A.
                near = hypot(e.p[0]-LINK[0][0],e.p[1]-LINK[0][1])<1
                pads = (1,3.9) if near else (3.9,1)
            piers(m,e,n,a,b,pier=1.16,depth=.44,pads=pads)
    for a,b in ((13.8,14.96),(22.51,23.02)):
        m.moulding("Cream",POD,[(-.8,a),(.11,a),(.11,b),(-.8,b)])
    m.moulding("Stone",POD,[(.11,14.11),(.21,14.19),(.21,14.45),(.11,14.55)])
    m.wall("Roof",offset(POD,-1),23.02,23.7)
    cornice(m,POD,23.02,.68,1.37)
    m.flat("Roof",offset(POD,-1),23.7)
    m.collider(POD,5.45,23.7)
    for r,y,top,d in ((SLAB,23.7,26.2,-1.1),(BEND,15.1,18.8,-.7)):
        r1 = offset(r,d)
        for e in edges(r1):
            if r is BEND and (e.n[1]>.5 or (e.n[0]<-.5 and e.n[1]>.2)):
                continue
            m.panel("Green" if r is BEND else "Spandrel",e,0,e.L,y,top)
            for t in bays(e.L,1.5)[1:-1]:
                m.panel("Joint",e,t-.03,t+.03,y,top,.05)
        m.collider(r1,y,top)
    E = edges(BEND)
    south = nearest(E,246,30)
    for e,n in ((nearest(E,275,18),8),(nearest(E,251,11),10),(nearest(E,235,20),6)):
        piers(m,e,n,6.55,14.27)
    west = Edge(south.plan(south.L-16.8),south.q) if south.q[0]<south.p[0] else Edge(south.p,south.plan(16.8))
    piers(m,west,5,6.55,14.27)
    m.panel("Green",Edge(west.plan(0,-.7),west.plan(west.L,-.7)),0,west.L,15.1,18.8)
    m.flat("Eave",offset(BEND,-1.06),6.55,False)
    m.wall("Mauve",offset(BEND,-.91),5.4,14.27)
    m.flat("Roof",offset(BEND,-1.1),15.1)
    cornice(m,BEND,14.27,.83,1.3,inset=1.1)
    m.collider(BEND,6.55,15.1)


def grille(m,e,a,b,y,d):
    """Süleymaniye grille. Alternating long and short facets form a ten-point
    rosette. Neighbouring rings share the kite-shaped pieces at the sides.
    """
    n = max(1,round((b-a)/1.21))
    p = (b-a)/n
    for i in range(n):
        t = a+(i+.5)*p
        knots = [(t+p*(.33 if j%2 else .47)*cos(j*pi/10),
                  y+(.31 if j%2 else .462)*sin(j*pi/10)) for j in range(20)]
        for v,w in zip(knots,knots[1:]+knots[:1]):
            strap(m,"Lattice",e,v,w,.049,d)
        if m.name == "BlocksBC":
            inside = [(t+p*.205*cos(j*pi/5), y+.21*sin(j*pi/5)) for j in range(10)]
            for j,u in enumerate(inside):
                strap(m,"Lattice",e,u,inside[(j+1)%10],.042,d+.036)
                strap(m,"Lattice",e,u,knots[2*j],.038,d+.036)
        for j in (1,3,7,9,11,13,17,19):
            s = 1 if j in (1,3,17,19) else -1
            strap(m,"Lattice",e,knots[j],(t+s*p*.5,y+(.39 if j<10 else -.39)),.052,d)


def frieze_only(m,e,lo,hi,height):
    m.panel("Joint",e,lo,hi,height-1.04,height,.04)
    grille(m,e,lo+.04,hi-.04,height-.52,.108)
    for y in (height-.99,height-.06):
        m.rib("Bronze",e,lo,hi,y-.043,y+.043,0,.195,"ftb")


def mall(m,e,height=5.87,restaurant=False,cafe=False,undercroft=False,rooms=()):
    """Shopping street front. `rooms` = bays that open into a modelled interior, which brings its own glazing: only piers and frieze here."""
    if e.L < 4.9:
        m.panel("Mauve",e,0,e.L,0,height)
        return
    B = bays(e.L,9.06)
    for j,(a,b) in enumerate(zip(B,B[1:])):
        lo,hi = a+.97,b-.97
        mid = (lo+hi)/2
        if j in rooms:
            frieze_only(m,e,lo,hi,height)
            continue
        m.panel("Shop",e,lo,hi,0,height,0)
        if undercroft and j%3 != 1:
            for t in bays(e.L,.33,lo,hi):
                m.fin("Stone" if j%2 else "Bronze",e,t,.16,0,height,0,.27)
            continue
        for t in np.linspace(lo,hi,7)[1:-1]:
            m.fin("Joint",e,t,.085,0,3.73,0,.115)
        for y in (.12,2.75,3.68):
            m.rib("Joint",e,lo,hi,y-.044,y+.044,0,.12,"ftb")
        for t in [mid-.139,mid+.139]:
            m.rib("Bronze",e,t-.031,t+.031,.89,1.71,.09,.22,"flrtbk")
            for y in (.92,1.68):
                m.rib("Bronze",e,t-.036,t+.036,y-.04,y+.04,0,.1)
        m.rib("Eave",e,lo,hi,3.72,height-1.04,0,.16,"ftb")
        frieze_only(m,e,lo,hi,height)
        if restaurant:
            m.extrude("Wine",e,mid,[(0,4.6),(1.57,3.61),(1.57,3.25),(1.69,3.25),
                                  (1.69,3.68),(0,4.73)],hi-lo)
            for t in np.linspace(lo+.13,hi-.13,4):
                m.beam("Joint",e.at(t,3.05),e.at(t,3.58,1.59),.065,caps=False)
        if cafe and j==0:
            m.rib("Stone",e,lo,hi,3.73,4.39,.16,.24)
            m.sign(e,mid,4.06,.29,min(6,hi-lo-.23),.68,"MOAK   CAFFÈ ITALIANO",(59,48,44))
        if cafe and j==1:
            for t in (mid-2.29,mid+2.29):
                m.fin("Bronze",e,t,.39,0,4.25,0,.71)
            m.rib("Bronze",e,mid-2.51,mid+2.51,4.16,4.57,0,.85)
            revolving(m,e,mid,0,.17,1.87,4,glass="Shop")
            m.collider(strip(e,mid-1.65,mid+1.65,0,1.71),0,4)
    for i,t in enumerate(B):
        lo,hi = max(t-.97,0),min(t+.97,e.L)
        m.rib("Fin",e,lo,hi,0,height,0,.202,"flr")
        for x in (t-.71,t-.24,t+.24,t+.71):
            if x<0 or x>e.L: continue
            m.fin("Mauve",e,x,.294,0,height,.202,.58)
            m.panel("Stone",e,x-.139,x-.077,0,height,.618)
            m.rib("Eave",e,x-.182,x+.182,0,.14,.202,.655,"flrt")
        m.collider(strip(e,lo,hi,0,.52),0,height)


def basement(m,r):
    """Road-side service levels, recessed behind the deck colonnade."""
    bottom = min(base(*p) for p in r)
    for e in edges(r):
        low = min(base(*e.p),base(*e.q))
        m.panel("Shop",e,0,e.L,low,0)
        for y in np.arange(-.6,low,-3.8):
            m.rib("Eave",e,0,e.L,y,y+.58,0,.22,"ftb")
            for k in range(1,8):
                h = y-k*.4
                if h>low: m.panel("Fin",e,0,e.L,h,h+.092,.058)
        for t in bays(e.L,6.6)[1:-1]:
            m.fin("Cream",e,t,.7,low,0,0,.46)
    m.collider(r,bottom,0)


def ground(m):
    r = ccw([local(13,-21.8),*BEND[:-1],W,X,local(52,-1.4),local(52,34),
             local(28,34),local(28,-6),local(12,-6),local(12,-13),local(13,-13)]) if hypot(BEND[-1][0]-W[0],BEND[-1][1]-W[1])<1 else None
    if r is None:
        i = min(range(6),key=lambda k:hypot(BEND[k][0]-W[0],BEND[k][1]-W[1]))
        ring = [BEND[(i+1+k)%6] for k in range(5)]
        if hypot(ring[0][0]-K0[0],ring[0][1]-K0[1])>1: ring.reverse()
        r = ccw([local(13,-21.8),*ring,W,X,local(52,-1.4),local(52,34),
                 local(28,34),local(28,-6),local(12,-6),local(12,-13),local(13,-13)])
    shops = offset(r,-.81)
    E = edges(shops)
    for e in E:
        mall(m,e,5.45,cafe=e is nearest(E,275,18),
             undercroft=e in [nearest(E,*q) for q in ((275,98),(281,106),(251,86))])
    m.collider(shops,0,5.45)
    m.flat("Joint",shops,5.35)
    basement(m,offset(shops,-.84))
    # A sloping soffit and a square diagonal relief on the street side.
    cornice(m,BEND,5.48,1.07,2.57,inset=1.05)
    cornice(m,POD,5.54,.54,.81,inset=.22)
    for e in edges(BEND):
        for t in bays(e.L,1.56)[1:-1]:
            for q in (-1,1):
                m.beam("Fin",e.at(t-.71*q,5.43,.31),e.at(t+.71*q,5.47,1.83),.057,caps=False)
            m.rib("Fin",e,t-.04,t+.04,5.44,5.57,-.62,2.22,"lrb")
    # Round columns under the link, with a recessed slatted screen behind.
    for u,v in [(25,v) for v in (3.5,11.8,20.1,28.4,36.7)]+[(u,38.6) for u in (33,42,50)]:
        x,z = local(u,v)
        m.prism("Cream",circle(x,z,.83,18),-.09,5.45,top=False)
        m.prism("Stone",circle(x,z,.95,18),-.08,.27)
        m.collider(obb(x,z,1.5,1.5),0,5.45)
    for u,v in ((3.6,-2.8),(3.6,-12.2),(12.6,-20.6),(18,-2.8)):
        m.prism("Cream",obb(*local(u,v),1.38,1.38,-45),-.1,5.45,top=False)
        m.collider(obb(*local(u,v),1.38,1.38,-45),0,5.45)


def louvres(m,r,y0,y1,step=.36):
    m.prism("Joint",r,y0,y1,top_key="Roof")
    for e in edges(r):
        for y in np.arange(y0+.16,y1-.12,step):
            m.rib("Eave",e,0,e.L,y,y+.12,0,.155,"ftb")
        for t in bays(e.L,2.8)[1:-1]:
            m.fin("Fin",e,t,.11,y0,y1,0,.22)


def condenser(m,e,t,d,y,w=2.4,h=1.63):
    r = strip(e,t-w/2,t+w/2,d-w,d+w)
    m.prism("Plant",r,y,y+h)
    for s in (-1,1):
        c = e.plan(t,d+s*w/2)
        m.prism("Joint",circle(*c,w*.413,12),y+h,y+h+.12)
        m.flat("Eave",circle(*c,w*.31,12),y+h+.16)
        m.flat("Plant",circle(*c,w*.09,8),y+h+.21)
    for q in edges(r):
        m.panel("Fin",q,.14,q.L-.14,y+.19,y+h-.26,.052)


def panels(m,e,t,d,y,nx,nz):
    """Tilted dark PV glass, exposed metal underside and standing rails."""
    for i in range(nx):
        for j in range(nz):
            a,b = t+2.17*i,d+1.32*j
            P = [e.at(a+x,y+.24+x*.19,b+z) for x,z in ((0,0),(2,0),(2,1.23),(0,1.23))]
            m.quad("Solar",*P)
            m.quad("Eave",*P[::-1])
        for x in (.14,1.84):
            m.rib("Plant",e,a+x,a+x+.072,y,y+.24+x*.19,d,d+nz*1.32,"flrk")


def lid(m, key, ring, y, edge, reach, inner=0.0, rise=1.35, holes=(), fascia="Stone"):
    """Oversailing roof with a thin edge: the soffit climbs from the wall line to the fascia."""
    eave = offset(ring, reach)
    m.moulding("Eave", ring, [(-inner,y-rise),(reach,y-edge)])
    m.flat("Eave", offset(ring,-inner), y-rise, False)
    m.wall(fascia, eave, y-edge, y)
    m.flat(key, eave, y, True, [ccw(h) for h in holes])
    for h in holes:
        well(m, h, y)
    m.collider(eave, y-rise, y)


def well(m, r, y, deep=1.5):
    r = ccw(r)
    m.wall("Joint", r, y-deep, y, inward=True)
    m.flat("Shadow" if "Shadow" in m.mats else "Joint", r, y-deep)


def braces(m, r, y, pitch=6.5, grate=True):
    """White K bracing across a long roof opening, with the row of slats along its inner edge."""
    E = sorted(edges(r), key=lambda e: -e.L)[:2]
    e, w = E[0], min(q.L for q in edges(r))
    B = bays(e.L, pitch)
    for a,b in zip(B,B[1:]):
        c = (a+b)/2
        m.beam("Plant",e.at(a,y-.3,-.1),e.at(c,y-.3,.1-w),.2,caps=False)
        m.beam("Plant",e.at(c,y-.3,.1-w),e.at(b,y-.3,-.1),.2,caps=False)
    for t in B[1:-1]:
        m.beam("Plant",e.at(t,y-.34,0),e.at(t,y-.34,-w),.2,caps=False)
    if grate:
        for t in np.arange(.8,e.L-.5,1.15):
            m.rib("Plant",e,t,t+.42,y-1.1,y-.5,-w+.1,-w+1.1,"flrt")


def solar(m, plan, y, blocks):
    """Dark module fields: one tilted sheet per block with pale joints. blocks = (u0, u1, v0, v1, columns, rows)."""
    for a,b,c,d,nx,nz in blocks:
        P = [(*plan(u,v),h) for u,v,h in ((a,c,y+.25),(b,c,y+.25),(b,d,y+.62),(a,d,y+.62))]
        q = [(x,h,z) for x,z,h in P]
        up = np.cross(np.subtract(q[1],q[0]),np.subtract(q[2],q[0]))[1]>0
        q = q if up else q[::-1]
        m.quad("Solar",*q); m.quad("Eave",*q[::-1])
        def bar(p0,p1):
            (x0,z0),(x1,z1) = plan(*p0),plan(*p1)
            f = lambda v: y+.29+.37*(v-c)/(d-c)
            m.beam("Plant",(x0,f(p0[1]),z0),(x1,f(p1[1]),z1),.09,.03,caps=False)
        for i in range(nx+1): bar((a+(b-a)*i/nx,c),(a+(b-a)*i/nx,d))
        for i in range(nz+1): bar((a,c+(d-c)*i/nz),(b,c+(d-c)*i/nz))


def crane(m, a, b, y):
    """Façade-cleaning crane: slewing post, counterweight and long lattice arm."""
    v = np.subtract(b,a); L = hypot(*v); u = v/L
    m.block("Plant",a[0]-1.1,a[0]+1.1,y,y+.7,a[1]-1.1,a[1]+1.1)
    m.prism("Eave",circle(*a,.42,8),y+.7,y+3.1)
    back = np.subtract(a,u*3)
    for s,h in ((-.32,3.1),(.32,3.1),(0,3.85)):
        n = np.array([-u[1],u[0]])*s
        m.beam("Plant",(back[0]+n[0],y+h,back[1]+n[1]),(b[0]+n[0],y+h,b[1]+n[1]),.14,caps=False)
    for i in range(int(L/1.6)):
        p,q = np.add(a,u*i*1.6),np.add(a,u*(i*1.6+.8)); r = np.add(a,u*(i+1)*1.6)
        m.beam("Plant",(p[0],y+3.1,p[1]),(q[0],y+3.85,q[1]),.08,caps=False)
        m.beam("Plant",(q[0],y+3.85,q[1]),(r[0],y+3.1,r[1]),.08,caps=False)
    m.prism("Eave",obb(back[0],back[1],1.8,1.3,degrees(atan2(u[1],u[0]))),y+2.7,y+4.1,bottom=True)


def crown(m):
    # Tower: blade columns, a louvred plant box that leaves the south-west end open, thin flat roof.
    box = ccw([local(*p) for p in ((13.6,-20.2),(81.4,-20.2),(81.4,-3),(13.6,-3))])
    for e in edges(box):
        m.panel("Joint",e,0,e.L,78.7,86.9)
        for y in np.arange(78.95,83.4,.42):
            m.rib("Eave",e,0,e.L,y,y+.2,0,.16,"fb")
        for t in bays(e.L,1.02)[1:-1]:
            m.panel("Eave",e,t-.03,t+.03,83.6,86.7,.05)
        for y in (83.55,84.3,85.05,85.8,86.6):
            m.panel("Eave",e,0,e.L,y-.03,y+.03,.06)
        for t in bays(e.L,8.6):
            m.fin("Eave",e,min(max(t,.14),e.L-.14),.28,78.7,86.9,0,.24)
    m.collider(box,78.7,86.9)
    for u,v,w,l in ((3.6,-2.9,.6,1.7),(3.6,-11.9,.6,1.7),(12.6,-19.8,.6,1.9),(12.4,-3,.7,.7),(12.6,-14.6,.6,1.6)):
        c = local(u,v)
        m.prism("Mauve",obb(*c,w,l,-45),78.7,87.2,top=False)
    holes = [[local(*p) for p in q] for q in (((50,-5.7),(77.6,-5.7),(77.6,-2.5),(50,-2.5)),((75,-20),(78,-20),(78,-8.6),(75,-8.6)),((58,-20.4),(71.5,-20.4),(71.5,-18),(58,-18)))]
    lid(m,"Roof",SLAB,88.5,.42,1.9,holes=holes)
    braces(m,ccw(holes[0]),88.5); braces(m,ccw(holes[1]),88.5,5.6,False)
    solar(m,local,88.5,[(26,33,-6.6,-5,4,1),(34.4,38.6,-9.4,-5,3,3),(39.4,43.6,-9.4,-5,3,3),(44.4,48.6,-9.4,-5,3,3)])
    e = Edge(local(0,-19.2),local(83,-19.2))
    for t in np.arange(59.6,71,2.6):
        condenser(m,e,t,0,87.1,1.5,1.25)
    m.prism("Eave",[local(*p) for p in ((22,-13.4),(73,-13.4),(73,-13),(22,-13))],88.5,88.74)
    m.prism("Plant",ccw([local(*p) for p in ((8,-17.6),(20,-17.6),(20,-15),(8,-15))]),88.5,89.1)
    crane(m,local(38,-15.4),local(53.5,-16),88.5)

    # Bent wing: open loggia, dark glass set back, flush roof frame with the crane well.
    inner = offset(BEND,-2.6)
    for e in edges(inner):
        curtain(m,e,"Green","Joint",0,e.L,61.05,69.7,0,1.6,2.9)
    m.collider(inner,61.05,69.7)
    pit = [(248,22.2),(262,22.2),(272.4,32.9),(267,38),(260.4,30),(248,29.4)]
    slot = [(267,14.2),(275.5,22.8),(273.5,24.8),(265,16.2)]
    lid(m,"Roof",BEND,71.2,.75,.95,rise=1.5,holes=[pit,slot],fascia="Fin")
    m.moulding("Roof",offset(BEND,.95),[(0,71.2),(0,71.52),(-1.9,71.52),(-1.9,71.2)])
    solar(m,lambda x,z:(x,z),71.2,[(245.9,249.8,12.8,19,3,7),(250.5,254.5,12.8,20.2,2,8),(255.2,261.3,12.8,20.2,3,8),(261.5,263.4,12.8,18.2,1,6)])
    braces(m,ccw(slot),71.2,4.3)
    for i in range(10):
        a = radians(8+i*9.5)
        m.beam("Plant",(251+i*1.35,70.1,23.1),(256+i*1.05,70.1,27.3+i*.35),.16,caps=False)
    crane(m,(266,31),(250.5,26),69.9)
    # Service ducts and rails on the terrace over the bridge.
    g = Edge(LINK[1],LINK[0])
    for i in range(4):
        t = 27+i*3.6
        m.rib("Plant",g,t,t+.86,23.7,24.24,-22,-6.5,"flrtk")
        m.rib("Plant",g,t-1.23,t,23.7,24.24,-10,-9.14,"flrtk")
    for i in range(5):
        condenser(m,g,6.7+4.36*i,-23.4,23.7,2,1.13)


def build():
    m = Model("BlocksBC")
    materials(m)
    grid(m)
    podium(m)
    ground(m)
    crown(m)
    return m


if __name__ == "__main__":
    build().export()
