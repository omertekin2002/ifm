"""VakıfBank. Metres, plaza datum. The two forecourts face in opposite directions."""
from ornament import *
import legacy
from site_levels import base

CX = 163.4            # podium
# Tower axis (rebuild-spec 1b).
TX, TZ = 163.4, 47


# Tower glass from the facets that lean down (they mirror the ground) to those that lean up (they mirror the sky).
FACETS = ("Facet1", "Facet2", "Facet3", "Facet4")
LINES = ("Mullion",)+FACETS[:3]     # glazing bars one step darker than their glass: far away they must not turn into dashes
FACET_RGB = ((70, 88, 95), (92, 111, 117), (111, 130, 136), (131, 149, 154))


def materials(m):
    for key, kind, rgb in [
        ("Glass", "Glass", (62, 86, 94)), ("Smoke", "Glass", (50, 72, 80)),
        ("Hall", "Glass", (150, 165, 175)),
        ("Lobby", "Glass", (42, 60, 63)), ("DoorGlass", "Glass", (66, 89, 93)),
        ("Mullion", "Metal", (48, 61, 68)), ("Edge", "Metal", (170, 160, 142)),
        ("Bronze", "Metal", (143, 114, 79)), ("Dark", "Metal", (39, 40, 44)),
        ("Fold", "Metal", (52, 52, 54)), ("Blade", "Metal", (78, 77, 78)),
        ("Eave", "Metal", (130, 135, 141)), ("Roof", "Metal", (131, 131, 137)),
        ("Stone", "Limestone", (205, 196, 182)), ("Vent", "Granite", (91, 93, 91)),
        ("White", "SmoothPlastic", (236, 236, 229)), ("Orange", "SmoothPlastic", (242, 158, 25)),
        ("Lit", "Neon", (255, 226, 165)), ("Garden", "Grass", (99, 118, 73)), ("Deck", "WoodPlanks", (122, 78, 58)),
        ("Timber", "WoodPlanks", (104, 60, 44)), ("Skylight", "Glass", (92, 116, 128)),
        # Road portal: matt soffit, unlit room behind the glass, dimmed ceiling lines, panes that mirror the sky.
        ("Soffit", "SmoothPlastic", (30, 30, 32)), ("Inside", "SmoothPlastic", (22, 23, 25)),
        ("Glow", "Neon", (150, 122, 78)), ("Sheen", "Glass", (164, 169, 171)), *zip(FACETS, ["Glass"]*4, FACET_RGB)]:
        m.mat(key, kind, rgb, .12 if kind == "Glass" else 0)
    m.mat("Screen", "Glass", (24, 30, 34), .16, .4, shadow=False)


def build(which):
    a = which == "A"
    s = 1 if a else -1
    m = legacy.begin("Vakif" + which, (CX, s*47))
    materials(m)
    # These are visible crown levels relative to the deck. The old heights
    # include about 30 m below it (check ne-19, ne-10 and sw-east-15).
    tower(m, s, 190 if a else 121, 8 if a else 6, 5 if a else 4)
    plan = footprints()[m.name]
    z0, z1 = min(abs(z) for x,z in plan), max(abs(z) for x,z in plan)
    building = rect(CX-22, CX+22, s*z0, s*z1)
    front = nearest(edges(building), CX, s*z1)
    low = base(CX, s*z1)
    podium(m, s, building, front, low)
    canopy(m, s, front, low)
    hall(m, s)
    assert m.count() <= 75000
    return m


def tower(m, s, h, rows, floors):
    # Preserve the opening and twist of blender/vakif.py, with a common
    # diagonal for each pair of triangular facets.
    # Below the waist the glass sweeps out like a tent to a square just inside the podium eave (drone-49, sw-east-20,
    # video 0m33 and 2m43; satellite: facets out to X 184 and Z 20-24).
    spread = 92 if s>0 else 58
    waist,crest = (23.0,26.5) if s>0 else (21.0,26.5)      # A tapers less than B (dergi-2022, sw-east-07/08)
    square = (-22.4, 21.6, -TZ+19, 74-TZ if s>0 else 69-TZ)          # x0, x1, z0, z1 about the axis, +z to the road
    def reach(x,z):
        k = min((square[1] if x>0 else square[0])/x if abs(x)>1e-6 else 9e9, (square[3] if z>0 else square[2])/z if abs(z)>1e-6 else 9e9)
        return x*k, z*k
    sections = []
    for j in range(rows+1):
        f = j/rows
        r = waist + (crest-waist)*max(0,2*f-1)**2
        angle = pi/8 - (rows-j)*pi/21
        y = 16.6+(h-16.6)*f
        ring = [legacy.rotate((r*(.848 if i%2 else 1),0),angle+i*pi/8) for i in range(16)]
        w = max(0,(spread-y)/(spread-16.6))**1.12
        if w:
            goal = [reach(x,z*s) for x,z in ring]
            for c in ((a,b) for a in square[:2] for b in square[2:]):       # one vertex on every corner
                i = min(range(16), key=lambda i: hypot(goal[i][0]-c[0],goal[i][1]-c[1])); goal[i] = c
            ring = [(x+(g[0]-x)*w, z+(g[1]*s-z)*w) for (x,z),g in zip(ring,goal)]
        sections.append((y,ring))
    def world(p,y):
        return np.array([p[0]+TX,y,p[1]+s*TZ])
    lean = facet_leans([[tuple(world(p,y)) for p in ring] for y,ring in sections])
    for j, ((y,r),(top,q)) in enumerate(zip(sections,sections[1:])):
        for i in range(16):
            a,b = [world(r[k],y) for k in (i,i-1)]
            c,d = [world(q[k],top) for k in (i,i-1)]
            # Each half diamond is a separate plane. Keep the glass watertight
            # at the folds and offset glazing bars along its own normal.
            for upper, (u,v,w) in enumerate(((a,b,d),(d,c,a))):
                tone = lean[j][i][upper]
                key,line = FACETS[tone],LINES[tone]
                m.tri(key,tuple(u),tuple(v),tuple(w))
                n = np.cross(v-u,w-u)
                n /= np.linalg.norm(n)
                assert n @ (u-world((0,0),u[1])) > 0
                def point(x,y,depth=.074):
                    return tuple(u + (v-u)*x + (w-u)*y + depth*n)
                def bar(x1,y1,x2,y2,width,depth):
                    p,b = np.array(point(x1,y1,depth)),np.array(point(x2,y2,depth))
                    delta = np.cross(n,b-p)*(width/2/np.linalg.norm(b-p))
                    m.quad(line,tuple(p-delta),tuple(b-delta),tuple(b+delta),tuple(p+delta))
                for k in range(1,floors):
                    t = k/floors
                    bar(0,t,1-t,t,.082,.074)
                for k in range(1,6):
                    t = k/6
                    bar(t,0,t,1-t,.05,.14)
                    bar(t,0,0,t,.047,.21)
                # Louvred openings: A has pairs at Y 88 and 186, B one beside its badge and one on the flank.
                vents = (i in (5,6) and j in (3,7)) if s==1 else (j==5 and i in (11,15))      # sw-east-08/-15/-20; ne-10
                if upper and vents:
                    for k in range(10):
                        t = .25+.026*k
                        m.quad("Dark" if k%2 else "Mullion",point(.1,t,.29),point(.43,t,.29),
                               point(.43,t+.026,.29),point(.1,t+.026,.29))
                if upper and j==rows-1 and i in ((4,0) if s==1 else (12,)):
                    # The badge is on the tilted glass, not on a freestanding signboard.
                    right = u-v
                    right /= np.linalg.norm(right)
                    up = np.cross(n,right)
                    center = (v+u)*.5 - 3.7*up + n*.36
                    badge(m,lambda x,y,d: tuple(center+right*x+up*y+n*d),6.3,"Orange","White")
                if (i+j)%2==0:
                    for k in range(floors):
                        t = (k+.13)/floors
                        for col in range(3):
                            x = .08+col*.20
                            if t+x+.17 >= .99 or (vents and upper): continue
                            # Small vents: a thin outline filled with the glass of the facet (sw-east-20).
                            p = [point(x,t,.3),point(x+.11,t,.3),point(x,t+.083,.3)]
                            m.tri(line,*p)
                            m.tri(key,point(x+.015,t+.01,.37),point(x+.085,t+.01,.37),point(x+.015,t+.065,.37))
            for v in (c,d):
                m.beam("Dark", a,v,.22,.23,False)
                # Light arris along the outer face of the dark joint, square to it.
                run = (v-a)/np.linalg.norm(v-a); side = np.array([-run[2],0,run[0]]); side /= np.linalg.norm(side)
                off = np.cross(run,side); off *= .147*np.sign(off @ ((a+v)/2-world((0,0),(y+top)/2)))
                m.beam("Edge",a+off,v+off,.11,.085,False)
        for i,p in enumerate(q):
            if j < rows-1: m.beam(LINES[lean[j][i][1]],world(p,top),world(q[i-1],top),.143,caps=False)
    rim = [(TX+x,s*TZ+z) for x,z in sections[-1][1]]
    m.moulding("Dark",rim,[(.05,h-.11),(.05,h+.3),(-.4,h+.3),(-.4,h-.35)])
    m.collider(circle(TX,s*TZ,19,10),16.5,h-3)
    for y0,y1 in ((17,30),(30,45)):
        g=1-(y0-17)/(spread-17)
        m.collider(rect(*(TX+21+(q-21)*g if q>0 else TX-21+(q+21)*g for q in square[:2]),*(s*(TZ+(21 if q>0 else -21)+(q-(21 if q>0 else -21))*g) for q in square[2:])),y0,y1)
    crown(m,s,rim,h)


def facet_leans(P):
    """Tone 0-3 of every facet by the way it leans. Triangles above and below a floor joint form one tall diamond and share
    a tone. The tones run on in long diagonals (ne-10, ne-19); the flared foot turns lighter and the crown darker, the side
    toward the sun a little lighter (drone-49)."""
    tilt = []
    for r,q in zip(P,P[1:]):
        row = []
        for i in range(16):
            a,b,c,d = (np.array(v) for v in (r[i],r[i-1],q[i],q[i-1]))
            N = [np.cross(b-a,d-a),np.cross(c-d,a-d)]; N = [n/np.linalg.norm(n) for n in N]
            row.append([degrees(math.asin(n[1]))+.6*(n[2]-n[0])/sqrt(2) for n in N])
        mean = sum(map(sum,row))/32
        tilt.append([[v-mean*.62 for v in pair] for pair in row])
    n = len(tilt)
    # Half lean, half a slow wave that moves on by one facet per row: by lean alone every second column stays dark from the
    # waist to the crown and the tower looks striped (ne-19).
    def tone(j,i):
        lean = np.mean([tilt[k][i][u] for k,u in ((j-1,1),(j,0)) if 0<=k<n])
        return int(np.searchsorted((-3.4,-.4,2.7),.5*lean+2.2*cos(pi/2*(i+j)-pi/4)))
    return [[[tone(j,i),tone(j+1,i)] for i in range(16)] for j in range(n)]


def badge(m, point, size, face, ink, back=False):
    # Orange rounded B with a swept white V cut into the left lobe.
    poly = [(-.5,-.37),(.19,-.37),(.35,-.33),(.43,-.24),(.44,-.12),(.38,-.035),(.29,.005),
            (.40,.048),(.47,.15),(.48,.24),(.43,.34),(.32,.384),(-.31,.384),(-.42,.345),(-.48,.27)]
    def fan(key,path,depth,center):
        for p,q in zip(path,path[1:]+path[:1]):
            m.tri(key,point(center[0]*size,center[1]*size,depth),point(p[0]*size,p[1]*size,depth),point(q[0]*size,q[1]*size,depth))
    fan(face,poly,0,(-.04,0))
    if back: fan(face,poly[::-1],-.115,(-.04,0))
    for p,q in zip(poly,poly[1:]+poly[:1]):
        m.quad(face,point(p[0]*size,p[1]*size,0),point(p[0]*size,p[1]*size,-.115),
               point(q[0]*size,q[1]*size,-.115),point(q[0]*size,q[1]*size,0))
    fan(ink,[(-.44,-.31),(-.32,-.31),(.15,.26),(.28,.335),(.13,.335),(.01,.29),(-.31,-.14),
             (-.255,.22),(-.19,.295),(-.35,.27),(-.393,.195)],.073,(-.364,-.226))


def fans(m,x,z,y,yaw,n=2,h=2.2):
    # Cooler block with n round fans, seen in the satellite photo.
    L=n*3.2
    r=[(x+u*cos(yaw)-v*sin(yaw),z+u*sin(yaw)+v*cos(yaw)) for u,v in ((-L/2,-1.7),(L/2,-1.7),(L/2,1.7),(-L/2,1.7))]
    m.prism("White",r,y,y+h)
    for i in range(n):
        u=(i+.5)*3.2-L/2
        m.lathe("Dark",x+u*cos(yaw),z+u*sin(yaw),[(1.32,y+h),(1.32,y+h+.3),(.01,y+h+.3)],12)


def crane(m,x,z,y,yaw,reach,h):
    dx,dz=cos(yaw),sin(yaw)
    m.block("Dark",x-1.4,x+1.4,y,y+1.2,z-1.4,z+1.4)
    m.beam("Dark",(x,y+1,z),(x,y+h,z),1.05)
    m.beam("Dark",(x-dx*4,y+h+.3,z-dz*4),(x+dx*reach,y+h+.5,z+dz*reach),.75,.8)
    m.beam("Dark",(x-dx*5.6,y+h+.1,z-dz*5.6),(x-dx*2.6,y+h+.1,z-dz*2.6),2,1.7)
    e=(x+dx*reach,z+dz*reach)
    m.beam("Dark",(e[0]-dz*2.2,y+h+.2,e[1]+dx*2.2),(e[0]+dz*2.2,y+h+.2,e[1]-dx*2.2),.5,.6)
    m.beam("Dark",(x+dx*2,y+h-1.8,z+dz*2),(x+dx*6,y+h+.2,z+dz*6),.3,caps=False)


def crown(m,s,rim,h):
    """Cream walkway with the double crane rail, a shallow well with plant (satellite-07, drone-14/23, dergi-2022)."""
    y=h-3
    lip,well=offset(rim,-.4),offset(rim,-4.1)
    m.flat("Stone",lip,h-.35,holes=[well])
    m.wall("Stone",well,y,h-.35,inward=True)
    m.flat("Stone",well,y)
    for d in (-1.5,-2.75):
        m.moulding("Dark",rim,[(d+.09,h-.35),(d+.09,h-.22),(d-.09,h-.22),(d-.09,h-.35)])
    for x,z in rim: m.beam("Dark",(x,h+.3,z),(x,h+.95,z),.12)
    P=lambda r,a: (TX+r*cos(a),s*(TZ+r*sin(a)))
    if s>0:
        for k in range(4):
            a=radians(12+48*k+6); c=P(13.3,a); fans(m,*c,y,s*(a+pi/2),2)
        for k in range(5):
            a=radians(-6+48*k); p,q=P(8.5,a),P(18.3,a)
            m.beam("Stone",(p[0],y+1.3,p[1]),(q[0],y+1.3,q[1]),.5,2.6)
        m.block("White",TX-4,TX+3,y,y+2.6,s*TZ+3,s*TZ+7.4)
        crane(m,TX-5,s*TZ-7,y,.25,11,5.8)
    else:
        c=(TX-11,s*TZ+2); fans(m,c[0],c[1]-1.7,y,0,2); fans(m,c[0],c[1]+1.7,y,0,2)
        fans(m,TX+12.5,s*TZ-10.5,y,-.75,2); fans(m,TX+13.6,s*TZ-4,y,0,2)
        m.block("Vent",TX+1.4,TX+7,y,y+2,s*TZ-17.4,s*TZ-11.5)
        m.block("Roof",TX+12,TX+17,y,y+.9,s*TZ-1.4,s*TZ+1.4)
        crane(m,TX-7,s*TZ-14,y,2.6,12,5.8)


def lettering(m,e,t,y,d,width,key="Orange",ink="White",color=(247,246,234),back=False):
    size=width*.166
    badge(m,lambda u,v,w: e.at(t+width*.414-u,y+v,d+w),size,key,ink,back)
    m.sign(e,t-.09*width,y,d,width*.81,size*.82,"VakıfBank",color)


def blade(m,e,t,w,lo,high,reach,depth,bend):
    # Tall folded plate, with the narrow vertical edge continuing into the rake.
    profile = [(-.18,lo),(depth,lo),(depth,bend),(reach,high),(reach-depth-.25,high),(-.18,bend+.4)]
    m.extrude("Blade",e,t,profile,w)
    for y in np.arange(max(lo+.85,-6.55),high-.18,1.42):
        d = depth+(reach-depth)*max(0,(y-bend)/(high-bend))
        m.panel("Fold",e,t-w/2,t+w/2,y,y+.027,d+.043)
    if lo<1:
        m.collider([e.plan(t+u,d) for u,d in ((-w/2,-.18),(w/2,-.18),(w/2,depth),(-w/2,depth))],lo,bend)


def podium(m,s,building,front,low):
    E = edges(building)
    street=nearest(E,CX,0)
    solids(m,s,building,front,street,low)
    for e in E:
        if abs(e.n[0])>.9:
            n=round(e.L/2.93)
            curtain(m,e,"Lobby","Dark",0,e.L,low,16.2,0,e.L/(2*n),2.34,.085,.11)
            for i in range(1,n):
                blade(m,e,i*e.L/n,.385,low,16.24,3.83,1.35,7.36)
        elif e.n[1]*s<0:
            street_face(m,e,s,low)
        else:
            lobby(m,e,low)
    for end in (0,street.L):
        blade(m,street,end,1.9,low,16.25,3.96,1.48,7.4)
    if s>0:
        for z in (17,22.5,28):
            r = rect(132.45,135.5,z-1.58,z+1.58)
            m.prism("Vent",r,-.24,2.85)
            for f in edges(r):
                for j in range(1,6):
                    m.panel("Fold",f,0,f.L,j*.46,j*.46+.02,.05)
                m.panel("Dark",f,0,f.L,2.85,3.59,-.09)
                for j in range(5):
                    m.rib("Blade",f,0,f.L,2.86+j*.14,2.93+j*.14,-.12,.07,"ftb")
                for t in (0,f.L-.18):
                    m.rib("Vent",f,t,t+.18,2.85,3.57,-.21,.04)
            m.prism("Roof",offset(r,.19),3.53,3.82,bottom=True)
            m.collider(r,0,3.8)


def street_face(m,e,s,low):
    # Actual glass line steps back behind the central bronze drum.
    c=e.L/2
    for l,r,d in ((0,c-5.25,0),(c-5.25,c+5.25,-1.65),(c+5.25,e.L,0)):
        curtain(m,e,"Lobby","Dark",l,r,low,16.25,d,1.44,2.3,.091,.12)
        if d:
            m.rib("Blade",e,l-.02,l,low,16.25,d,.04,"r"); m.rib("Blade",e,r,r+.02,low,16.25,d,.04,"l")
            m.rib("Stone",e,l,r,-.12,.08,d,1.55,"ftb")
            revolving(m,e,c,.08,-1.02,1.82,3.63)
            for u in (-3.4,3.4):
                m.windows(e,"Bronze","DoorGlass",[(c+u-1,c+u+1)],[(.08,3.32)],-1.15,.25,
                          c+u-1.18,c+u+1.18,.08,3.54,bars=("Bronze",.081,.14,[.5],[]))
            lettering(m,e,c,4.95,-.54,8.6,"White","Dark")
        else:
            m.panel("DoorGlass",e,l,r,.06,1.95,.06)
        m.rib("Fold",e,l,r,15.4,16.2,d,3.3,"tbflr")
    for i in range(1,16):
        t=i*e.L/16
        if abs(t-c)<5: continue
        jamb=abs(t-c)<6
        blade(m,e,t,1.25 if jamb else .43,low if jamb or s<0 else 4.34,16.2,3.95,1.44,7.4)
        if s>0 and not jamb:
            m.rib("Blade",e,t-.34,t+.34,low,3.59,-.12,1.16,"flr")
            m.rib("Eave",e,t-.42,t+.42,-.09,.24,0,1.25)
    if s>0:
        for l,r in ((.86,c-5.12),(c+5.12,e.L-.86)):
            m.rib("Fold",e,l,r,3.45,4.46,-.05,1.66)
            m.panel("Lit",e,l+.11,r-.11,3.55,4.36,1.73)
            m.panel("Orange",e,r-.84,r-.11,3.55,4.36,1.8)
            m.rib("Eave",e,l,r,3.35,3.45,0,1.96)
            for t in bays(r-l,2.82)[1:-1]:
                m.fin("Dark",e,l+t,.115,.09,3.38,0,.22)
    m.rib("Dark",e,c-5.2,c+5.2,3.68,3.96,-1.65,1.68,"flrtb")


PORTAL = (6.5, 4.2)       # half width of the entrance recess at its mouth and at the glazed screen (architects' plan)


def recess(e):
    """Depth of the entrance recess: 6.4 m at A, 5.2 m at B (plan)."""
    return 6.4 if e.n[1]>0 else 5.2


def solids(m,s,building,front,street,low):
    """The podium as solids for players, with both entrances left open up to their doors."""
    R=recess(front); (w0,w1),L,c=PORTAL,front.L,front.L/2
    def piece(e,pts,y0=low,y1=16.2): m.collider([e.plan(t,d) for t,d in pts],y0,y1)
    B=abs(front.p[1]-street.p[1])                   # depth of the podium
    piece(front,[(0,-R),(L,-R),(L,1.65-B),(0,1.65-B)])
    piece(front,[(0,0),(c-w0,0),(c-w1,-R),(0,-R)]); piece(front,[(L,0),(L,-R),(c+w1,-R),(c+w0,0)])
    piece(front,[(c-w0,0),(c+w0,0),(c+w1,-R),(c-w1,-R)],10.9)                       # over the vault
    piece(front,[(c-w0,0),(c+w0,0),(c+w1,-R),(c-w1,-R)],-7.9,-6.85)                 # its floor
    for t0,t1 in ((0,c-5.25),(c+5.25,L)): piece(street,[(t0,0),(t1,0),(t1,-1.65),(t0,-1.65)])
    piece(street,[(c-5.25,0),(c+5.25,0),(c+5.25,-1.65),(c-5.25,-1.65)],low,.08)
    m.collider(circle(*street.plan(c,-1.02),1.75,8),.08,3.63)
    for u in (-3.4,3.4): piece(street,[(c+u-1.18,-1.1),(c+u+1.18,-1.1),(c+u+1.18,-1.65),(c+u-1.18,-1.65)],.08,3.54)


def lobby(m,e,low):
    """Road front: dark clear glass with an unlit hall behind it, and a splayed, glazed entrance recess in the middle whose
    back screen holds the doors (plan; ne-10, ne-18, sw-east-08)."""
    R=recess(e); (w0,w1),L,c=PORTAL,e.L,e.L/2; floor=-6.85; top=11.0
    def face(a,b,inside):
        f=Edge(e.plan(*a),e.plan(*b)); q=e.plan(*inside)
        return f if (q[0]-f.p[0])*f.n[0]+(q[1]-f.p[1])*f.n[1]>0 else f.flip()
    sides=[face((c+k*w0,0),(c+k*w1,-R),(c,-R/2)) for k in (-1,1)]
    back=e.shifted(-R)
    # glass: both wings, the splayed cheeks and the screen
    for l,r in ((0,c-w0),(c+w0,L)):
        curtain(m,e,"Screen","Dark",l,r,low,top,0,1.42,2.55,.08,.12)
        m.panel("DoorGlass",e,l,r,low,low+bays(top-low,2.55)[1],.03)        # up to the first transom
    for f in sides: curtain(m,f,"Screen","Dark",0,f.L,floor,top,0,1.42,2.55,.07,.1)
    curtain(m,back,"Screen","Dark",c-w1,c+w1,floor,top,0,1.4,2.55,.07,.1)
    m.rib("Soffit",e,0,L,top-.16,top+.16,-.1,.2,"fbk")           # head against the soffit
    # The pale sky under the eave, mirrored. In the screen it ends in the arch line, with the dark eave above it (ne-18,
    # sw-east-14); its lowest row mirrors trees and is darker. In the wings: two full rows, then connected groups below them.
    d=-R*.45; w=w0+(w1-w0)*.45-.12; drop=-2.9            # the second arch: its crown stands at Y 5.6
    rows=bays(top-floor,2.55); y0,y1=floor+rows[2],floor+rows[3]
    m.panel("Facet3",back,c-w1,c+w1,y0,y1,.03)
    line=arch_lines(w,drop+.45,.53)[1]; X=[-w1]+[x for x,_ in line if abs(x)<w1]+[w1]
    for l,r in zip(X,X[1:]):
        u,v=np.interp((l,r),*zip(*line))
        m.quad("Sheen",back.at(c+l,y1,.03),back.at(c+l,u,.03),back.at(c+r,v,.03),back.at(c+r,y1,.03))
    rows=bays(top-low,2.55)
    for k,(l,r) in enumerate(((0,c-w0),(c+w0,L))):
        cols=bays(r-l,1.42); n=len(cols)-1
        m.panel("Sheen",e,l,r,low+rows[5],low+rows[6],.03)
        m.panel("Facet3",e,l,r,low+rows[4],low+rows[5],.03)
        for i,j in ((0,5),(7,n)) if k else ((0,4),(6,n)): m.panel("Facet3",e,l+cols[i],l+cols[j],low+rows[3],low+rows[4],.03)
    for k in (-1,1):                                     # corner posts of the recess
        m.fin("Dark",e,c+k*w0,.22,low,top,-.1,.16); m.fin("Dark",back,c+k*w1,.18,floor,top,0,.14)
    # hall: floor, ceiling, far wall, gallery
    far=-R-5.5
    ring=lambda pts,y: [e.at(t,y,d) for t,d in pts]
    m.poly("Vent",ring([(0,1.05),(L,1.05),(L,far),(0,far)],floor))
    m.rib("Vent",e,0,L,floor-.2,floor,0,1.05,"flr")            # its edge laps over the forecourt paving
    m.poly("Inside",ring([(0,-.02),(L,-.02),(L,far),(0,far)],top),False)
    m.panel("Inside",e.shifted(far),0,L,floor,top)
    for a,b in (((.05,0),(.05,far)),((L-.05,0),(L-.05,far))):
        f=face(a,b,(c,-1)); m.panel("Inside",f,0,f.L,floor,top)
    m.rib("Inside",e,.1,L-.1,1.9,2.6,far,-R-1.5,"ftb")
    for t in (4.6,10.4,33.6,39.4): m.fin("Soffit",e,t,.7,floor,top,-3.3,-2.6)
    for t in bays(L,2.57)[1:-1]:                         # ceiling lines, dim and small, inside the glass only
        if abs(t-c)>w0+.4: m.rib("Glow",e,t-.06,t+.06,top-.06,top-.03,-4.4,-.9,"b")
        m.rib("Glow",e,t-.7,t+.7,1.84,1.87,-R-2.2,-R-2.13,"b")
    for k in (.45,.62,.79): m.rib("Glow",e,c-1.9,c+1.9,top-.06,top-.03,-R*k-.05,-R*k+.05,"b")
    # second arch, standing free inside the recess
    foot=4.75+drop
    arch(m,e,w,drop,d-.55,1.1)
    for k in (-1,1):
        m.rib("Blade",e,*sorted((c+k*(w-.04),c+k*(w-.42))),floor,foot-.35,d-.5,d+.5,"flrk")
        m.collider([e.plan(c+k*(w-.21)+u,v) for u,v in ((-.21,d-.55),(.21,d-.55),(.21,d+.55),(-.21,d+.55))],floor,foot+.3)
    # doors in the screen: a revolving drum between two swing doors
    revolving(m,back,c,floor,.35,1.55,3.5)
    m.collider(circle(*back.plan(c,.35),1.45,8),floor,-3.3)
    for u in (-2.85,2.85):
        m.windows(back,"Bronze","DoorGlass",[(c+u-.85,c+u+.85)],[(floor,-3.6)],.3,.14,c+u-.97,c+u+.97,floor,-3.48,False,
                  bars=("Bronze",.07,.06,[.5],[.34]))
    lettering(m,back,c,.35,.22,6.6,"White","Dark")


def arch_lines(w,y,band):
    """Outer and inner line of a haunched polygonal arch, `band` metres high at the crown and .5 m more at the springing."""
    outer=[(k*w,z+y) for k,z in ((-1,4.75),(-.71,6.91),(-.38,8.02),(0,8.52),(.38,8.02),(.71,6.91),(1,4.75))]
    return outer,[(x,z-(band+.5*abs(x)/w)) for x,z in outer]


def arch(m,e,w,y,d,depth,band=.53):
    # Parallel front/back flanges.
    outer,inner=arch_lines(w,y,band)
    for i in range(6):
        for k,delta in (("Blade",d+depth),("Fold",d)):
            p=[e.at(22+u,v,delta) for u,v in (inner[i],outer[i],outer[i+1],inner[i+1])]
            m.quad(k,*(p if delta>d else p[::-1]))
        for line,flip in ((inner,False),(outer,True)):
            p,q=line[i:i+2]
            corners = [e.at(22+u,v,b) for (u,v),b in ((p,d),(p,d+depth),(q,d+depth),(q,d))]
            m.quad("Fold",*(corners if flip else corners[::-1]))


def canopy(m,s,e,low):
    road = 137.1 if s>0 else 133
    out = road-abs(e.p[1])
    foot = (117.8 if s>0 else 115.35)-abs(e.p[1])
    W=26.8
    # The soffit, turning up at the apron, is folded twice. The creases
    # alternate on each tier, terminating flush at the hem.
    a,b,c = foot+4.48,foot+6.54,out-2.46
    for k, (t0,t1) in enumerate(((0,14.18),(29.82,44))):
        for i in range(7):
            t = (14.18-i*2.57) if k==0 else (29.82+i*2.57)
            blade(m,e.shifted(foot-.8),t,.395,low,11.3,5.45,1.59,5.06)
            if i==6: continue
            mid = t+(-1 if k==0 else 1)*1.285
            for f in (-1,1):
                section=[(mid-1.28,5.37+f*.85),(mid,5.37+f*.33),(mid+1.28,5.37+f*.85)]
                for (u,v),(x,y) in zip(section,section[1:]):
                    m.beam("Blade",e.at(u,v,foot),e.at(x,y,foot),1.39,.68,False)
    arch(m,e,7.87,0,foot-.85,1.67,.85)
    rows=[(0,11.07,22.5,0),(a,11.07,22.7,0),(b,13.92,23.91,.37),(c,15.98,24.65,0)]
    def pt(row,i):
        d,y,w,fold = rows[row]
        # Sharp triangular pleats: the odd folds close to a point at the foot of each tier's far edge (ne-18).
        k = i+(-.86 if row==3 else .86 if row==1 else 0) if i%2 else i
        return e.at(22+w*(k/30-1),y+(i%2)*fold,d-(i%2)*fold)
    for j in range(3):
        for i in range(60):
            p,q,r,v=pt(j,i),pt(j+1,i),pt(j+1,i+1),pt(j,i+1)
            m.quad("Soffit" if j==0 else "Fold" if i%2 else "Dark",p,q,r,v)      # the first tier hangs over the entrance and stays matt
            if i%2==0:
                m.beam("Dark",p,q,.069,.079,False)
    # Return panels to the straight edges of the roof, including the back
    # and both narrow chamfers on either side of the proscenium.
    for i,sign in ((0,-1),(60,1)):
        for j in range(3):
            x,y=pt(j,i),pt(j+1,i)
            u,v=[e.at(22+sign*W,16.16,rows[k][0]) for k in (j,j+1)]
            m.quad("Fold",*([x,u,v,y] if i==0 else [x,y,v,u]))
        # Corner pieces between the last pleat, the side return and the flat border.
        x,w = pt(3,i),e.at(22+sign*W,16.16,c); k = e.at(22+sign*24.65,16.16,c+.18)
        for t in ((x,w,k),(x,k,w)): m.tri("Fold",*t)
    m.rib("Dark",e,-W+22,W+22,16.16,17,c,out,"b")
    m.rib("Dark",e,-W+22,W+22,16.16,17,c-.15,c,"f")
    # Horizontal border-to-pleat junction.
    for i in range(60):
        p,q=pt(3,i),pt(3,i+1)
        u,v=[e.at(22+24.65*(k/30-1),16.16,c+.18) for k in (i,i+1)]
        m.quad("Fold",p,u,v,q)
    for sign in (-1,1):
        l,r=sorted((22+22*sign,22+W*sign))
        m.rib("Dark",e,l,r,11,16.2,-.1,0,"f")
    roof = rect(CX-W,CX+W,s*6,s*road)
    m.wall("Eave",roof,16.16,17)
    m.flat("Roof",roof,17)
    m.flat("Dark",rect(CX-W,CX+W,s*6,e.p[1]),16.16,False)
    for i in range(1,67):
        t = 22-W+2*W*i/67
        m.rib("Eave",e,t-.028,t+.028,17,17.07,-abs(e.p[1])+6,out-.09,"lrtf")
    m.collider(roof,16.16,17)
    lettering(m,e,22,12.17,b+.24,16.6,"Edge","Fold",(201,190,161) if s>0 else (170,170,164),True)      # seen from behind in the portal


def hall(m,s):
    """Glass house on the podium roof: rust-coloured deck, screens, plant, hipped rooflights."""
    c=162.4; z0,z1=(74,114) if s>0 else (69,109)
    r=rect(c-23,c+23,s*z0,s*z1); top=26
    outer=nearest(edges(r),c,s*115)
    for f in edges(r):
        curtain(m,f,"Hall","Mullion",0,f.L,17,top-.75,0,1.52,4.2,.075,.098)
        m.rib("Dark",f,0,f.L,top-.75,top,-.35,.13,"fbk")
    lettering(m,outer,23,24.6,.4,17.5)
    inner=offset(r,-.35)
    m.flat("Dark",r,top,holes=[inner]); m.flat("Deck",inner,top-.45)
    m.collider(r,17,top-.45)
    y=top-.45
    B=lambda key,x0,x1,h,u0,u1,**k: m.block(key,x0,x1,y,y+h,*sorted((s*u0,s*u1)),**k)
    B("Stone",c-13,c+13,.06,z0+3,z1-9)
    for u in ((150,160.2),(161.6,171.8)) if s>0 else ((153,168.4),):
        v0,v1=(87,102) if s>0 else (79.5,97)
        k=rect(*u,s*v0,s*v1); m.prism("Mullion",k,y,y+.75)
        q=offset(k,-.35); mid=((u[0]+u[1])/2,y+(2 if s>0 else 4.2),s*(v0+v1)/2)
        for e in edges(q):
            a,b=e.at(0,y+.76),e.at(e.L,y+.76); m.tri("Skylight",a,mid,b)
            for t in bays(e.L,1.5)[1:-1]:
                w=1-abs(2*t/e.L-1); f=[e.at(t,y+.8)[i]+(((a[i]+(b[i]-a[i])*.5)*0+mid[i])-e.at(e.L/2,y+.8)[i])*w for i in range(3)]
                m.beam("Edge",e.at(t,y+.8),(f[0],f[1]+.04,f[2]),.07,caps=False)
            m.beam("Edge",a,mid,.13,caps=False)
        m.collider(k,y,y+2)
    # Air handlers in two rows on either side, behind slatted rust-brown screens.
    for sx in (-1,1):
        x=c+sx*16.4
        for j,(u,w,h) in enumerate(((z0+9,5.6,2.6),(z0+16,6.2,3.1),(z0+23.4,5.4,2.4),(z0+29,3.4,1.9))):
            B("White",x-3.4,x+(.4 if j%2 else 1.1),h,u-w/2,u+w/2)
            B("Roof",x+1.9,x+3.9,h*.7,u-w/2+.4,u+w/2-.6)
            m.tube("Roof",[(x-1.4,y+h,s*u),(x-1.4,y+h+.9,s*u),(x+2.8,y+h+.9,s*u),(x+2.8,y+.7*h,s*u)],.42,8,False)
            for v in (-1.3,1.3): m.lathe("Dark",x-1.2,s*(u+v),[(.85,y+h),(.85,y+h+.24),(.01,y+h+.24)],10) if w>5 else 0
        e=Edge((c+sx*21.2,s*(z0+5)),(c+sx*21.2,s*(z0+32))); e=e if e.n[0]*sx>0 else e.flip()
        for f in (e,e.flip()):
            m.panel("Timber",f,0,f.L,y,y+2.7,.09)
            for t in bays(f.L,.9): m.fin("Deck",f,min(max(t,.1),f.L-.1),.16,y,y+2.8,.09,.2,"t")
        m.beam("Timber",(c+sx*21.2,y+2.75,s*(z0+5)),(c+sx*21.2,y+2.75,s*(z0+32)),.3,.12)
    B("Stone",c-21.5,c+21.5,.5,z1-7.6,z1-1.2); B("Garden",c-21,c+21,.8,z1-7,z1-1.8)
    B("Stone",c-15,c-3,2.4,z0+.8,z0+2.8)
