"""K's three white volumes, the recessed glass link and L's folded green curtain wall.

L is 20 m deep: the traced plan also outlines its deck, but the roof in the satellite view and two
street photos solved together put the rear wall at Z -73.6 and the north-west face on x + z = 236.
"""
import kit
from ornament import *
from BlocksBC import materials, strip, piers, cornice, mall, basement, condenser, louvres, lid, braces, solar, crane

CORE = rect(234.6, 253.5, -94, -43.6)
NORTH = [(234, -101.4), (256.8, -101.4), (258, -100.2), (258, -81.9), (234, -81.9)]
# The south wing overlaps the core: 2.6 m on the court side, 7 m on the west side, where it hides the blank end of the wall
# (drone-05, ne-19 and ne-10, each with a camera fitted to the north wing).
WEST = 233.3                                            # its windows are 0.64 m deep and stay in front of the core wall
SOUTH = [(WEST, -50.6), (243, -50.6), (243, -46.2), (255.7, -46.2), (255.7, -10.3), (254.7, -9.3), (WEST+1, -9.3), (WEST, -10.3)]


def pq(p, q):
    """Plan point from x + z and x - z, the axes of L's diagonal wing."""
    return (p+q)/2, (p-q)/2


EL = [(270, -73.6), (309.8, -73.6), pq(236.2, 456), pq(251.4, 456), pq(251.4, 446.4), pq(264.2, 446.4), (318, -53.8), (270, -53.8)]
SLOT = rect(254, 270.2, -72.4, -56.6)
BARS = [19.9+4.15*i for i in range(10)]


def grid(m, e, n, floors, low, high, h):
    """Deep precast grid: full-height ribs in front, sills 9 cm behind them, windows at the bottom of the cells.
    The north end has thin ribs, 0.7 m deep and splayed on one side; the long sides have wider, shallower ones.
    Tall storeys have a second lintel, a dark void and dark glass: 1.1 m back on the north end, 0.64 m on the long sides, where the
    cheeks are lined dark too, because steep views (ne-10) show little else. Undersides are darker, or the relief is lost in shade."""
    end = e.n[1]<-.99
    side, wide, near, splay = (.62,.36,.7,.25) if end else (.62,.46,.45,0) if n not in (8,20) else (1.4,.62 if n==20 else .8,.45,0)
    deep, lintel, lip = (1.1,.5,0) if end else (.64,.25,.3)
    B, A = np.linspace(side,e.L-side,n+1), e.at
    t0, t1 = side+wide/2, e.L-side-wide/2
    rows, y = [], low+.59
    for count in floors:
        rows.append((y+.17,y+count*h-.17,count)); y += count*h
    lo, hi = rows[0][0], rows[-1][1]
    # Cheeks: one pale strip along the front edge, behind it dark in the tall rows and pale in each run of single ones.
    cheeks = [("Reveal",lo,hi,0,deep)] if end else [("Reveal",lo,hi,0,lip)]
    if not end:
        for a,b,count in rows:
            key = "Reveal" if count==1 else "Soffit"
            if key=="Reveal"==cheeks[-1][0] and len(cheeks)>1: cheeks[-1] = (key,cheeks[-1][1],b,lip,near)
            else: cheeks.append((key,a,b,lip,near if count==1 else deep))
    for u,v,p,q in ((0,t0,low,high),(t1,e.L,low,high),(t0,t1,low,lo),(t0,t1,hi,high)): m.panel("Cream",e,u,v,p,q)
    for i in range(n):
        u,v = B[i]+wide/2, B[i+1]-wide/2
        for key,p,q,d0,d1 in cheeks:
            j,k = u+splay*d0/near, u+splay*d1/near
            m.quad(key,A(j,p,-d0),A(j,q,-d0),A(k,q,-d1),A(k,p,-d1))
            m.quad(key,A(v,p,-d1),A(v,q,-d1),A(v,q,-d0),A(v,p,-d0))
        if i: m.panel("Cream",e,B[i]-wide/2,u,lo,hi)
    m.quad("Reveal",A(t0,lo,0),A(t0,lo,-deep),A(t1,lo,-deep),A(t1,lo,0))
    m.quad("Soffit",A(t0,hi,-deep),A(t0,hi,0),A(t1,hi,0),A(t1,hi,-deep))
    for (_,p,_),(q,_,_) in zip(rows,rows[1:]):
        m.panel("Cream",e,t0,t1,p,q,-.09)
        m.rib("Soffit",e,t0,t1,p,q,-deep,-.09,"b")
        m.rib("Reveal",e,t0,t1,p,q,-deep,-.09,"t")
    for a,b,count in rows:
        if count==1:
            m.panel("Pane",e,t0,t1,a,b,-near)
            for p,q in ((b-.2,b),(a+.66,a+.73)): m.panel("Joint",e,t0,t1,p,q,-near+.06)
            continue
        m.panel("Dark",e,t0,t1,a,b,-deep)
        m.panel("Cream",e,t0,t1,b-.7,b,-lintel)
        m.rib("Soffit",e,t0,t1,b-.7,b,-deep,-lintel,"b")
        m.panel("Joint",e,t0,t1,b-1.8,b-.7,-deep+.07)
        for k in range(1,5):
            y = a+(b-1.8-a)*k/5
            m.panel("Joint",e,t0,t1,y-.03,y+.03,-deep+.07)
        for i in range(1,n,2):
            t = (B[i]+B[i+1])/2
            m.panel("Joint",e,t-.035,t+.035,a,b-1.8,-deep+.13)


def white_grid(m, r, north):
    low, high = 18.9, 96.2 if north else 62.1
    # Rows counted from below: a double storey, then three single ones, repeated.
    floors = [2,1,1,1,2,1,1,1] + ([2,1,1,1,1,1] if north else [])
    h = (high-low-1.26)/sum(floors)
    E = edges(r)
    for e in E:
        # The overlap with the core hides most of the back wall.
        if (north and e.n[1]>.99) or (not north and (e.n[1]<-.99 or e.L<5 and e.n[0]>.9)) or e.L<2:
            m.panel("Cream",e,0,e.L,low,high)
            continue
        n = round((e.L-1)/1.86)
        if north:
            n = 11 if e.n[1]<-.99 else 10 if e.n[0]>.99 else 8
        elif abs(e.n[0])>.99:
            n = 19 if e.n[0]>0 else 20              # 19 counted in drone-46
        grid(m,e,n,floors,low,high,h)
        m.panel("Stone",e,0,e.L,low+.28,low+.32,.06)
    m.flat("Cream",r,low,False)
    m.flat("Gravel",offset(r,-.7),high-.35)
    m.wall("Cream",offset(r,-.7),high-.35,high,inward=True)
    m.flat("Cream",r,high,True,[offset(r,-.7)])
    if north: m.collider(r,low,high)
    else:
        m.collider(rect(WEST,255.7,-46.2,-9.3),low,high)
        m.collider(rect(WEST,243,-50.6,-46.2),low,high)


TOP = 105


def core(m):
    """Plain white panels up to 105. Glass strips run unbroken; only the east side opens into frames."""
    for e in edges(CORE):
        east, west, south = e.n[0]>.9, e.n[0]<-.9, e.n[1]>.9
        low = 6 if west else 61.6 if south else 15.9
        if east:
            # t = 0 lies at the north end, behind the north wing.
            cols = sorted((c-.85,c+.85) for c in (e.L-5.9-3.4*k for k in range(10)))
            m.windows(e,"Core","Strip",cols,[(18.75,94.5)],depth=.2,y0=low,y1=95.6)
            f = e.L/52.8
            gaps = sorted((e.L-b*f,e.L-a*f) for a,b in ((4.7,12.9),(14.7,23.2),(24.9,33.4),(35.3,43.9),(45.6,50.7)))
            m.windows(e,"Core",None,gaps,[(95.9,103.5)],depth=1,y0=95.6,y1=TOP)
            for u,v in gaps:
                for t in bays(e.L,1.6,u,v)[1:-1]:
                    m.fin("Plant",e,t,.13,95.9,103.5,-.95,-.75,"k")
                for y in (98.4,101):
                    m.rib("Plant",e,u,v,y-.06,y+.06,-.9,-.78,"ftbk")
        elif west:
            # Seven strips, nearly up to the roof (ne-10, ne-19). The north wing hides the first 12 m, the south wing the last 7 m.
            hidden = Edge(*[(x,-81.9) if z>-90 else (x,z) for x,z in (e.p,e.q)])
            m.panel("Core",hidden,0,hidden.L,96.2,TOP)
            gap = Edge(*[(x,max(z,-82.8)) for x,z in (hidden.p,hidden.q)])      # beside the wing's glass waist
            m.panel("Core",gap,0,gap.L,15.9,18.95)
            e = Edge(*[(x,-81.9) if z<-90 else (x,z) for x,z in (e.p,e.q)])
            at = lambda z: abs(z-e.p[1])
            cols = sorted((at(-72.8+3.4*k)-.9,at(-72.8+3.4*k)+.9) for k in range(7))
            m.windows(e,"Core","Strip",cols,[(6.7,102.8)],depth=.2,y0=low,y1=TOP)
        elif south:
            cols = [(5.2,6.2),(7.5,8.5)]
            m.windows(e,"Core","Strip",cols,[(62.3,91.6)],depth=.2,y0=low,y1=92)
            m.windows(e,"Core","Joint",[(1.5,8.6)],[(93,102.9)],depth=.3,y0=92,y1=TOP)
            for y in np.arange(93.3,102.8,.5):
                m.rib("Eave",e,1.5,8.6,y,y+.16,-.28,-.06,"ftb")
            for t in bays(e.L,2.05)[1:-1]:
                if not 1.2<t<8.8:
                    m.panel("Joint",e,t-.06,t+.06,low,TOP,.045)
        else:
            # Only the crown clears the north wing; one more open frame sits at its east end (drone-06).
            cols = []
            m.windows(e,"Core",None,[(e.L-5.6,e.L-1.7)],[(97.4,103.5)],depth=1,y0=95.6,y1=TOP)
            for t in (e.L-2.7,e.L-3.65,e.L-4.6): m.fin("Plant",e,t,.13,97.4,103.5,-.95,-.75,"k")
        for u,v in cols:
            y0 = 6.7 if west else 62.3 if south else 18.75
            top = 91.6 if south else 102.8 if west else 94.5
            for y in bays(top-y0,2.15)[1:-1]:
                m.panel("Joint",e,u,v,y0+y-.037,y0+y+.037,-.13)
        for y in np.arange(low+4,TOP-1,4.35):
            spans = [0]+[q for c in cols for q in c]+[e.L] if y<(91 if south else 102.8 if west else 95) else [0,e.L]
            if y>92 and (east or south) or y<97 and not (east or south or west): continue
            if y>97 and not (east or south or west): spans = [0,e.L-6.2]
            for u,v in zip(spans[::2],spans[1::2]):
                m.panel("Eave",e,u,v,y-.03,y+.03,.05)
    # Long plant well behind the frames, open to the sky.
    pit = rect(246.9,252.5,-91.4,-47.6)
    m.flat("Roof",CORE,TOP,True,[pit])
    m.wall("Eave",pit,95.6,TOP,inward=True)
    m.flat("Shadow",pit,95.6)
    m.flat("Core",rect(252.45,253.4,-92,-46),103.5,False)
    for z in np.arange(-88,-48,7.6):
        m.beam("Plant",(246.9,104.4,z),(252.5,104.4,z),.42,caps=False)
    for z in np.arange(-90.5,-62,1.15):
        m.block("Plant",249.7,251,103.9,104.4,z,z+.5)
    e = Edge((249.6,-70),(249.6,-48))
    for i in range(6):
        condenser(m,e,2+3.3*i,0,102.3,2.3,1.4)
    m.moulding("Core",CORE,[(0,TOP),(0,TOP+.42),(-.55,TOP+.42),(-.55,TOP)])
    m.collider(CORE,6,TOP)
    plan = lambda x,z: (x,z)
    solar(m,plan,TOP,[(243.4,245.9,-91,-77.2,2,8),(241.3,242.7,-84,-73,1,6),(238.1,243.6,-57,-46,5,7),(239.9,242.3,-63,-57.6,2,3),(235.9,236.9,-69,-57,1,8)])
    m.block("Plant",237.6,241.8,TOP,TOP+.75,-90,-87.2)
    m.block("Stone",243.6,246,TOP,TOP+.5,-75,-46)
    crane(m,(239.4,-70),(239.4,-86.5),TOP)


# One repeat of the raised star chain, traced from the rectified east-12: x in widths, y in repeats.
KITE = [(.17,.115),(.30,.125),(.50,.205),(.405,.27),(.325,.385),(.17,.355),(0,.30),(.09,.24)]
SIDE = [(.325,.415),(.50,.43),(.50,.57),(.325,.585),(.265,.5)]
BOSS = [(-.17,-.115),(0,-.088),(.17,-.115),(.235,0),(.17,.115),(0,.088),(-.17,.115),(-.235,0)]


def seljuk(m, e, t, w, y0, y1, first, repeat, d, thick=.2):
    """Chain of folded tiles, clipped to y0..y1. `first` is the height of one round boss."""
    def tile(pts, key):
        P = []
        for (a,b),(c,g) in zip(pts,pts[1:]+pts[:1]):        # clip above and below
            P += [(a,b)]
        for lim,s in ((y0,1),(y1,-1)):
            out = []
            for (a,b),(c,g) in zip(P,P[1:]+P[:1]):
                i,j = s*(b-lim)>=0, s*(g-lim)>=0
                if i: out.append((a,b))
                if i!=j:
                    f = (lim-b)/(g-b); out.append((a+f*(c-a),lim))
            P = out
        if len(P)<3: return
        if area(P)>0: P.reverse()
        v = np.array(P,float)
        for i,j,k in kit._ec.triangulate_float64(v,np.array([len(P)],np.uint32)).reshape(-1,3):
            q = [P[i],P[j],P[k]]
            if area(q)>0: q.reverse()
            m.tri(key,*[e.at(a,b,d+thick) for a,b in q])
        for p,q in zip(P,P[1:]+P[:1]):
            m.quad("Stone",e.at(*p,d),e.at(*q,d),e.at(*q,d+thick),e.at(*p,d+thick))
    k0, k1 = floor((y0-first)/repeat)-1, ceil((y1-first)/repeat)+1
    for k in range(k0,k1+1):
        c = first+k*repeat
        tile([(t+x*w,c+y*repeat) for x,y in BOSS],"Tile")
        for s in (-1,1):
            tile([(t+s*x*w,c+y*repeat) for x,y in SIDE],"Tile")
            tile([(t+s*x*w,c+y*repeat) for x,y in KITE],"Tile")
            tile([(t+s*x*w,c+(1-y)*repeat) for x,y in KITE],"Tile")


def cladding(m, e, a, b, y0, y1, d=0.0):
    m.panel("Cladding",e,a,b,y0,y1,d)
    for t in bays(e.L,1.55,a,b)[1:-1]:
        m.panel("Joint",e,t-.028,t+.028,y0,y1,d+.04)
    for y in bays(y1-y0,4.15)[1:-1]:
        m.panel("Joint",e,a,b,y+y0-.028,y+y0+.028,d+.045)


def blades(m, e, a, b, y0, y1, d=0, skip=()):
    m.panel("Teal",e,a,b,y0,y1,d)
    for j,t in enumerate(bays(e.L,1.28,a,b)[1:-1]):
        deep = j%7 in (0,1,4)
        y = y0
        for x,w,lo,hi in sorted(skip,key=lambda q:q[2]):
            if abs(t-x)>w/2+.1: continue
            if lo>y: m.fin("Joint",e,t,.15,y,lo,d,d+.34)
            y = hi
        if y < y1:
            m.fin("Joint",e,t,.15 if deep else .09,y,y1,d,d+(.41 if deep else .19))
        if j%5==1 and not any(abs(t+.33-x)<w/2+.2 for x,w,_,_ in skip):
            m.fin("Fin",e,t+.33,.086,y0,y1,d,d+.27)
    for y in bays(y1-y0,2.075)[1:-1]:
        m.panel("Spandrel",e,a,b,y0+y-.025,y0+y+.025,d+.046)


def bar(m, e, a, b, y, d=0):
    m.rib("Bar",e,a,b,y-.15,y+.15,d,d+.72)


def popouts(m, e, y0, y1, spans, boxes, links=(), d=0.0):
    """Bars, window boxes and upright links; fractions run from left to right in the photograph."""
    x = lambda f: e.L*(1-f)
    holes = [(x(f),w,BARS[k],BARS[k+1]) for k,f,w in boxes]
    blades(m,e,0,e.L,y0,y1,d,holes)
    for y,runs in zip(BARS,spans):
        for u,v in runs: bar(m,e,x(v),x(u),y,d)
    for t,w,lo,hi in holes:
        a,b = t-w/2,t+w/2
        m.recess(e,"Eave","Shadow",a+.22,b-.22,lo+.62,hi-.2,d+.8,.71)
        for u,v,f in ((a,a+.22,"fl"),(b-.22,b,"fr")): m.rib("Bar",e,u,v,lo+.35,hi+.1,d,d+.8,f)
        for u,v,f in ((lo+.35,lo+.62,"fb"),(hi-.2,hi+.1,"ft")): m.rib("Bar",e,a,b,u,v,d,d+.8,f)
    for f,i,j in links:
        m.fin("Bar",e,x(f),.21,BARS[i],BARS[j],d,d+.5)


def rear(m, E):
    # Every length here is read off the rectified photograph of this face (east-12).
    e = nearest(E,328,-92)
    spans = [[(0,1)],[(0,.565),(.72,1)],[(0,.89)],[(0,.32),(.555,.795)],[(0,.535),(.61,1)],[(0,.59),(.76,1)],
             [(0,.26),(.55,.875)],[(0,1)],[(0,.565),(.67,.95)],[(0,.41),(.70,1)]]
    boxes = [(8,.245,4.1),(7,.42,2.9),(7,.88,2.8),(6,.67,4.1),(4,.42,2.9),(4,.88,2.8),(3,.245,4.3),(2,.67,4.2),(1,.436,4.2)]
    curtain(m,e,"Green","Joint",0,e.L,15.9,19.75,0)
    popouts(m,e,19.9,63.93,spans,boxes,[(.70,8,9),(.70,7,8),(.565,7,8),(.55,5,6),(.76,4,5),(.725,0,1),(.78,2,3)])
    # Dark panel wall with the star chain between two pale strips; then the projecting green box.
    e = nearest(E,290,-73.6)
    cut = 14.3
    cladding(m,e,cut,e.L,15.9,69.8)
    for s in (4.7,18.8):
        m.rib("Tile",e,e.L-s-1.75,e.L-s,16.6,68.6,0,.12,"flrt")
    seljuk(m,e,e.L-12.65,6.9,16.2,69.2,18.5,13.0,.02)
    f = Edge(e.plan(0,1.75),e.plan(cut,1.75))
    spans = [[(0,1)],[(0,1)],[(0,1)],[(.5,1)],[(0,.65)],[(0,1)],[(.55,1)],[(0,1)],[(0,.6)],[(0,1)]]
    popouts(m,f,15.9,61.4,spans,[(8,.41,3.1),(6,.77,2.8),(4,.13,2.9),(1,.5,3.1)])
    for t in (0,cut):
        m.rib("Cladding",e,t-.01,t+.01,15.9,61.47,0,1.75,"l" if t else "r")
        m.rib("Cladding",e,t-.01,t+.01,15.9,61.47,0,1.75,"r" if t else "l")
    m.rib("Cladding",e,0,cut,61.4,61.6,0,1.8,"ftb")
    curtain(m,e,"Green","Joint",0,cut,61.6,69.8,0)


def slats(m, e, a, b, y0, y1):
    """Cream uprights in front of dark glass, wide and narrow in turn."""
    m.panel("Green",e,a,b,y0,y1,-.8)
    n = round((b-a)/2.02)
    p = (b-a)/n
    for i in range(n+1):
        w = .98 if i%2 else .56
        t = min(max(a+i*p+(.16 if i%2 else -.1),a+w/2+.04),b-w/2-.04)
        m.fin("Cream",e,t,w,y0,y1,-.8,.02)
        m.panel("Stone",e,t+w/2-.12,t+w/2,y0,y1,.05)
    for y in ((y0*2+y1)/3,(y0+2*y1)/3):
        m.panel("Joint",e,a,b,y-.05,y+.05,-.74)


def layers(m, e):
    a,b = 0,e.L
    curtain(m,e,"Green","Joint",a,b,15.9,19.6,0)
    for lo,hi in ((20.5,29),(42.5,49.4)):
        slats(m,e,a,b,lo,hi)
        m.rib("Rail",e,a,b,lo,lo+1.1,.6,.65,"fk")
        m.rib("Plant",e,a,b,lo+1.08,lo+1.14,.57,.69,"ftbk")
    for lo,hi in ((30.9,41.3),(50.2,63.93)):
        blades(m,e,a,b,lo,hi)
        # Staggered bars as in the aerial from the east, from left to right.
        for f,runs in ((.53,((0,.37),(.52,1))),(.24,((0,.08),(.28,.63)))):
            for u,v in runs: bar(m,e,e.L*(1-v),e.L*(1-u),lo+f*(hi-lo))


def end(m, E):
    # North-east end: ornament wall in front, then the glass prism that carries on 6.8 m further.
    e = nearest(E,352.4,-94.3)
    w = 5.9
    for lo,hi in ((15.9,41.3),(49.4,69.8)):
        cladding(m,e,0,e.L,lo,hi,.35)
        m.rib("Cladding",e,0,e.L,lo,hi,0,.35,"lr")
        m.rib("Cladding",e,0,e.L,lo,hi,-.8,.35,"tb")
        seljuk(m,e,e.L-.35-w/2,w,lo+.05,hi-.05,59.5,10.3,.37)
    slats(m,e,0,e.L,41.3,49.4)
    for t in (e.L-1.5,e.L-5.6):
        m.fin("Cream",e,t,1.9,41.3,49.4,-.8,.2)
    for q in ((351.6,-99.6),(350.1,-105.9)):
        f = nearest(E,*q)
        curtain(m,f,"Green","Joint",0,f.L,15.9,19.75,0)
        blades(m,f,0,f.L,19.9,63.93)
        for k,y in enumerate(BARS):
            if f.L<8:
                if k not in (3,8): bar(m,f,0,f.L,y)
            else:
                bar(m,f,0,f.L*(.85 if k==8 else .58 if k==3 else 1),y)


def block_l(m):
    E = edges(EL)
    rear(m,E)
    end(m,E)
    for q in ((294,-53.8),(336.6,-72.5)):
        layers(m,nearest(E,*q))
    # Flat bands fold round both courtyard faces with one mitre at the bend.
    front = [E.index(nearest(E,336.6,-72.5)),E.index(nearest(E,294,-53.8))]
    path = [E[front[0]].p,E[front[0]].q,E[front[1]].q] if hypot(*np.subtract(E[front[0]].q,E[front[1]].p))<.1 else [E[front[1]].p,E[front[1]].q,E[front[0]].q]
    for lo,hi in ((19.6,20.5),(29,30.9),(41.3,42.5),(49.4,50.2)):
        m.moulding("Mauve",path,[(-.83,lo),(.73,lo),(.73,hi),(-.83,hi)],closed=False)
        for p,s in ((path[0],0),(path[-1],1)):
            k = E[front[0]] if hypot(*np.subtract(p,E[front[0]].p))<.1 or hypot(*np.subtract(p,E[front[0]].q))<.1 else E[front[1]]
            t = 0 if hypot(*np.subtract(p,k.p))<.1 else k.L
            m.rib("Mauve",k,t,t,lo,hi,0 if p[0]<271 else -.83,.73,"r" if t else "l")
    e = nearest(E,270,-64)
    curtain(m,e,"Green","Joint",0,e.L,15.9,63.93,0)
    m.flat("Roof",EL,63.93)
    m.collider(EL,15.9,63.93)
    # Smooth dark glass between K and L.
    for e in edges(SLOT):
        if abs(e.n[0])>.9: continue
        m.panel("Green",e,0,e.L,15.85,62.2)
        for t in bays(e.L,1.17)[1:-1]:
            m.panel("Joint",e,t-.025,t+.025,15.85,62.2,.045)
        for y in bays(46.35,1.5)[1:-1]:
            m.panel("Joint",e,0,e.L,15.85+y-.025,15.85+y+.025,.05)
    m.prism("Cream",offset(SLOT,.12),62.2,62.6,top_key="Roof")
    m.collider(SLOT,15.85,62.6)


def plinth(core_x):
    return ccw([(234,-81),(234,-101.4),(258,-101.4),(258,-75.2),(309.4,-75.2),pq(234.2,457.5),pq(251.4,457.5),
                pq(251.4,446.4),pq(264.2,446.4),(318,-53.8),(255.7,-53.8),(255.7,-9.3),(WEST,-9.3),(WEST,-50.6),
                (core_x,-50.6),(core_x,-81)])


def podium(m):
    # The core stands in front of the stone storey on the west side, so that ring stays behind it.
    r, low = plinth(236), plinth(WEST)
    er = edges(r)
    diag = nearest(er,327.6,-93.4)
    north = nearest(er,246,-101)
    m.flat("Eave",offset(low,-1.37),5.84,False)
    m.wall("Mauve",offset(r,-.96),5.8,15.86)
    tipped = pq(234.2,457.5)
    for e in er:
        if abs(e.p[0]-236)<.1 and abs(e.q[0]-236)<.1: continue
        count = round(e.L/3.14)
        if e is diag: count = 14
        if e.n[0]<-.99 and e.L<21 and e.p[1]<-80: count = 5
        if e is north: count = 7
        if e.L<3.2:
            m.panel("Cream",e,0,e.L,6.55,15.16)
            continue
        # Solid corners: wide at K's street end and at the north tip of L.
        pads = (1.7,1.7) if e is north else ((1.9,1.1) if hypot(*np.subtract(e.p,tipped))<.1 else (1.1,1.9)) if e is diag else None
        piers(m,e,count,6.55,15.16,pier=1.5,pads=pads,cap=.42)
    m.flat("Roof",offset(r,-1),15.9)
    cornice(m,r,15.16,.74,1.13)
    m.collider(r,5.84,15.9)
    for ring,back in [(NORTH,.82),(SOUTH,.9)]:
        waist, high = offset(ring,-back), 18.9
        for e in edges(waist):
            curtain(m,e,"Glass" if e.n[1]<-.99 else "Green","Joint",0,e.L,15.9,high,0,1.51,3.28)
            m.panel("Joint",e,0,e.L,16.9,16.96,.12)             # one pane high, with a low transom (drone-46)
        m.collider(waist if ring is NORTH else rect(WEST+.9,254.8,-46.2,-10.2),15.9,high)
    # Lower floors sit behind the podium overhang. The curved turn at
    # the rear has a deeper return and a projecting canopy at the corner.
    storefront = offset(low,-1.26)
    E = edges(storefront)
    for e in E:
        west = e is nearest(E,WEST,-66)
        plaza = e is nearest(E,287,-54)                     # its two bays next to the corner are the restaurant Piaz (Piaz.py)
        mall(m,e,5.84,restaurant=plaza,undercroft=west,rooms=(0,1) if plaza else ())
    m.collider(storefront,0,5.84)
    basement(m,offset(storefront,-.42))
    m.flat("Eave",storefront,0,False)
    cornice(m,low,5.84,.71,1.7,inset=1.37)
    for e in edges(low):
        for t in bays(e.L,2)[1:-1]:
            m.rib("Fin",e,t-.04,t+.04,5.79,5.94,-1.24,1.43,"lrb")
            for sign in (-1,1):
                m.beam("Fin",e.at(t-.79*sign,5.79,-.86),e.at(t+.79*sign,5.84,.82),.053,caps=False)
    # Upper canopy: narrow by the star wall, widening toward the north tip where it ends in a point.
    L = diag.L
    n = nearest(er,349.8,-103)
    out = [(L-6,1.42),(L-20,1.55),(L-26,3.3),(L-30,4.2)] if hypot(diag.q[0]-309.4,diag.q[1]+75.2)<1 else [(6,1.42),(20,1.55),(26,3.3),(30,4.2)]
    tip = pq(234.2-4.2*sqrt(2),457.5+3.4*sqrt(2))
    path = [diag.plan(*p) for p in out]+[tip,pq(251.4,457.5+3.4*sqrt(2)),pq(251.4,457.5)]
    lip = ccw(path+[pq(238,452),diag.plan(out[0][0],-1)])
    m.prism("Eave",lip,5.69,6.64,bottom=True)
    m.collider(lip,5.74,6.64)
    outer = path[:-1]
    if (outer[1][0]-outer[0][0])*diag.n[1]-(outer[1][1]-outer[0][1])*diag.n[0] > 0: outer = outer[::-1]
    for d,flip in ((-.1,False),(-.15,True)):
        w = [(x,z) for x,z in outer]
        m.wall("Rail",w if not flip else w,6.64,7.78,closed=False,inward=flip)
    m.moulding("Plant",outer,[(-.07,7.77),(.05,7.77),(.05,7.84),(-.07,7.84)],closed=False)


def roofs(m):
    # South wing: gravel terrace toward the spine, glazed penthouse against the core.
    pent = rect(236.8,254,-43.9,-27)
    for e in edges(pent):
        curtain(m,e,"Glass","Joint",0,e.L,61.7,66.9,0,1.6,2.6)
        for t in (.45,e.L-.45): m.fin("Cream",e,t,.9,61.7,66.9,0,.12)
    lid(m,"Roof",pent,67.8,.5,1.5,rise=.95,fascia="Cream")
    m.collider(pent,61.7,67.8)
    e = nearest(edges(pent),245,-27)
    for i in range(4): condenser(m,e,3+i*3.6,-7.5,67.8,2.21)
    m.block("Plant",239,250,67.8,68.7,-32.4,-30.8)
    crane(m,(251,-38),(238.5,-38),67.8)
    # L: the plant storey stands back behind posts under one oversailing slab.
    screen = offset(EL,-2.9)
    louvres(m,screen,63.93,69.7,.6)
    for e in edges(offset(EL,-.73)):
        if e.n[1]<-.99: continue
        for t in bays(e.L,7.72)[:-1]:
            m.prism("Mauve",strip(e,t-.36,t+.36,-.39,.39),63.93,69.75,False)
        for t in bays(e.L,1.28)[1:-1]:
            m.panel("Fin",e,t-.05,t+.05,63.93,65.1,.03)
    def dia(p0,p1,q0,q1): return [pq(p0,q0),pq(p1,q0),pq(p1,q1),pq(p0,q1)]
    front, back = dia(259.6,264.4,386,433), dia(240.6,245.6,398,415)
    pit = [(285.4,-71.7),(308.6,-71.7),(312.6,-68),(310.5,-62.6),(285.4,-62.6)]
    lid(m,"Roof",EL,71,.55,1.9,rise=1.4,holes=[front,back,pit],fascia="Mauve")
    m.moulding("Mauve",offset(EL,1.9),[(0,71),(0,71.28),(-2.2,71.28),(-2.2,71)])
    braces(m,ccw(front),71,6.6)
    braces(m,ccw(back),71,6,False)
    m.prism("Fin",dia(248.6,254.4,388,440),71,71.1)
    solar(m,lambda x,z:(x,z),71,[(287.7+5.15*i,291.8+5.15*i,-60.6,-53.9,3,7) for i in range(4)])
    f = Edge((286,-69.6),(306,-69.6))
    for i in range(6): condenser(m,f,1.8+3.2*i,0,69.5,1.9,1.1)
    for x,z,w,l in ((289,-65.4,4,1.5),(295.5,-65,3,2.2),(301,-65.6,5,1.2)):
        m.block("Plant",x-w/2,x+w/2,69.5,70.7,z-l/2,z+l/2)
    crane(m,(314.2,-66),(297,-65.8),71)


def build():
    m = Model("BlocksKL")
    materials(m)
    m.mat("Cream","Concrete",(225,222,214))
    m.mat("Glass","Glass",(112,134,142),.14)
    m.mat("Green","Glass",(70,96,93),.12)
    m.mat("Reveal","Concrete",(188,183,173))
    m.mat("Soffit","Concrete",(116,112,105))
    m.mat("Core","Concrete",(184,183,183))
    m.mat("Pane","Glass",(104,118,120),.15)
    m.mat("Strip","Glass",(42,76,74),.1)
    m.mat("Dark","Glass",(52,62,66),.1)
    m.mat("Silver","Glass",(136,150,156),.25)
    m.mat("Mauve","SmoothPlastic",(150,134,132))
    m.mat("Cladding","SmoothPlastic",(98,86,90))
    m.mat("Tile","Concrete",(188,186,182))
    m.mat("Bar","Metal",(192,188,174))
    m.mat("Teal","Glass",(88,112,111),.13)
    m.mat("Gravel","Pebble",(158,136,120))
    m.mat("Shadow","Metal",(21,25,27))
    m.mat("Wine","SmoothPlastic",(112,41,51))
    core(m)
    white_grid(m,NORTH,True)
    white_grid(m,SOUTH,False)
    block_l(m)
    podium(m)
    roofs(m)
    # Near-identical shades share one material, which saves draw calls.
    for a,b in (("Shadow","Joint"),("Spandrel","Joint"),("Stone","Tile"),("Dark","Shop")):
        m.tris[b] += m.tris.pop(a,[])
    return m


if __name__ == "__main__":
    build().export()
