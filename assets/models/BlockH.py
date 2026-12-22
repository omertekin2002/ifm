"""H, two unequal office wings over a shared podium. Local u points to the rear entrance."""
from ornament import *
from site_levels import base

m = Model("BlockH")
m.mat("White", "Concrete", (218, 214, 204))
m.mat("Taupe", "Concrete", (168, 159, 155))
m.mat("Mauve", "Granite", (171, 153, 152))
m.mat("Inset", "Granite", (146, 129, 129))
m.mat("Waist", "Glass", (78, 126, 134), .2)
m.mat("Steel", "Metal", (88, 83, 84))
axis = Edge((-380.3, -63.9), (-361.4, -82.5))
def pt(u, v):
    return axis.plan(u, -v)


def plan(a, b, c, d):
    return [pt(x, z) for x, z in rect(a, b, c, d)]


white, grey = plan(0,26.5,0,38), plan(34.7,60.6,-1.25,36.75)
# Rear eave corners triangulated from ne-01/02/06, wall inset by the eave throw of 1.6 m.
U0,U1,V0,V1 = -11.8,88.9,-3.55,34.55
pod = plan(U0,U1,V0,V1)
m.mat("Glass", "Glass", (108, 126, 141), .21)
m.mat("Pale", "Glass", (124, 142, 154), .21)
m.mat("Shadow", "Metal", (46, 49, 52))
m.mat("Rail", "Metal", (148, 149, 143))
m.mat("Balcony", "Glass", (138, 184, 175), .17, .3)
m.mat("Gate", "Metal", (117, 122, 113))
m.mat("Clear", "Glass", (158, 188, 188), .14, .56)
m.mat("Shop", "Glass", (80, 93, 99), .14)
m.mat("Travertine", "Limestone", (208, 187, 155))
m.mat("Lattice", "Limestone", (223, 211, 195))
m.mat("Bronze", "Metal", (115, 94, 75))
m.mat("DoorGlass", "Glass", (66, 82, 86), .14)
m.mat("Roof", "Concrete", (145, 141, 135))
m.mat("Plant", "Metal", (191, 192, 186))
m.mat("Solar", "Glass", (39, 50, 64), .17)

START, STEP = 28, 4.27
LIGHT, DARK = 107, 115
E = edges(pod)
rear = nearest(E,*pt(87.8,17))
plaza = nearest(E,*pt(32,33))
street = nearest(E,*pt(32,-2))


def wing(r, color, rows, top):
    pale = r is white
    A = edges(r)
    inner = nearest(A,*pt(30.5,18))
    side = nearest(A,*pt(0 if pale else 61,18))
    near = nearest(A,*pt(14 if pale else 47,0))
    frame = 1.3 if pale else 1.0
    beam = .39 if pale else 1.02
    start = START+(top-START-rows*STEP*2)/2
    for e in A:
        if e is inner:
            # Inner cheek of balcony and the exposed party wall of the taller wing.
            m.panel(color,e,0,e.L,START,top)
            for j in range(rows):
                y = start+j*STEP*2
                m.panel("Rail",e,0,e.L,y,y+.06,.1)
            continue
        n = (20 if pale else 14) if e is side else (14 if pale else 9)
        width = .44 if pale else 1.05
        pitch = (e.L-2*frame+width)/n
        cols = [(frame+j*pitch,frame+(j+1)*pitch-width) for j in range(n)]
        windows = [(start+j*STEP*2+beam/2,start+(j+1)*STEP*2-beam/2) for j in range(rows)]
        d = .77 if pale else .57
        m.windows(e,color,"Pale" if pale else "Glass",cols,windows,0,d,0,e.L,START,top)
        # Five lights to a double storey: short, tall, two short ones across the floor, tall (spdo-office.jpg).
        for y0,y1 in windows:
            for a,b in cols:
                for k in (.116,.407,.535,.663):
                    h = y0+(y1-y0)*k
                    m.panel("Shadow",e,a,b,h-.034,h+.034,-d+.07)
        if e is not side and e is not near:
            # The blank spandrel beside the slot continues along the full height of this return.
            a,b = (0,.9) if pale else (e.L-.9,e.L)
            for j in range(1,rows):
                y = start+j*STEP*2
                m.panel("Rail",e,a,b,y-.045,y+.045,.08)
    m.flat(color,r,START,False)
    m.flat("Roof",r,top)
    m.collider(r,START,top)
    for e in A:
        if e is inner: continue
        for j in range(rows):
            for i in (-1,1):
                t = .56 if i<0 else e.L-.56
                y = start+j*STEP*2
                m.panel("Roof",e,t-.41,t+.41,y,y+.04,.07)
        # Narrow metal reveals around the outer edge.
        for t in (.16,e.L-.16):
            m.panel("Roof",e,t-.024,t+.024,START+.19,top-.19,.07)


def balconies():
    # The front and back balconies both wrap around the outer corners of the slot.
    back = plan(26.5,34.7,2.45,34)
    a,b = 26.5,34.7
    for z,sign in ((2.45,-1),(34,1)):
        p,q = (a,b) if sign<0 else (b,a)
        e = Edge(pt(p,z),pt(q,z))
        m.panel("Waist",e,0,e.L,START,109.15)
        for t in bays(e.L,1.35)[1:-1]: m.fin("Shadow",e,t,.07,START,109.15,0,.09)
        for j in range(19):
            y = START+STEP*j
            # Straight trays: just proud of the white face, level with the grey one 1.25 m farther out.
            out = 3.55 if sign<0 else 4.6
            outer = [e.plan(.06,.05),e.plan(.06,out),e.plan(e.L-.06,out),e.plan(e.L-.06,.05)]
            floor = [e.plan(.06,0),e.plan(.06,out),e.plan(e.L-.06,out),e.plan(e.L-.06,0)]
            m.wall("Rail",floor,y,y+.46)
            m.flat("Gate",floor,y,False)
            m.flat("Roof",floor,y+.46)
            m.moulding("Balcony",outer,[(-.08,y+1.51),(-.08,y+.46),(-.02,y+.46),(-.02,y+1.51)],False)
            m.moulding("Rail",outer,[(-.09,y+1.52),(.02,y+1.52),(.02,y+1.6),(-.09,y+1.6),(-.09,y+1.52)],False)
            for t in bays(e.L,1.37)[1:-1]:
                m.fin("Rail",e,t,.036,y+.47,y+1.52,out-.2,out-.12,"k")
            m.collider(floor,y,y+.46)
            m.rib("Shadow",e,0,e.L,y+3.22,y+4.21,0,.19,"ftb")
            for t in (1.24,2.26,e.L-1.24,e.L-2.26):
                m.fin("Rail",e,t,.074,y+.31,y+3.17,0,.156)
            m.rib("Rail",e,1.24,e.L-1.24,y+3.06,y+3.17,0,.159,"ftb")
        m.prism("Taupe",floor,109.15,110.3,bottom=True)
    m.flat("Roof",back,110.3)
    m.flat("Steel",back,109.15,False)
    # Short head wall above the white roof where there is no longer a party wall.
    for e in edges(back):
        if e.L > 10: m.panel("Taupe",e,0,e.L,LIGHT,110.3)
    m.flat("Steel",back,START,False)
    m.collider(back,START,110.3)


def podium_order():
    center = plaza.L*7.5/10
    for e in E:
        n = 16 if e.L < 40 else 37
        for y0,y1 in ((10.32,14.45),(15.05,22.52)):
            portal = e is plaza and y0<12
            spans = [(0,center-5.84),(center+5.84,e.L)] if portal else [(0,e.L)]
            for a,b in spans: m.panel("Pale",e,a,b,y0,y1,-.52)
            for k in ((1.36,3.02) if y1<15 else (1.27,3.23,4.18,5.25,7)):
                for a,b in spans:
                    m.rib("Shadow",e,a,b,y0+k-.034,y0+k+.034,-.52,-.44,"ftb")
            for t in bays(e.L,e.L/n)[1:-1]:
                if portal and abs(t-center)<6.2: continue
                m.fin("White",e,t,.46,y0,y1,-.52,.28)
        m.fin("Shadow",e,.52,.14,10.32,22.52,-.57,-.37)
        m.fin("Shadow",e,e.L-.52,.14,10.32,22.52,-.57,-.37)
        m.rib("White",e,0,e.L,14.45,15.05,-.52,.34,"flrtb")
    for y,top in ((9.5,10.32),(22.52,23.5)):
        section = [(-.72,y),(1.16,y+.15),(1.16,top-.48),(1.38,top-.48),
                   (1.38,top-.2),(1.6,top-.2),(1.6,top),(-.6,top)]
        if y<10:
            k = E.index(plaza)
            path = [plaza.plan(center+5.84)]+[e.p for e in E[k+1:]+E[:k+1]]+[plaza.plan(center-5.84)]
            m.moulding("Steel",path,section,False)
            for t in (center-5.84,center+5.84):
                m.extrude("Steel",plaza,t,section,.09)
        else:
            m.moulding("Steel",pod,section)
        for e in E:
            for t in bays(e.L,4.36)[1:-1]:
                if e is plaza and y<10 and abs(t-center)<6.7: continue
                # X lattice recessed in bronze-edged square soffit panels.
                q = [(t-.43,.14),(t+.43,.14),(t+.43,1),(t-.43,1)]
                corners = [e.at(a,y+.15*(d+.72)/1.88-.05,d) for a,d in q]
                m.quad("Mauve",*corners)
                for u,v in ((0,1),(1,2),(2,3),(3,0),(0,2),(1,3)):
                    def point(i):
                        a,b,d = corners[i]
                        return a,b-.057,d
                    m.beam("Bronze",point(u),point(v),.065,.08,False)
    m.flat("Steel",offset(pod,-.67),22.52,False)
    for e in E:
        if e is plaza:
            spans = [(0,26.9),(e.L-10.3,e.L)]
        else:
            spans = [(0,e.L)]
        for a,b in spans:
            m.rib("Steel",e,a,b,23.5,23.86,.62,.92,"flrtk")
    # Paving strips on the recessed terrace and service roof at the road end.
    for a,b in ((U0+.5,-.9),(61.3,U1-.7)):
        deck = plan(a,b,V0+1,V1-1.05)
        m.flat("Lattice",deck,23.57)
        for t in bays(b-a,2.3)[1:-1]:
            m.flat("Taupe",plan(a+t-.022,a+t+.022,V0+1,V1-1.05),23.635)
        for v in bays(V1-V0-2.05,2.34)[1:-1]:
            m.flat("Taupe",plan(a,b,V0+1+v-.02,V0+1+v+.02),23.635)
    for u in (U0+.47,U1-.69):
        e = Edge(pt(u,V0+1),pt(u,V1-1.05))
        for t in bays(e.L,1.52):
            m.fin("Rail",e,t,.053,23.51,24.6,-.13,-.075,"k")
        m.rib("Clear",e,0,e.L,23.5,24.6,-.042,.034,"flrk")
        m.rib("Steel",e,0,e.L,24.6,24.69,-.082,.065,"flrtbk")

    m.flat("Roof",offset(pod,-.6),23.5)
    waist = plan(1,59.6,.25,35.12)
    for e in edges(waist):
        curtain(m,e,"Waist","Shadow",0,e.L,23.5,28,0,1.74,2.2)
    m.flat("Steel",waist,27.9)
    m.flat("Steel",waist,23.43,False)
    m.collider(waist,23.5,28)
    # Slender supports and the fully glazed corner bays under the floating wings.
    for e in edges(waist):
        for t in bays(e.L,8.48)[1:-1]:
            m.fin("Rail",e,t,.29,23.5,28,0,.26)
    for e in E:
        m.rib("Rail",e,0,e.L,23.48,23.64,1.3,1.5,"flrtbk")
        for t in bays(e.L,4.6):
            m.panel("Rail",e,t-.023,t+.023,22.99,23.29,1.45)
            m.panel("Rail",e,t-.023,t+.023,23.3,23.49,1.67)


def star_band(e,a,b,y0,y1,d,w):
    """Mirrored pentagons joined by thin crossing straps (spdo-office.jpg, right edge)."""
    h = y1-y0
    n = max(1,round((b-a)/(2.5*h)))
    p = (b-a)/n
    for i in range(n):
        def at(u,v): return a+(i+.5+u)*p,y0+h*v
        for s in (-1,1):
            P = [at(s*x,y) for x,y in ((.05,.2),(.05,.8),(.13,.98),(.27,.5),(.13,.02))]
            for q,t in zip(P,P[1:]+P[:1]): strap(m,"Lattice",e,q,t,w,d)
            strap(m,"Lattice",e,at(s*.33,.03),at(s*.33,.97),w,d)
            strap(m,"Lattice",e,at(0,.62),at(s*.5,.86),w,d+.035)
            strap(m,"Lattice",e,at(0,.38),at(s*.5,.14),w,d+.035)
        strap(m,"Lattice",e,at(-.5,.03),at(-.5,.97),w,d)


def bay(e,a,b,low):
    """Paired pilasters frame two six-light shop windows, separated by pierced friezes."""
    for y0,y1 in ((low,3.17),(4.35,8.29)):
        m.panel("Shop",e,a,b,y0,y1,-.65)
        for t in bays(e.L,(b-a)/6,a,b):
            m.fin("Shadow",e,t,.084,y0,y1,-.65,-.51)
        if y0 < 0:
            m.rib("Shadow",e,a,b,1.62,1.7,-.65,-.56,"ftb")
        for y in (y0,y1-.092):
            m.rib("Rail",e,a,b,y,y+.092,-.65,-.46,"ftb")
    for y0,y1 in ((3.17,4.35),(8.29,9.5)):
        m.rib("Mauve",e,a,b,y0,y1,-.65,-.21,"ftb")
        y = y0+.065
        h = .6 if y0<5 else 1.05
        m.panel("Inset",e,a,b,y,y+h,-.154)
        star_band(e,a+.05,b-.05,y+.05,y+h-.05,-.093,.05 if h>.8 else .042)
        m.rib("Rail",e,a,b,y1-.11,y1,-.21,-.12,"ftb")
        if h<.8: m.panel("Rail",e,a,b,y+h+.07,y1-.14,-.17)


def key_inlay(e,a,b):
    """Recessed blind door and the double returning key pattern visible in ne-06."""
    m.windows(e,"Mauve","Inset",[(a+1.13,b-1.13)],[(-7.96,-2.48)],0,.46,a,b,-8.06,-1.24)
    for t in bays(e.L,(b-a-2.26)/4,a+1.13,b-1.13)[1:-1]:
        m.panel("Mauve",e,t-.025,t+.025,-7.96,-2.48,-.39)
    for side,t in ((1,a+.29),(-1,b-.29)):
        for j in (0,1):
            dx = .26*j
            pts = [(dx,2.49-dx),(.58-dx,2.49-dx),(.58-dx,0),(.04,0),
                   (.04,.61-dx),(2.35-dx,.61-dx),(2.35-dx,dx),(.32,dx)]
            pts = [(t+side*u,-1.42-v) for u,v in pts]
            for p,q in zip(pts,pts[1:]): strap(m,"Lattice",e,p,q,.103,.07+.065*j)
    for y in (-1.47,-1.75):
        m.panel("Lattice",e,a+2.6,b-2.6,y,y+.085,.065)


def portal(e,c,ground,top):
    """Splayed cut stone jambs and soffit, rosettes and a suspended laminated canopy."""
    back = e is rear
    outer,inner = 5.84,4.3
    d = 1.31 if back else 1.72
    h = top-1.34
    for a,b in ((-outer,-inner),(inner,outer)):
        m.rib("Travertine",e,c+a,c+b,ground,top,-.78,d,"flrtb")
        for j in range(1,10):
            y = ground+(top-ground)*j/10
            m.panel("Lattice",e,c+a,c+b,y,y+.03,d+.05)
        t = c+(a+b)/2
        rosette(m,"Lattice",e,t,top-.72,d+.07,.55)
        for k in range(10):
            alpha,beta = k*pi/5,(k+2)*pi/5
            strap(m,"Bronze",e,(t+.47*cos(alpha),top-.72+.47*sin(alpha)),
                  (t+.47*cos(beta),top-.72+.47*sin(beta)),.043,d+.22)
        rosette(m,"Travertine",e,t,top-.72,d+.26,.21)
        r = [e.plan(c+u,f) for u,f in [(a,0),(b,0),(b,d),(a,d)]]
        m.collider(r,ground,top)
    m.rib("Travertine",e,c-inner,c+inner,h,top,-.78,d,"ft")
    # Front opening 8.6 m, tapering to a seven metre five-light wall.
    for s in (-1,1):
        a,b = c+s*inner,c+s*3.53
        Q = [e.at(a,ground,d),e.at(a,h,d),e.at(b,h-.85,-.69),e.at(b,ground,-.69)]
        m.quad("Travertine",*(Q if s==-1 else Q[::-1]))
    m.quad("Travertine",e.at(c-inner,h,d),e.at(c+inner,h,d),
           e.at(c+3.53,h-.85,-.69),e.at(c-3.53,h-.85,-.69))
    curtain(m,e,"Glass","Shadow",c-3.54,c+3.54,ground,h-.85,-.68,1.41,2.12)
    for s in (-1,1):
        t = c+2.62*s
        m.rib("DoorGlass",e,t-.78,t+.78,ground,ground+3.26,-.68,-.415,"flrtb")
        for f in (-1,1):
            m.fin("Bronze",e,t+f*.73,.08,ground,ground+3.26,-.415,-.3)
            m.fin("Rail",e,t+f*.12,.055,ground+.82,ground+1.78,-.415,-.24,"ktb")
        m.rib("Bronze",e,t-.77,t+.77,ground+3.18,ground+3.33,-.4,-.25,"ftb")
    revolving(m,e,c,ground,-.25,1.68,3.69)
    m.collider(circle(*e.plan(c,-.25),1.68,10),ground,ground+3.69)
    glass_canopy(m,e,c-3.85,c+3.85,ground+5.8,-.65,3.1,"Rail","Clear",7,3.3)
    m.rib("Bronze",e,c-3.85,c+3.85,ground+5.65,ground+5.92,2.99,3.13,"flrtbk")
    for t in (c-1.38,c+1.38):
        m.fin("Rail",e,t,.068,ground+3.67,ground+4.88,-.68,-.4)
    m.rib("Bronze",e,c-1.78,c+1.78,ground+3.58,ground+3.74,-.66,.09,"flrtb")


def ground_floor():
    low = min(base(*p) for p in pod)
    m.wall("Mauve",pod,low,-8.06)
    m.wall("Steel",offset(pod,-.87),-8.06,22.52)
    m.flat("Mauve",pod,-8.06)
    # Sill stops either side of the rear portal.
    m.flat("Steel",plan(U0,U1-2.8,V0,V1),-1.24)
    for a,b in ((0,rear.L/2-5.84),(rear.L/2+5.84,rear.L)):
        m.rib("Mauve",rear,a,b,-1.43,-1.24,-2.8,.12,"flrtb")

    m.collider(pod,low,23.5)
    for e in E:
        n = 3 if e is rear else 4 if e.L<40 else 10
        c = e.L/2 if e is rear else e.L*7.5/10 if e is plaza else -100
        t0,t1 = c-5.84,c+5.84
        bounds = [i*e.L/n for i in range(n+1)]
        if e is plaza:
            bounds[7:9] = [t0,t1]
        elif e is rear:
            bounds[1:3] = [t0,t1]
        for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
            if a < c < b: continue
            l,r = a+1.4,b-1.4
            if abs(b-c) < 7: r=t0-1.09
            if abs(a-c) < 7: l=t1+1.09
            if e is rear:
                key_inlay(e,a if not i else t1,t0 if not i else b)
            else:
                m.panel("Mauve",e,a,b,-8.06,-1.24)
            bay(e,l,r,-1.24)
            for p,q in ((a,l),(r,b)):
                if q<p: continue
                m.rib("Mauve",e,p,q,-1.24,9.5,-.65,-.065,"flr")
                for t in (p+.31,q-.31):
                    m.fin("White",e,t,.37,-1.24,9.5,-.09,.29)
            if e is plaza or (e is not rear and e is not street):
                t=(l+r)/2
                for u in (-.91,0,.91):
                    m.fin("Bronze",e,t+u,.072 if u else .15,0,2.82,-.65,-.4)
                m.rib("Bronze",e,t-.97,t+.97,2.76,2.86,-.65,-.38,"ftb")
                for u in (-.135,.135):
                    m.fin("Rail",e,t+u,.05,.84,1.43,-.44,-.29,"ktb")
        if e is rear:
            portal(e,c,-7.55,9.35)
            m.panel("Mauve",e,t0,t1,-8.06,-7.55)
            m.rib("Travertine",e,t0,t1,-7.94,-7.55,-.84,1.36,"flrtb")
        if e is plaza:
            m.panel("Mauve",e,t0,t1,-8.06,0)
            m.rib("Travertine",e,t0,t1,-.22,0,-.83,1.74,"flrtb")
            portal(e,c,0,14.96)
    # Terrace at the north turn, with a recessed louvre/garage in the return.
    terrace = plan(52.8,U1,-8.94,V0)
    m.wall("Mauve",terrace[:4],low,-1.29,closed=False)
    m.flat("Roof",terrace,-1.29)
    m.collider(terrace,low,-1.29)
    path = [pt(52.8,V0),pt(52.8,-8.94),pt(U1,-8.94),pt(U1,V0)]
    m.moulding("Mauve",path,[(0,-2.86),(.26,-2.86),(.26,-1.19),(-.22,-1.19),(-.22,-1.29)],False)
    m.moulding("Clear",path,[(-.12,-1.19),(-.05,-1.19),(-.05,-.05),(-.12,-.05),(-.12,-1.19)],False)
    m.moulding("Rail",path,[(-.14,-.04),(0,-.04),(0,.04),(-.14,.04),(-.14,-.04)],False)
    m.collider(plan(52.8,U1,-8.94,-8.7),-1.29,.03)
    for p,q in zip(path,path[1:]):
        e = Edge(p,q)
        for t in bays(e.L,2.16)[1:-1]:
            m.panel("Inset",e,t-.021,t+.021,-2.84,-1.23,.33)
        for t in bays(e.L,1.48)[1:-1]:
            m.fin("Rail",e,t,.049,-1.24,-.045,-.2,-.15,"k")
    e = nearest(edges(terrace),*pt(U1,-6))
    m.rib("Steel",e,.22,e.L-.22,-7.82,-2.93,0,.12,"flrtb")
    for k in range(4):
        w = (e.L-.6)/4
        m.panel("Gate",e,.3+k*w+.03,.3+(k+1)*w-.03,-7.76,-3.01,.18)
        for j in range(1,14):
            m.panel("Steel",e,.3+k*w+.1,.3+(k+1)*w-.1,-7.74+.35*j,-7.7+.35*j,.22)


def crown(r,key,y):
    """Floating roof slab on a few broad posts round a set-back louvred storey (parcel-3328-6 drone photo 1)."""
    light = r is white
    a,b,c,d = (0,26.5,0,38) if light else (34.7,60.6,-1.25,36.75)
    h = y+4.37
    m.moulding(key,r,[(0,y),(0,y+.62),(-.55,y+.62),(-.55,y+.05)])
    inset = offset(r,-4.3)
    for e in edges(inset):
        n = 4 if e.L>25 else 3
        m.panel("Shadow",e,0,e.L,y,y+3.45)
        for j in range(12):
            m.panel("Steel",e,.1,e.L-.1,y+.2+j*.27,y+.31+j*.27,.09)
        for t in bays(e.L,e.L/n)[1:-1]:
            m.fin("Roof",e,t,.16,y,y+3.45,0,.18)
    line = offset(r,-2.35)
    for i,e in enumerate(edges(line)):
        n = 3 if e.L>25 else 2
        for t in bays(e.L,e.L/n)[:-1]:
            m.prism(key,[e.plan(t+dt,dd) for dt,dd in ((-.55,-.55),(-.55,.55),(.55,.55),(.55,-.55))],y,y+3.45,top=False)
    m.moulding("Steel",r,[(-4.4,y+3.45),(.95,y+3.45),(.95,y+3.62)])
    m.moulding(key,r,[(.95,y+3.62),(1.2,y+3.62),(1.2,h),(.55,h),(.55,h-.3)])
    m.flat("Roof",offset(r,.55),h-.3)
    m.collider(offset(r,1.2),y+3.45,h-.3)
    h -= .3
    # Rounded double rail of the facade crane, 3 m in from the edge.
    for o in (-2.6,-3.5):
        track = fillet(offset(r,o),3.2,5)
        inner = offset(track,-.16)
        m.flat("Rail",track,h+.2,holes=[inner])
        m.wall("Rail",track,h,h+.2)
        m.wall("Rail",inner,h,h+.2,inward=True)
    for u0,v0,cols,rows in ([(3.9,3.4,3,4),(3.9,28.2,4,4)] if light else [(39.3,3,3,3),(52.6,3,2,5),(39.3,27.8,3,3),(52.6,21,2,5)]):
        for j in range(cols):
            for k in range(rows):
                x,z = u0+2.1*j,v0+1.55*k
                verts = [(x1,h+(.35 if i<2 else .8),z1) for i,(x1,z1) in enumerate(plan(x,x+2,z,z+1.35))]
                m.quad("Solar",*verts[::-1])
                m.quad("Rail",*verts)
        for k in range(rows):
            m.prism("Rail",plan(u0+.1,u0+2.1*cols-.2,v0+1.55*k+.95,v0+1.55*k+1.07),h,h+.6)
    if not light:
        # Plant and ducts on the long axis.
        ring = plan(42.6,51.8,9.6,26.4)
        m.prism("Mauve",ring,h,h+1.2,top_key="Roof")
        for e in edges(ring):
            for j in range(4):
                m.panel("Steel",e,.23,e.L-.23,h+.2+j*.23,h+.31+j*.23,.07)
        for j in range(3):
            z = 10.4+j*5.2
            machine = plan(43.6,50.8,z,z+4.4)
            m.prism("Plant",machine,h+1.2,h+2.9)
            for e in edges(machine):
                for k in range(5):
                    m.panel("Steel",e,.2,e.L-.2,h+1.45+.25*k,h+1.55+.25*k,.07)
            for q in (1.8,5.4):
                x,v = pt(43.6+q,z+2.2)
                m.prism("Rail",circle(x,v,1.4,14),h+2.9,h+3.2,top_key="Shadow")
                m.flat("Plant",circle(x,v,.3,8),h+3.27)
        m.prism("Rail",plan(46.4,47.6,3.6,9.6),h+.3,h+1.05,bottom=True)
        m.prism("Rail",plan(46.4,47.6,26.4,32),h+.3,h+1.05,bottom=True)
    # Facade crane parked on the rail, arm along the edge.
    u,v,turn = (4.4,13,1) if light else (56.8,29.4,-1)
    m.prism("Rail",plan(u-1.3,u+1.3,v-1,v+1),h+.24,h+1.3)
    m.prism("Steel",plan(u-.35,u+.35,v-.35,v+.35),h+1.3,h+3.1)
    def at(x,y0,z):
        X,Z = pt(x,z)
        return X,y0,Z
    m.beam("Rail",at(u,h+3.1,v-2.6*turn),at(u,h+3.4,v+9.5*turn),.38,.46)
    m.prism("Steel",plan(u-.7,u+.7,*sorted((v-3.7*turn,v-2.3*turn))),h+2.55,h+3.65,bottom=True)
    m.beam("Steel",at(u,h+3.4,v+9.3*turn),at(u,h+1.5,v+9.3*turn),.09)


def core():
    """Windowless lift core between the wings: low end, tall narrow middle, long block with plant on it."""
    low = LIGHT+4.07
    for a,b,c,d,y in [(17,34.55,10,15.6,123.9),(15.7,34.55,15.6,19.9,126.9),(17,34.55,19.9,27.2,124.2)]:
        r = plan(a,b,c,d)
        m.wall("Mauve",r,low if a<20 else 110.3,y)
        m.flat("Roof",r,y-.5)
        m.wall("Mauve",offset(r,-.3),y-.5,y,inward=True)
        m.flat("Mauve",r,y,holes=[offset(r,-.3)])
        for e in edges(r):
            for t in bays(e.L,2.3)[1:-1]:
                m.panel("Inset",e,t-.025,t+.025,low+.3,y,.07)
            for h in (115.4,119.7,124):
                if h<y-1: m.panel("Inset",e,.1,e.L-.1,h-.025,h+.025,.07)
        m.collider(r,low,y)
    m.fin("Shadow",Edge(pt(17,10),pt(17,15.6)),5.15,.7,low,123.9,0,.1)
    for u,v,w in ((20,21.2,3.4),(24.6,21.2,3.4),(29.2,21.2,3)):
        m.prism("Plant",plan(u,u+w,v,v+4.6),123.7,125.5)
        x,z = pt(u+w/2,v+2.3)
        m.prism("Rail",circle(x,z,1.25,12),125.5,125.8,top_key="Shadow")
    for u,v,h in ((18.6,17.7,3.1),(30.5,17.7,2.4),(19,12,3)):
        x,z = pt(u,v)
        y = 126.4 if v>16 else 123.4
        m.prism("Steel",circle(x,z,.075,6),y,y+h)
        for s in (-1,1):
            m.beam("Rail",(x,y+h*.55,z),(x+s*1.24,y,z),.06,caps=False)


wing(white,"White",9,LIGHT)
wing(grey,"Taupe",10,DARK)
balconies()
podium_order()
ground_floor()
crown(white,"White",LIGHT)
crown(grey,"Taupe",DARK)
core()
m.export()
