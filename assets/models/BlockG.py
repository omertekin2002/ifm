"""G, Finans Caddesi. Local u runs along the long slab towards H, v towards the plaza."""
from ornament import *
from site_levels import base

m = Model("BlockG")
m.mat("Stone", "Limestone", (199, 182, 173))
m.mat("Ivory", "Concrete", (214, 208, 200))
m.mat("Ash", "Granite", (163, 159, 158))
m.mat("Waist", "Glass", (104, 148, 159), .2)
m.mat("Steel", "Metal", (86, 81, 78))
m.mat("Canopy", "Metal", (124, 112, 109))
m.mat("Deck", "Concrete", (192, 180, 165))

axis = Edge((-438.5, -2.6), (-398.8, -41.5))
def pt(u, v):
    return axis.plan(u, -v)


def plan(a, b, c, d):
    return [pt(x, z) for x, z in rect(a, b, c, d)]


L, W = 55.5, 37.3
pod = [pt(x, z) for x, z in [(-30, 0), (L, 0), (L, W), (-11.1, W), (-30, 18.4)]]
nw, se = plan(0, L, 0, 14.2), plan(0, L, 22.5, W)
m.mat("Glass", "Glass", (120, 131, 139), .19)
m.mat("Shadow", "Metal", (50, 54, 59))
m.mat("Rail", "Metal", (131, 125, 121))
m.mat("Shop", "Glass", (58, 76, 83), .14)
m.mat("Lattice", "Limestone", (210, 188, 172))
m.mat("Marble", "Marble", (149, 146, 143))
m.mat("DoorGlass", "Glass", (74, 90, 96), .14)
m.mat("Bronze", "Metal", (123, 105, 88))
m.mat("Clear", "Glass", (164, 194, 193), .14, .53)
m.mat("Solar", "Glass", (41, 52, 66), .16)
m.mat("Plant", "Metal", (191, 192, 189))
m.mat("Frieze", "Limestone", (147, 138, 130))
m.mat("Leaf", "LeafyGrass", (87, 108, 60))

# The top of the ninth floor and the parapet line are separate survey points.
Y, TOP, CAP = 37.4, 77.8, 83.1
B, H = Y + .48, (TOP - .52 - Y - .48) / 9
FLOORS = [B + i * H for i in range(-5, 10)]
E = edges(pod)
front = nearest(E, *pt(22, W))
back = nearest(E, *pt(11, 0))
end = nearest(E, *pt(L, W / 2))


def grid(e, a, b, n, groups, low, high):
    """Alternating narrow and wide lights. Every fourth jamb is a primary pier."""
    jamb = [.98 if i in (0, n) else .88 if i % 4 == 0 else .68 for i in range(n+1)]
    unit = (b-a-sum(jamb))/(n/2*2.9)
    t, cols = a, []
    for j in range(n):
        t += jamb[j]
        w = (1.16 if j % 2 == 0 else 1.74)*unit
        cols.append((t,t+w))
        t += w
    rows = [(B+i*H+.37, B+j*H-.37) for i,j in groups]
    m.windows(e, "Stone", "Glass", cols, rows, 0, .46, a, b, low, high)
    for i,j in groups:
        for s in range(i,j):
            y = B+s*H
            for p,q in cols:
                for f in (.23, .8):
                    m.panel("Shadow",e,p,q,y+H*f-.034,y+H*f+.034,-.38)
                if s+1 < j:
                    for h in (-.33,.33):
                        m.panel("Shadow",e,p,q,y+H+h-.036,y+H+h+.036,-.38)
    return cols


def glazed(e, a, b, low, high, depth, pitch=1.36):
    m.panel("Waist",e,a,b,low,high,depth)
    for t in bays(b-a,pitch):
        m.fin("Shadow",e,a+min(max(t,.09),b-a-.09),.075,low,high,depth,depth+.145)
    for y in FLOORS:
        for f in (-.22,.22,.92,3.35):
            h = y+f
            if low+.08 < h < high-.08:
                m.rib("Shadow",e,a,b,h-.04,h+.04,depth,depth+.072,"ftb")


def tower():
    for r in (se,nw):
        A = edges(r)
        outer = nearest(A, *pt(L/2,W if r is se else 0))
        inner = nearest(A, *pt(L/2,22.5 if r is se else 14.2))
        # The inside edges abut the glass spine. At the ends the spine steps back.
        m.panel("Stone",inner,0,inner.L,Y,TOP)
        m.flat("Deck",r,TOP)
        m.flat("Steel",r,Y,False)
        for e in A:
            if e is inner: continue
            cols = grid(e,0,e.L,24 if e is outer else 6,[(0,2),(2,3),(3,5),(5,6),(6,8),(8,9)],Y,TOP)
            if r is se:
                # Freestanding stone piers, with sky between them right through to the plant deck.
                for p,q in zip([0]+[c[1] for c in cols],[c[0] for c in cols]+[e.L]):
                    m.rib("Stone",e,p,q,TOP,CAP-.94,-1.3,0,"flrk")
        m.collider(r,Y,TOP)
    for u,v in ((L,14.2),(0,22.5)):
        e = Edge(pt(u,v),pt(u,W-v-.6))
        glazed(e,0,e.L,Y,TOP-.2,-.78,1.05)
    m.flat("Deck",plan(.78,L-.78,14.2,22.5),TOP-.2)
    m.flat("Steel",plan(.78,L-.78,14.2,22.5),Y,False)
    m.flat("Deck",plan(0,.8,14.2,22.5),Y+.02)
    m.collider(plan(.78,L-.78,14.2,22.5),Y,TOP-.2)


def podium_order(e, a, b, n, lights=3):
    """Three lights between paired pilasters. The upper order has a single two-floor opening."""
    step = (b-a-1.68)/n
    for key,low,high,rows in (
        ("Ivory",12.05,24.35,[(12.62,23.91)]),
        ("Ash",25.42,33.8,[(25.52,32.28)])):
        for i in range(n):
            l = a+.84+i*step
            side = .655 if lights==3 else 1.15
            p = (step-2*side+.72)/lights
            cols = [(l+side+j*p,l+side+(j+1)*p-.72) for j in range(lights)]
            start, stop = (l if i else a), (l+step if i<n-1 else b)
            # Cut the podium sill away above the revolving door.
            openings = rows
            if e is front and i==n-2 and key=="Ivory":
                openings = [(16.72,23.91)]
                low_edge = 15.76
            else:
                low_edge = low
            m.windows(e,key,"Glass",cols,openings,0,.56,start,stop,low_edge,high)
            for j,(s,t) in enumerate(cols):
                m.fin("Shadow",e,(s+t)/2,.082,openings[0][0],openings[-1][1],-.56,-.41)
                for r0,r1 in openings:
                    for h in (r0+.92,r1-.85):
                        m.panel("Shadow",e,s,t,h-.04,h+.04,-.48)
                    if key == "Ivory":
                        for h in (15.91,19.98):
                            if h < r0: continue
                            m.rib("Rail",e,s,t,h,h+.8,-.56,-.16,"ftb")
                            m.rib("Ivory",e,s,t,h+.72,h+.92,-.16,.05,"ftb")
                            for y in (h-.85,h+1.72):
                                m.panel("Shadow",e,s,t,y-.04,y+.04,-.48)
                    if key == "Ash":
                        for h in (28.42,29.21):
                            m.panel("Shadow",e,s,t,h-.055,h+.055,-.48)
            if i:
                for sign in (-1,1):
                    m.fin(key,e,l+.32*sign,.53,low,high,0,.17,"tb")
                m.panel("Rail",e,l-.05,l+.05,low,high,.065)


def podium():
    # NW strip continues five extra storeys down the north end and turns onto the return.
    cut = L/2
    for e in E:
        if e is back:
            t = 30+cut
            podium_order(e,0,t-5.35,5)
            glazed(e,t-5.35,t,12.05,Y,-.32)
            grid(e,t,e.L,12,[(-5,-4),(-4,-3),(-3,-1),(-1,0)],B-5*H-.4,Y)
            glazed(e,t,e.L-.64,12.05,B-5*H-.4,-.64)
            m.rib("Stone",e,t,e.L,B-5*H-.5,B-5*H-.4,-.64,0,"fb")
            m.fin("Ash",e,t-5.35,.26,12.05,33.8,-.4,.08,"t")
            m.fin("Stone",e,t+.09,.2,12.05,Y,-.66,.06,"t")
        elif e is end:
            grid(e,0,14.2,6,[(-5,-4),(-4,-3),(-3,-1),(-1,0)],B-5*H-.4,Y)
            glazed(e,.64,14.2,12.05,B-5*H-.4,-.64)
            m.rib("Stone",e,0,14.2,B-5*H-.5,B-5*H-.4,-.64,0,"fbr")
            glazed(e,14.2,21.7,12.05,Y,-.78,1.05)
            podium_order(e,21.7,e.L,1,4)
            for t in (14.2,21.7): m.fin("Ash",e,t,.13,12.05,Y,-.82,.07,"t")
        else:
            podium_order(e,0,e.L,6 if e is front else (3 if e.L>22 else 2))
    # Roof slab follows the L of the podium. Glazing closes the re-entrant corner.
    deck = [pt(u,v) for u,v in [(-30,0),(cut-5.35,0),(cut-5.35,14.2),(L-.78,14.2),
                                (L-.78,22.5),(L,22.5),(L,W),(-11.1,W),(-30,18.4)]]
    m.flat("Deck",deck,33.8)
    for p,q in [((0,.32),(cut-5.35,.32)), ((L-.78,22.5),(L-.78,W-.32)),
                ((L-.78,W-.32),(0,W-.32)), ((0,W-.32),(0,.32))]:
        e = Edge(pt(*p),pt(*q))
        glazed(e,0,e.L,33.8,Y,0,1.7)
    # Mitred string course from the glass strip on the northwest round to the slot.
    course = [pt(cut-5.35,0),pt(-30,0),pt(-30,18.4),pt(-11.1,W),pt(L,W),pt(L,21.7)]
    if Edge(*course[:2]).n[0]*back.n[0]+Edge(*course[:2]).n[1]*back.n[1] < 0: course = course[::-1]
    m.moulding("Ivory",course,[(-.05,24.35),(.36,24.35),(.36,25.42),(-.05,25.42)],False)
    m.moulding("Ash",course,[(.35,25.16),(.44,25.16),(.44,25.28),(.35,25.28)],False)
    for p,q in ((pt(cut-5.35,0),back),(pt(L,21.7),end)):
        t = hypot(p[0]-q.p[0],p[1]-q.p[1])
        m.rib("Ivory",q,t-.02,t+.02,24.35,25.42,0,.36,"flrtb")
    # Pale coping round the open part of the roof.
    for p,q in (((0,W),(-11.1,W)),((-11.1,W),(-30,18.4)),((-30,18.4),(-30,0)),((-30,0),(cut-5.35,0)),((L,W),(0,W)),((L,22.5),(L,W))):
        e = Edge(pt(*p),pt(*q))
        m.rib("Ash",e,0,e.L,33.8,34.02,-.3,0,"fkt")
    m.wall("Steel",offset(pod,-1.02),0,33.7)
    m.flat("Shadow",offset(pod,-.63),10.93,False)
    m.flat("Shadow",offset(pod,-.61),11.97)
    m.collider(pod,min(base(*p) for p in pod),33.8)
    m.collider(plan(0,L,.32,W-.32),33.8,Y)


def braid(e,p,q,y,h):
    """Two offset chains with short diagonals joining through the centre."""
    m.rib("Frieze",e,p,q,y,y+h,-.64,-.23,"ftb")
    n = round((q-p)/h)
    pitch = (q-p)/n
    for j in range(n):
        for f in (-1,1):
            points = [(p+(j+u)*pitch,y+h*(.5+f*v)) for u,v in
                      [(0,.16),(.16,.16),(.35,.39),(.65,.39),(.84,.16),(1,.16)]]
            for a,b in zip(points,points[1:]):
                strap(m,"Lattice",e,a,b,.094*h,-.17)
            strap(m,"Lattice",e,(p+(j+.16)*pitch,y+h*(.5+f*.16)),
                  (p+(j+.31)*pitch,y+h*(.5-f*.16)),.1*h,-.11)
            strap(m,"Lattice",e,(p+(j+.69)*pitch,y+h*(.5-f*.16)),
                  (p+(j+.84)*pitch,y+h*(.5+f*.16)),.1*h,-.11)


def shop(e,p,q):
    w = q-p
    m.panel("Shop",e,p,q,0,4.55,-.64)
    m.panel("Glass",e,p,q,6.42,10.02,-.64)
    for a,b in ((0,4.55),(6.42,10.02)):
        for j in range(1,5):
            m.fin("Steel",e,p+j*w/5,.085,a,b,-.64,-.5)
        for t in (a,b-.095):
            m.rib("Shadow",e,p,q,t,t+.095,-.64,-.45,"ftb")
    for j in range(6):
        y = 4.58+.146*j
        m.rib("Rail",e,p,q,y,y+.073,-.64,-.28,"ftb")
    m.panel("Shadow",e,p,q,4.55,5.46,-.65)
    braid(e,p,q,5.46,.96)
    braid(e,p,q,10.02,.82)
    c = (p+q)/2
    m.rib("Rail",e,c-1.12,c+1.12,2.78,2.91,-.64,-.42,"ftb")
    for t in (c-1.07,c,c+1.07):
        m.fin("Rail",e,t,.092,0,2.78,-.64,-.42)
    for s in (-1,1):
        m.fin("Bronze",e,c+.14*s,.055,.88,1.72,-.42,-.27,"ktb")


def ground():
    c = front.L-15.95
    a,b = c-5.95,c+5.95
    bottom = min(base(*p) for p in pod)
    m.wall("Ash",pod,bottom,0)
    m.flat("Ash",pod,0)
    m.flat("Ivory",pod,-.07,False)
    for e in E:
        n = 6 if e is front else 8 if e is back else 4 if e is end else (3 if e.L>22 else 2)
        bounds = [.84+i*(e.L-1.68)/n for i in range(n+1)]
        if e is front: bounds[-3:-1] = [a,b]
        for i,t in enumerate(bounds):
            p = t-.73 if i else 0
            q = t+.73 if i<n else e.L
            m.rib("Ivory",e,p,q,0,10.84,-.64,.04,"flr")
            m.rib("Ash",e,p+.17,q-.17,.16,10.8,.04,.12,"flrtb")
            if i and not (e is front and i==n-1):
                shop(e,bounds[i-1]+.73,p)
    # Break the continuous metal eave at the entrance, cap both returns.
    e = front
    j = E.index(front)
    walk = [front.plan(b)]+[q.p for q in E[j+1:]+E[:j+1]]+[front.plan(a)]
    m.moulding("Canopy",walk,[(-.67,10.84),(3.44,10.84),(3.44,11.1),(3.68,11.1),
                             (3.68,11.57),(3.94,11.57),(3.94,12.05),(-.66,12.05)],False)
    m.moulding("Rail",walk,[(3.69,11.24),(3.76,11.24),(3.76,11.4),(3.69,11.4)],False)
    for t in (a,b):
        m.rib("Canopy",e,t-.045,t+.045,10.84,12.05,-.67,3.94,"flrtb")
    for face in E:
        for t in bays(face.L,2.05)[1:-1]:
            if face is front and a-1<t<b+1: continue
            m.rib("Rail",face,t-.035,t+.035,10.72,10.84,.17,3.37,"flrb")
            # Square coffers with a second, rotated inner frame on the soffit.
            for i in range(4):
                x=t+.85
                if x+.85>face.L: break
                angle = pi/2*i
                m.beam("Bronze",face.at(x+.81*cos(angle),10.775,1.78+.81*sin(angle)),
                       face.at(x-.81*sin(angle),10.775,1.78+.81*cos(angle)),.07,.12,False)
            if x+.85<=face.L:
                for s in (-1,1):
                    m.beam("Rail",face.at(x-.7,10.78,1.78-.7*s),face.at(x+.7,10.78,1.78+.7*s),.062,.12,False)
    portal(e,c)


def portal(e,c):
    for p,q,h in ((-5.95,-3.92,0),(3.92,5.95,0),(-3.92,3.92,13.76)):
        m.rib("Marble",e,c+p,c+q,h,15.83,-.76,1.36)
    for s in (-1,1):
        rosette(m,"Lattice",e,c+4.87*s,14.81,1.38,.62)
        m.fin("Bronze",e,c+s*3.86,.09,0,13.76,-.69,1.39)
        for j in range(1,9):
            m.panel("Rail",e,c+s*4.93-1,c+s*4.93+1,j*1.57,j*1.57+.034,1.423)
        t=c+s*2.79
        m.panel("DoorGlass",e,t-.98,t+.98,0,3.53,-.27)
        for f in (-1,0,1): m.fin("Bronze",e,t+f*.97,.08,0,3.53,-.33,-.15)
        m.rib("Bronze",e,t-1,t+1,3.53,3.64,-.67,-.15,"flrtb")
        for f in (-1,1): m.fin("Rail",e,t+f*.11,.05,.8,1.7,-.15,.015,"ktb")
        m.collider([e.plan(c+s*u,d) for u,d in [(3.9,0),(5.96,0),(5.96,1.34),(3.9,1.34)]],0,15.83)
    curtain(m,e,"Glass","Shadow",c-3.92,c+3.92,0,13.76,-.64,1.32,1.91)
    revolving(m,e,c,0,-.17,1.68,4.08)
    glass_canopy(m,e,c-3.82,c+3.82,7.86,-.53,4.6,"Steel","Clear",8,2.7)
    for t in (c-3.74,c+3.74):
        m.extrude("Rail",e,t,[(-.54,7.51),(4.61,7.51),(4.61,7.8),(4.19,8.39),(-.54,8.39)],.12)
    for y,d in ((7.6,4.54),(7.93,4.46),(8.22,4.08)):
        m.rib("Rail",e,c-3.81,c+3.81,y,y+.17,d-.19,d,"flrtbk")
    m.collider(circle(*e.plan(c,-.17),1.68,10),0,4.08)


def slab(key, x0, x1, z0, z1, y0, y1, faces="tb"):
    m.prism(key,plan(x0,x1,z0,z1),y0,y1,"t" in faces,"b" in faces)


def roof():
    """Both crowns as in the parcel-3328-6 drone photo 2: broad flat rims, sunk wells and a cream plant deck."""
    # U-shaped stone coping; the side facing the slot stays open.
    rim = 1.75
    outline = [pt(u,v) for u,v in [(0,22.5),(rim,22.5),(rim,W-rim),(L-rim,W-rim),
                                   (L-rim,22.5),(L,22.5),(L,W),(0,W)]]
    m.prism("Stone",outline,CAP-.94,CAP,bottom=True)
    # Oversailing metal ring over the northwest slab with cross bars between the wells.
    lo,hi = 82.36,83.52
    outer = plan(-1.7,L+1.7,-1.9,15.3)
    U,V = [.9,10.4,20.4,35.4,45.2,L-.9],[1.9,8.4,13.6]
    holes = []
    for i,(a,b) in enumerate(zip(U,U[1:])):
        a,b = a+(.45 if i else 0),b-(.45 if i<4 else 0)
        holes += [plan(a,b,V[0],V[1]-.4),plan(a,b,V[1]+.4,V[2])] if i in (0,1,4) else [plan(a,b,V[0],V[2])]
    m.prism("Canopy",outer,lo,hi-.42,top=False,bottom=True,holes=holes)
    m.prism("Canopy",offset(outer,.22),hi-.42,hi,bottom=True,holes=holes)
    m.collider(plan(-1.7,L+1.7,-1.9,1.9),lo,hi)
    for r in (nw,se):
        m.prism("Ash",offset(r,-.14),TOP,TOP+.44,holes=[offset(r,-.49)])
    def xyz(x,y,z):
        X,Z = pt(x,z)
        return X,y,Z
    # Raking posts with cross bracing carry the ring.
    for j in range(6):
        u = .9+j*(L-1.8)/5
        for v,s in ((1.1,-1),(13.2,1)):
            m.beam("Steel",xyz(u,TOP,v),xyz(u,lo+.03,v+s*.9),.3,.34,False)
            if j<5:
                for y,t in ((TOP+.2,lo),(lo,TOP+.2)):
                    m.beam("Rail",xyz(u,y,v),xyz(u+(L-1.8)/5,t,v),.11,caps=False)
    # Horizontal struts tie the stone screen to the plant deck.
    slab("Rail",2,L-2,33.05,33.25,81.95,82.25)
    for j in range(23):
        u = 2.6+2.27*j
        slab("Stone",u-.12,u+.12,33.25,W-rim+.03,82.0,82.3)
    for u in (3,14,25,36,47,L-3):
        m.beam("Rail",xyz(u,TOP,33.15),xyz(u,81.96,33.15),.2,caps=False)
        m.beam("Rail",xyz(u,TOP+.1,33.1),xyz(min(u+4.5,L-2),81.95,33.1),.12,caps=False)
    # Cream plant deck, stepped in plan, standing between the two rims.
    P = 82.05
    deck = [(8.5,14.6),(8.5,22.4),(20,22.4),(20,25.4),(30.5,25.4),(30.5,31.8),(46,31.8),(46,16.2),(42.6,16.2),(42.6,14.6)]
    ring = [pt(u,v) for u,v in deck]
    m.wall("Ash",ring,TOP-.2,P)
    m.flat("Deck",ring,P)
    m.wall("Rail",offset(ring,-.06),P,P+.38)
    m.wall("Rail",offset(ring,-.24),P,P+.38,inward=True)
    m.flat("Rail",offset(ring,-.06),P+.38,holes=[offset(ring,-.24)])
    m.collider(plan(8.5,46,14.6,22.4),TOP-.2,P)
    m.collider(plan(30.5,46,22.4,31.8),TOP-.2,P)
    # Pale sloping screen over the slot at the southwest end.
    A = [xyz(3.2,TOP-.17,14.45),xyz(3.2,TOP-.17,22.25),xyz(8.4,P-.2,22.25),xyz(8.4,P-.2,14.45)]
    m.quad("Plant",*A)
    for v,flip in ((14.45,0),(22.25,1)):
        q = [xyz(3.2,TOP-.17,v),xyz(8.4,TOP-.17,v),xyz(8.4,P-.2,v)]
        m.tri("Plant",*(q[::-1] if flip else q))
    # Solar fields either side of the crane rail.
    for v in (5,25.9):
        base_y = TOP+.02 if v<10 else P
        for j in range(5):
            for k in range(4):
                u0,v0 = 31.4+j*2.14,v+k*1.42
                r = plan(u0,u0+2.04,v0,v0+1.24)
                p = [(x,base_y+(.34 if i<2 else .8),z) for i,(x,z) in enumerate(r)]
                m.quad("Solar",*p[::-1])
                m.quad("Rail",*p)
        for k in range(4):
            slab("Rail",31.5,42,v+k*1.42+.86,v+k*1.42+.98,base_y,base_y+.6,"t")
    for v in (17.2,20.4):
        slab("Rail",9.6,45,v,v+.42,P,P+.44,"t")
        for u in range(11,45,3):
            slab("Steel",u,u+.2,v-.2,v+.62,P+.44,P+.58,"t")
    # Facade crane on the rails; the satellite image shows the arm along the slab.
    slab("Steel",18.4,21.4,17.3,20.7,P+.58,P+1.7,"t")
    slab("Steel",19.5,20.3,18.5,19.4,P+1.7,P+3,"t")
    m.beam("Steel",xyz(16.6,P+3.1,19),xyz(35,P+3.4,19),.42,.5)
    slab("Steel",15.6,17.6,18.3,19.7,P+2.5,P+3.6)
    # Chillers, ducts and tanks in the wells.
    for u,v,w,d,h,fans in [(2.4,9.6,3.2,3.4,2.1,1),(6.4,9.6,3.2,3.4,2.1,1),(36.4,9.9,3,3,1.9,1),(47,3,3.4,4.2,2,1),(50.7,3,2.6,4.2,2,1),(47,9.4,6,3,1.6,2),
                           (3.4,25,3.6,6.4,2,2),(8.4,25,3.6,6.4,2,2),(13.6,27,4.6,3.2,1.5,2),(47.6,24.6,4,6.4,2,2),(22,27.4,3,3,2.6,0)]:
        slab("Plant",u,u+w,v,v+d,TOP+.35,TOP+h)
        for e in edges(plan(u,u+w,v,v+d)):
            for i in range(4):
                m.panel("Rail",e,.2,e.L-.2,TOP+.55+i*.3,TOP+.7+i*.3,.07)
        for k in range(fans):
            x,z = pt(u+(w/2 if d>=w else w*(k+.5)/fans),v+(d*(k+.5)/fans if d>=w else d/2))
            m.prism("Rail",circle(x,z,1.15,12),TOP+h,TOP+h+.24,top_key="Shadow")
            m.flat("Plant",circle(x,z,.3,7),TOP+h+.31)
    for u,v,l in ((12.4,2.4,6.6),(12.4,3.8,6.6),(12.4,5.2,6.6),(22,3,7.6),(22,5.6,7.6)):
        slab("Rail",u,u+l,v,v+.72,TOP+.7,TOP+1.35)
    slab("Rail",12.6,13.6,2.4,7.4,TOP+1.35,TOP+2)
    slab("Ivory",22,30,9.6,13.4,TOP,81.2,"t")
    for u in (23,37,49):
        slab("Rail",u,u+.72,26,32,TOP+.6,TOP+1.3) if u<30 else None


def terrace():
    roof = plan(-12.6,-5.4,16,23)
    m.prism("Ash",roof,33.8,37.12)
    m.prism("Rail",offset(roof,.2),37.12,37.4,bottom=True)
    for e in edges(roof):
        for j in range(12):
            y = 34.23+j*.21
            m.rib("Steel",e,.52,e.L-.52,y,y+.1,0,.16,"flrtb")
    m.collider(roof,33.8,37.4)
    m.prism("Plant",plan(-11,-8.8,17.2,20.4),37.4,38.44)
    m.flat("Shadow",circle(*pt(-9.9,18.8),.86,14),38.51)
    path = [pt(0,W),pt(-11.1,W),pt(-30,18.4),pt(-30,0),pt(0,0)]
    m.moulding("Clear",path,[(-.26,33.8),(-.2,33.8),(-.2,34.92),(-.26,34.92),(-.26,33.8)],False)
    m.moulding("Steel",path,[(-.3,34.93),(-.16,34.93),(-.16,35.03),(-.3,35.03),(-.3,34.93)],False)
    g = random.Random(37)
    for p,q in zip(path,path[1:]):
        e = Edge(p,q)
        for t in bays(e.L,1.6)[1:-1]: m.fin("Rail",e,t,.055,33.8,34.95,-.35,-.27,"k")
        for i,t in enumerate(bays(e.L,3.7)[1:-1]):
            r = [e.plan(t+x,d) for x,d in [(-1.7,-1),(1.7,-1),(1.7,-2.48),(-1.7,-2.48)]]
            m.prism("Ivory",r,33.8,34.4,top_key="Steel")
            for dx in (-1,0,1):
                x,z = e.plan(t+dx,-1.73)
                tree = i%2==0 and dx==0
                h = g.uniform(2.3,3.2) if tree else g.uniform(.9,1.6)
                y = 35.4 if tree else 34.31
                if tree: m.prism("Bronze",circle(x,z,.09,6),34.4,35.6)
                m.loft("Leaf",[(y,circle(x,z,.4,7)),(y+h*.3,circle(x+.1,z,.86,7,.3)),
                                                 (y+h*.7,circle(x-.07,z+.1,.7,7,.1)),(y+h,circle(x+.09,z,.24,7))],bottom=tree)


tower()
podium()
ground()
roof()
terrace()
m.export()
