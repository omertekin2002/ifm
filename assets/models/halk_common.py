"""Halkbank. Draw looking toward the ring road (+Z), then reflect B in the spine.
Dimensions from sw-east-02/03/15/20, ne-05/09/11/19, IMG_0438 and the satellite roof survey.
"""
from ornament import *
import legacy
from site_levels import base

NAVY = (23, 56, 118)


def materials(m):
    for key, kind, rgb in [
        ("Gate", "Glass", (62, 100, 140)), ("Office", "Glass", (62, 90, 98)),
        ("Blue", "Glass", (70, 120, 190)), ("Link", "Glass", (58, 88, 104)),
        ("Shop", "Glass", (48, 68, 73)), ("Dark", "Metal", (42, 49, 55)),
        ("Grid", "Metal", (88, 84, 80)), ("Jamb", "Metal", (105, 95, 88)),
        ("Stone", "Limestone", (222, 212, 194)), ("Reveal", "Limestone", (190, 178, 165)),
        ("Honey", "Limestone", (205, 190, 162)), ("Tile", "Limestone", (214, 196, 171)),
        ("Fascia", "Marble", (116, 109, 102)), ("Light", "Metal", (197, 201, 190)),
        ("Pylon", "Metal", (75, 75, 77)), ("Roof", "Concrete", (146, 142, 136)),
        ("Navy", "SmoothPlastic", NAVY), ("Lit", "Neon", (254, 225, 175)),
        ("Green", "Grass", (96, 121, 74)), ("White", "SmoothPlastic", (232, 233, 229)), ("Steel", "Metal", (134, 153, 144)), ("Joint", "Limestone", (170, 152, 124))]:
        m.mat(key, kind, rgb, .12 if kind == "Glass" else 0)
    m.mat("Clear", "Glass", (146, 184, 183), .13, .55)


def build(which):
    m = legacy.begin("Halk" + which, (0, 0))
    materials(m)
    a = which == "A"
    # Heights and B's X from rebuild-spec 1c and conflicts 4-5. B's outer face stays at Z -115, where the satellite
    # shows its limestone base wall (-113.5); the inner face of the crown box, -75, is the spec's.
    x, z, h = (70, 126.1, 202) if a else (68.65, 115, 147)
    low = base(x, z if a else -z)
    outline = footprints()[m.name]
    # The traced plan puts A's west end at 27.1; sw-east-02, -06 and the satellite roof all give 23.
    west = 23.1 if a else min(u for u, v in outline)
    street = min(abs(v) for u, v in outline)
    main = rect(west, 87.7, 65.2, 107.7 if a else 101.9)
    wing = rect(100.5, 124, street, 108)
    link = rect(87.7, 100.5, 67.2, 105.4 if a else 101)
    mark = {k: len(v) for k, v in m.tris.items()}, len(m.colliders), len(m.signs)
    podium(m, a, main, wing, link, low, x)
    stretch(m, mark)
    tower(m, a, x, z, h, low)
    if a:
        south(m, low)
    else:
        north(m, low)
        for k, tris in m.tris.items():
            m.tris[k] = [tuple((u, y, -v) for u, y, v in tri[::-1]) for tri in tris]
        for s in m.signs:
            s['pos'][2] *= -1
            s['normal'][1] *= -1
        for c in m.colliders:
            c['ring'] = [(u, -v) for u, v in c['ring'][::-1]]
    assert m.count() <= 80000
    return m


def stretch(m, mark, y0=11.6, y1=31.8, dy=2.0):
    """The giant order is 24.8 m, not 22.8: sw-east-02/07/20 and ne-05/10 all put the cornice at Y 35-37. Everything
    above the shaft moves up by dy, the shaft itself is stretched."""
    f = lambda y: y if y <= y0 else y+dy if y >= y1 else y+dy*(y-y0)/(y1-y0)
    for k, tris in m.tris.items():
        i = mark[0].get(k, 0)
        tris[i:] = [tuple((p[0], f(p[1]), p[2]) for p in t) for t in tris[i:]]
    for c in m.colliders[mark[1]:]: c['y0'], c['y1'] = f(c['y0']), f(c['y1'])
    for g in m.signs[mark[2]:]: g['pos'][1] = round(f(g['pos'][1]), 3)


def halk_logo(m, e, t, y, d, w, backing=False):
    """Seven nested strokes stepped into the silhouette of an H."""
    for i in range(-6,7):
        x = t+i*w*.072
        h = w*(.35+.13*(1-abs(abs(i)-3)/3)-max(0,3-abs(i))*.065)
        if backing:
            m.panel("Light",e,x-.044*w,x+.044*w,y-h-.05,y+h+.05,d)
        m.panel("Navy",e,x-.019*w,x+.019*w,y-h,y+h,d+.07)
    for j in (-1,0,1):
        m.panel("Navy",e,t-.24*w,t+.24*w,y+w*(.1*j-.022),y+w*(.1*j+.022),d+.14)


def tower(m, a, x, z, h, low):
    gate = rect(x-17.5,x+17.5,z-13,z)
    shaft = rect(x-17.42,x+17.42,z-(53 if a else 48),z-13)
    m.collider(gate,low,h)
    m.collider(shaft,33,h-(16 if a else 15))
    # Dark reveal and narrow limestone rim. Only the sides carry lettering.
    cap = h-(16 if a else 15)          # hollow crown box, shoulder at Y 186 / 132: drone-14/16, sw-east-20, the 2024 aerial
    crest = rect(x-17.5,x+17.5,z-(45 if a else 40),z)
    road = nearest(edges(gate),x,z)
    for e in edges(crest):
        if e.n[1] < .9: m.panel("Stone",e,0,e.L,cap,h)
    m.flat("Stone",rect(x-17.5,x+17.5,z-(45 if a else 40),z-1.1),cap,False)
    gate_face(m,road,a,h,low)
    for f in edges(gate):
        if abs(f.n[0])<.9: continue
        m.windows(f,"Stone","Gate",cells(bays(f.L,1.79,1.18,11.82),.31),[(1.85,cap)],
                  d=0,depth=.38,y0=low,y1=cap)
        for i in range(1,46 if a else 34):
            y=1.85+i*(cap-1.85)/(46 if a else 34)
            m.panel("Dark",f,1.3,11.7,y,y+.09,-.3)
    for f in edges(crest):
        if abs(f.n[0])>.9 and a:
            m.sign(f,f.L/2-2.7,h-6.6,.2,23,4.6,"HALKBANK",NAVY)
            halk_logo(m,f,f.L/2+12,h-6.6,.21,5.4)
        elif a and f.n[1]<-.9:
            m.sign(f,f.L/2,h-6.6,.2,19,4.2,"HALKBANK",NAVY)
    # Office stack. Two ordinary storeys in each giant bay, three in the middle.
    count = 4 if a else 3
    start = 44.5 if a else 42
    gap = 7.65 if a else 6.65
    rise = (cap-start-(count-1)*gap)/count
    m.prism("Dark",offset(shaft,-1.75),32.7,cap,top=False)
    for i in range(count):
        y = start+i*(rise+gap)
        bottom = 33.3 if not i else y-gap
        for f in edges(offset(shaft,-1.75)):
            if f.n[1]>.9: continue
            for t in bays(f.L,1.42,.25,f.L-.25):
                m.fin("Stone",f,t,.335,bottom,y,0,.78)
            m.panel("Grid",f,0,f.L,(bottom+y)/2,(bottom+y)/2+.18,.16)

        for f in edges(shaft):
            if f.n[1]>.9: continue
            m.panel("Office",f,0,f.L,y,y+rise)
            nx = 7 if abs(f.n[1])>.9 else (8 if a else 7)
            for t in bays(f.L,f.L/(nx*3))[1:-1]:
                m.panel("Dark",f,t-.04,t+.04,y,y+rise,.09)
            bounds = [y,y+.289*rise,y+.711*rise,y+rise]
            for j,(b,c) in enumerate(zip(bounds,bounds[1:])):
                for v in bays(c-b,(c-b)/(6 if j==1 else 4))[1:-1]:
                    m.panel("Dark",f,0,f.L,b+v-.047,b+v+.047,.18)
                for t in bays(f.L,f.L/nx)[1:-1]:
                    m.fin("Grid",f,t,1.05,b+.5,c-.5,0,.62)
                    m.panel("Jamb",f,t-.425,t-.345,b+.5,c-.5,.69)
        for yb in bounds:
            m.prism("Grid",offset(shaft,.75),yb-.56,yb+.56,bottom=True)
    # Outer end stays continuous behind the setbacks.
    m.panel("Dark",nearest(edges(gate),x,z-13).shifted(-.075),0,35,low,cap)
    
    tower_roof(m,a,x,z,h,cap,crest,shaft)


def gate_face(m,e,a,h,low):
    frame = 2.4 if a else 2.25
    y0 = 1.35 if a else 1.8
    top = h-3.8
    depth = 1.0
    m.windows(e,"Stone","Dark",[(frame,e.L-frame)],[(y0,h-2.05)],0,depth,
              y0=y0,y1=h)
    # 8 strips and 7 profiled bronze piers. No limestone across the mechanical floors.
    pier = 1.19
    pitch = (e.L-2*frame+pier)/8
    floors = 45 if a else 33
    lines = [y0+i*(top-y0)/floors for i in range(floors+1)]
    for i in range(8):
        l=frame+i*pitch
        r=l+pitch-pier
        m.panel("Gate",e,l,r,y0,top,-.88)
        if i:
            m.rib("Grid",e,l-pier,l,y0,h-2.12,-1,-.28,"flr")
            m.panel("Jamb",e,l-.65,l-.555,y0,h-2.12,-.21)
        for j,(b,c) in enumerate(zip(lines,lines[1:])):
            mech = a and j in (16,17,25,26)
            if mech: m.panel("Blue",e,l,r,b,c,-.81)
            for frac in ((0,.25,.5,.75) if mech else (0,.63)):
                y = b+(c-b)*frac
                m.panel("Dark",e,l,r,y,y+.087,-.73)
        for t in bays(r-l,(r-l)/(3 if a else 2))[1:-1]:
            m.fin("Dark",e,l+t,.078,y0,top,-.88,-.64)
    for t in (0,e.L-frame):
        for i in range(1,int((h-y0)/1.35)):
            y = y0+1.35*i
            m.panel("Reveal",e,t,t+frame,y,y+.031,.075)
    vestibule(m,e,a,low)


def fans(m,x,z,y,n,w=3.1,axis=0,h=2.3):
    # Cooler block with n round fans on top.
    L=n*w/2
    m.block("Light",x-(w/2 if axis else L),x+(w/2 if axis else L),y,y+h,z-(L if axis else w/2),z+(L if axis else w/2))
    for i in range(n):
        o=(i+.5)*w-L
        c=(x,z+o) if axis else (x+o,z)
        m.lathe("Dark",*c,[(w*.4,y+h),(w*.4,y+h+.28),(.01,y+h+.28)],12)


def crane(m,x,z,y,yaw,reach=15,h=4.6):
    # Facade-cleaning crane: carriage, mast, jib with cradle head and counterweight.
    dx,dz=cos(yaw),sin(yaw)
    m.block("Dark",x-1.3,x+1.3,y,y+1.1,z-1.3,z+1.3)
    m.beam("Dark",(x,y+1,z),(x,y+h,z),.8)
    m.beam("Grid",(x-dx*5,y+h+.2,z-dz*5),(x+dx*reach,y+h+.7,z+dz*reach),.55,.7)
    m.beam("Dark",(x-dx*6.6,y+h+.1,z-dz*6.6),(x-dx*4,y+h+.1,z-dz*4),1.5,1.4)
    m.beam("Dark",(x+dx*reach-dz*2,y+h+.4,z+dz*reach+dx*2),(x+dx*reach+dz*2,y+h+.4,z+dz*reach-dx*2),.4,.6)


def tower_roof(m,a,x,z,h,cap,crest,shaft):
    # drone-14/15/16: open well behind a broad pale coping, plant trenches along both long sides.
    well=offset(crest,-1.7)
    m.flat("Stone",crest,h,holes=[well])
    m.wall("Reveal",well,h-8.5,h,inward=True)
    m.flat("Roof",well,h-8.5)
    m.collider(crest,cap,h-8.5)
    for e in edges(crest):
        m.collider([e.plan(0,0),e.plan(e.L,0),e.plan(e.L,-1.7),e.plan(0,-1.7)],h-8.5,h)
    z0,z1=min(v for u,v in well),max(v for u,v in well)
    y=h-8.5
    for sx in (-1,1):
        m.block("Grid",x+sx*12.2-2.4,x+sx*12.2+2.4,y,y+.5,z0+3,z1-3)
        n=4 if a else 3
        for i in range(n):
            fans(m,x+sx*12.2,z0+7+i*(z1-z0-14)/(n-1),y+.5,2,3.2,1,2.1)
    m.block("Light",x-4.6,x+3.4,y,y+3.3,z0+7,z0+17)
    m.block("Roof",x-3.8,x+2.6,y+3.3,y+3.7,z0+7.8,z0+16.2)
    m.block("Light",x-1,x+.3,y,y+1.2,z0+17,z1-5)
    for t in (-6.6,6.6): m.block("Dark",x+t-.09,x+t+.09,y,y+.16,z0+2,z1-2)
    crane(m,x+(5 if a else 4.8),z1-10,y,-2.0 if a else 1.2,13,7)
    # Glass shoulder toward the spine.
    sz=min(v for u,v in shaft)
    edge=rect(x-17.42,x+17.42,sz,min(v for u,v in crest))
    cap+=.6
    m.flat("Roof",edge,cap+.05)
    for e in edges(edge):
        if e.n[1]<.9: m.rib("Grid",e,0,e.L,cap+.05,cap+1.05,-.35,.42,"fktb")
    for i in range(3): m.block("Light",x-9+i*7,x-6+i*7,cap+.05,cap+1.3,sz+1.6,sz+3.4)


def doors(m,e,t,y,d,w,h):
    m.rib("Grid",e,t-w/2-.13,t+w/2+.13,y,y+h+.14,d-.12,d,"flrt")
    m.windows(e,"Light","Shop",[(t-w/2+.09,t+w/2-.09)],[(y+.06,y+h-.12)],d+.13,.085,
              t-w/2,t+w/2,y,y+h,bars=("Light",.082,.064,[.5],[]))
    for a in (-.147,.147):
        m.fin("Jamb",e,t+a,.055,y+.7,y+1.64,d+.11,d+.21,"tb")


def vestibule(m,e,a,low):
    y = 1.35 if a else 1.8
    m.windows(e,"Stone",None,[(2.12,32.88)],[(low,-1.04)],0,1.54,y0=low,y1=y)
    curtain(m,e,"Shop","Pylon",2.12,32.88,low,-1.04,-1.54,1.53,2.9,.12,.14)
    for t in (5.1,9,13.3,21.7,26,29.9):
        doors(m,e,t,-6.92,-1.36,2.91,3.37)
    if not a: return
    for t in bays(29,1.82)[1:-1]:
        m.extrude("Grid",e,3+t,[(-.18,-1.14),(5.65,1.28),(5.65,1.45),(-.18,-.42)],.117)
    for d in (-.1,1.79,3.68,5.57):
        y=.334*d-.35
        m.rib("Pylon",e,3,32,y-.12,y,d-.06,d+.06,"flrtbk")
    p=[e.at(t,.334*d-.28,d) for t,d in ((3,0),(32,0),(32,5.73),(3,5.73))]
    m.quad("Clear",*p)
    m.quad("Clear",*p[::-1])
    for t in (15.12,19.88):
        m.fin("Light",e,t,.17,low,.05,3.31,3.56,"kt")
    m.rib("Light",e,15,20,-.06,.12,3.3,3.57,"flrtbk")
    for i in range(13):
        t=17.5+(i-6)*.287
        b=abs(6-i)
        m.fin("Jamb",e,t,.115,-4.2-.33*b,-2.45+.32*b,3.35,3.5,"tbk")
        if b<5:
            for s in (-1,1):
                v=-3.3+s*(.15+.29*b)
                m.rib("Jamb",e,t-.25,t+.25,v-.062,v+.062,3.48,3.61,"flrtbk")


def order(m,e,n,attic=False):
    # Three-light openings with dark, splayed inner liners.
    p = e.L/n
    m.panel("Office",e,0,e.L,11,33,-.76)
    for i in range(n):
        t = (i+.5)*p
        l,r = t-p/2+.52,t+p/2-.52
        m.panel("Grid",e,l,r,11,12,-.6)
        m.panel("Jamb",e,l,r,31.88,33,-.45)
        for v in (l+(r-l)/3,r-(r-l)/3):
            m.fin("Dark",e,v,.078,11.95,32,-.76,-.62)
        for j in range(1,9):
            y=12+j*2.21
            m.rib("Dark",e,l,r,y-.044,y+.044,-.76,-.66,"ftb")
        for s in (-1,1):
            t1=t+s*p/2
            x1,x2=t1-s*.35,t1-s*.71
            a,b,c,d=e.at(x1,11,.37),e.at(x1,33,.37),e.at(x2,33,-.76),e.at(x2,11,-.76)
            m.quad("Jamb",*([a,b,c,d] if s==-1 else [d,c,b,a]))
    for t in [p*i for i in range(n+1)]:
        m.panel("Reveal",e,t-.35,t+.35,11,33,.37)
        for j in range(1,12):
            y=11+j*1.83
            m.panel("Jamb",e,t-.35,t+.35,y,y+.024,.42)
    m.rib("Reveal",e,0,e.L,11,11.58,-.77,.44,"ftb")
    m.rib("Reveal",e,0,e.L,32.02,32.9,-.77,.42,"ftb")
    if attic:
        m.windows(e,"Reveal","Office",cells([i*p for i in range(n+1)],1.12),[(33.77,36.07)],
                  .37,.87,y0=33,y1=36.9,bars=("Dark",.074,.12,[.5],[]))


def street_end(m,e):
    # A canted end wall behind intersecting metal fins.
    h0,h1=11,36.65
    def pt(t,y,d=0):
        return e.at(t,y,(y-h0)*.13+d)
    for i in range(15):
        l,r=e.L*i/15,e.L*(i+1)/15
        m.quad("Link" if i%4 else "Office",pt(l,h0),pt(l,h1),pt(r,h1),pt(r,h0))
        m.beam("Dark",pt(l,h0,.08),pt(l,h1,.08),.1,caps=False)
    for y in np.linspace(11.35,36.3,12):
        m.beam("Dark",pt(0,y,.17),pt(e.L,y,.17),.09,caps=False)
    for j in range(7):
        for s in (-1,1):
            d=.42 if s<0 else .84
            m.beam("Grid",pt((j+(s<0))*e.L/7,h0,d),pt((j+(s>0))*e.L/7,h1,d),.38,.39)
    for t in (0,e.L):
        m.extrude("Reveal",e,t,[(-.82,11),(1.23,11),(4.6,36.88),(-.82,36.88)],.8)
    m.rib("Stone",e,-.43,e.L+.43,36.45,37.18,-.81,4.69)


def arcade(m,e,shop="",n=None):
    n = n or max(1,round((e.L-2.7)/8.2))
    a,b=1.43,e.L-1.43
    B=[a+(b-a)*i/n for i in range(n+1)]
    for j,t in enumerate(B):
        col=rect(-.74,.74,-.74,.74)
        r=[e.plan(t+u,v-1.59) for u,v in col]
        m.prism("Honey",r,-.35,9.12,top=False)
        m.collider(r,0,9.1)
        for f in edges(r):
            for i in range(1,15):
                m.panel("Jamb",f,0,f.L,.606*i,.606*i+.016,.038)
            m.rib("Reveal",f,0,f.L,-.07,.18,0,.055,"ft")
        if shop=="CLASSICO":
            m.sign(e,t,1.88,-.76,1.24,.28,shop,(54,45,39))
    for i,(l,r) in enumerate(zip(B,B[1:])):
        c=(l+r)/2
        m.rib("Fascia",e,l,r,3.63,4.9,-3.25,-2.29)
        m.rib("Pylon",e,l,r,4.9,6.02,-3.25,-2.21)
        if shop or i%3==0:
            doors(m,e,c,.005,-2.94,2.34,3.38)
        if shop and (shop!="HALKBANK" or i==0):
            m.sign(e,c,4.26,-2.18,min(r-l-1.87,4.45),.71,shop,(251,229,192),glow=True)
        for off in (-1,1):
            spot=c+off*(r-l)*.247
            m.rib("Lit",e,spot-.07,spot+.07,9,9.04,-.49,-.35,"b")
            m.rib("Pylon",e,spot-.18,spot+.18,10.22,10.45,1.09,1.41)
            m.panel("Light",e,spot-.13,spot+.13,10.26,10.41,1.46)


def beymen(m,e):
    for i in range(4):
        l,r = e.L*i/4,e.L*(i+1)/4
        c=(l+r)/2
        m.rib("Stone",e,l,r,0,9.08,-3.2,-.88,"flr")
        m.rib("Shop",e,l+.46,r-.46,0,8.34,-.91,-.8)
        for t in bays(r-l-.99,.17)[1:-1]:
            m.fin("Grid",e,l+.49+t,.076,3.75,8.27,-.8,-.53,"tb")
        # Rounded haunches with a deep bronze liner.
        for s in (-1,1):
            u = c+s*((r-l)/2-1.34)
            path=[(u+s*.9*cos(k*pi/16),7.45+.9*sin(k*pi/16)) for k in range(9)]
            for p,q in zip(path,path[1:]):
                v=[e.at(x,y,-.34) for x,y in (p,q,(u+s*.9,8.35))]
                m.tri("Stone",*(v if s>0 else v[::-1]))
                m.beam("Jamb",e.at(*p,-.37),e.at(*q,-.37),.24,.195)
            m.fin("Stone",e,c+s*((r-l)/2-.225),.44,0,8.35,-.87,-.28,"tb")
        m.rib("Stone",e,l,r,8.35,9.09,-.91,-.28)
        if i==1:
            m.rib("Tile",e,c-1.82,c+1.82,0,4.72,-.8,-.13)
            doors(m,e,c,0,-.055,2.03,2.58)
            path=[e.at(c+1.03*cos(k*pi/16),2.52+1.03*sin(k*pi/16),.07) for k in range(17)]
            for p,q in zip(path,path[1:]):
                m.tri("Shop",e.at(c,2.52,.07),q,p)
                m.beam("Jamb",p,q,.09,.11)
            m.sign(e,c,4.12,.05,3.05,.54,"BEYMEN",(182,141,75))
        else:
            for t in bays(r-l-.93,1.18)[1:-1]:
                m.fin("Grid",e,l+.46+t,.08,0,3.76,-.8,-.58)
            if i==2: m.sign(e,c,5.19,-.28,4.57,.85,"BEYMEN",(225,211,180))
    m.collider([e.plan(t,d) for t,d in ((0,-.5),(e.L,-.5),(e.L,-3.3),(0,-3.3))],0,9.08)


def podium(m,a,main,wing,link,low,tx):
    for r,iswing in ((main,False),(wing,True)):
        E=edges(r)
        glass=offset(r,-3.2)
        inner=nearest(E,110 if iswing else 69,0)
        rear=nearest(E,110 if iswing else 69,120)
        west=nearest(E,10 if not iswing else 88,60 if iswing else 86)
        for e in edges(glass):
            curtain(m,e,"Shop","Grid",0,e.L,low,9.1,0,1.29,2.72,.088,.115)
        m.collider(glass,low,9.1)
        m.collider(r,9.1,33.88)
        # Cornices of the main block die into the tower's flank instead of poking past it.
        k=r
        if not iswing:
            u0,v0,v1=min(u for u,v in r),min(v for u,v in r),max(v for u,v in r)
            k=ccw([(u0,v0),(86.5,v0),(86.5,v0+1.6),(tx+16.2,v0+1.6),(tx+16.2,v1),(u0,v1)])
        m.flat("Dark",offset(k,1.19),9.08,False)
        m.moulding("Stone",k,[(1.19,9.08),(1.19,9.64),(.97,9.64)])
        m.moulding("Fascia",k,[(.97,9.64),(1.11,9.74),(1.11,10.88),(.7,11.03),(-.77,11.03)])
        m.wall("Dark",offset(r,-.84),10.98,33)
        for f in E:
            if iswing and f is inner:
                street_end(m,f)
                if a: arcade(m,f,"CLASSICO",3)
                else: beymen(m,f)
                continue
            if iswing and f is west:
                # The nine-bay attic belongs only to the projecting spine wing.
                short=Edge(f.plan(f.L-39),f.q)
                order(m,short,9,True)
                order(m,Edge(f.p,short.p),11)
                arcade(m,short,"CLASSICO" if a else "",5)
                continue
            if not iswing and f.n[0]>.9: continue
            if not iswing and f is rear:
                partial=Edge((52.4,f.p[1]),f.q)
                order(m,partial,7 if a else 2)
                arcade(m,partial)
                continue
            n=6 if iswing and f is rear else round(f.L/4.1)
            if not iswing and f is west: n=8
            if a and f is inner and not iswing: n=15      # counted in the 1:46 frame
            order(m,f,n)
            arcade(m,f,"HALKBANK" if a and f is inner else "")
        m.moulding("Stone",k,[(-.85,32.97),(.72,32.97),(.72,33.8),(-.05,33.8),(-.05,33.73)])
        m.flat("Tile",r,33.73)
        if iswing:
            attic=rect(100.5,124,inner.p[1],inner.p[1]+39)
            for f in edges(attic):
                if f.n[0]>.9 or f.n[1]>.9:
                    m.windows(f,"Reveal","Office",cells(bays(f.L,4.25),1.2),[(34.1,36.12)],.38,.75,y0=33.8,y1=36.95)
            m.flat("Tile",attic,36.95)
            m.moulding("Stone",attic,[(-.6,36.77),(.59,36.77),(.59,37.28),(-.36,37.28),(-.36,36.95)])
            m.collider(attic,33.8,37)
        elif a:
            # Stone-framed two-bay oriel from the 1:46 walk.
            f=inner
            l,r=3*f.L/15-.05,5*f.L/15+.05
            m.rib("Reveal",f,l,r,18.3,38.4,-.79,2.13,"lrtb")
            m.windows(f,"Reveal","Link",[(l+.55,r-.55)],[(18.9,37.8)],2.13,.49,l,r,18.3,38.4,
                      bars=("Grid",.087,.11,[i/6 for i in range(1,6)],[i/10 for i in range(1,10)]))
            m.rib("Dark",f,l,r,33.8,38.4,-.79,2.13,"k")
            for y in (22.7,26.5,30.3,34):
                m.panel("Fascia",f,l+.55,r-.55,y,y+.51,1.84)
    # Glazed atrium and the three tall lights beside the gate.
    for f in edges(link):
        curtain(m,f,"Link","Dark",0,f.L,low,32.7,0,1.53,2.23,.09,.11)
        m.rib("Pylon",f,0,f.L,32.16,32.86,0,.36)
    m.collider(link,low,32.78)
    m.flat("Link",link,32.86)
    if a:
        cheek=rect(52.54,87.46,107.53,113.09)
        for f in edges(cheek):
            if abs(f.n[0])>.9: order(m,f,3)
        m.prism("Honey",cheek,low,10.98)
        m.flat("Stone",cheek,33)
        m.collider(cheek,low,33)
    podium_roof(m,a,main,wing,link)


def podium_roof(m,a,main,wing,link):
    y=33.8
    # Atrium roof: flat blue glass under white ribs, 2.9 m apart (satellite-05/07).
    x0,x1=min(u for u,v in link),max(u for u,v in link)
    z0,z1=min(v for u,v in link),max(v for u,v in link)
    top=Edge((x0,z1),(x0,z0))
    for t in bays(z1-z0,2.9):
        m.block("White",x0,x1,32.86,33.25,z0+t-.11,z0+t+.11)
    for u in bays(x1-x0,2.1)[1:-1]:
        m.block("Dark",x0+u-.04,x0+u+.04,32.86,32.95,z0,z1)
    wx0,wx1=min(u for u,v in wing),max(u for u,v in wing)
    street=min(v for u,v in wing)
    mx=min(u for u,v in main)
    if a:
        # Spine wing: gravel path winding between lawns, dark louvred plant toward the road.
        path=spline([(103.5,street+3),(118,street+9),(107,street+18),(118,street+27),(109,street+33)],7)
        y1=36.95
        ribbon(m,"Fascia",path,.6,y1+.42)
        m.block("White",wx0+5,wx0+13,y1,y1+2.2,street+35.6,street+38.6)
        plant(m,104,119.5,52,60+28.5,y,8.2)
        m.block("Light",119.9,122.6,y,y+1.6,62,84)
        for v in (93,99): fans(m,112,v,y,3,3)
        # Garden strip in front of the tower, white penthouse at the corner.
        m.block("White",32.5,44.5,y,y+4.9,79.5,91)
        for e in edges(rect(32.5,44.5,79.5,91)):
            for t in bays(e.L,2.6)[1:-1]: m.panel("Reveal",e,t-.02,t+.02,y+.1,y+4.7,.035)
            m.windows(e,"White","Shop",[(1.2,3.4)],[(y+1.6,y+3.6)],.14,.07,1,3.6,y+1.4,y+3.8)
        m.block("Stone",32.2,44.8,y+4.9,y+5.2,79.2,91.3)
        m.flat("Green",rect(42,83,66.7,74),y+.12)
        wave=[(u,70.3+1.9*sin((u-28)/4.4)) for u in np.linspace(42.1,82.9,30)]
        ribbon(m,"White",wave,.55,y+.42)
        ribbon(m,"Stone",[(u,v+1.5) for u,v in wave],2.4,y+.2)
        m.collider(rect(32.5,44.5,79.5,91),y,y+5)
    else:
        plant(m,101.6,114,75,90,y,5.4,"Stone")
        for i in range(3): fans(m,115.4,50+i*5.8,36.95,1,5.4,0,2)
        for i in range(4): m.block("Light",105+i*2.4,106.8+i*2.4,y,y+1.7,94,98.6)
        m.block("Light",116.4,118.4,y+.5,y+1.9,67,104)
        for v in range(68,104,6): m.block("Dark",116.2,118.6,y,y+.5,v,v+.3)
        m.flat("Reveal",rect(103,112,street+4,street+17),37.05)
        m.block("Light",105,110.5,36.95,39,street+20,street+25)
        m.block("Light",46.5,50.5,y,y+2,70,78)
        fans(m,48.4,88,y,3,3,1)


def ribbon(m,key,path,w,y):
    P=[]
    for i,p in enumerate(path):
        q,r=path[max(i-1,0)],path[min(i+1,len(path)-1)]
        L=hypot(r[0]-q[0],r[1]-q[1]); nx,nz=-(r[1]-q[1])/L*w/2,(r[0]-q[0])/L*w/2
        P.append(((p[0]+nx,p[1]+nz),(p[0]-nx,p[1]-nz)))
    for (a,b),(c,d) in zip(P,P[1:]):
        for t in ((a,b,c),(c,b,d)):
            m.poly(key,[(u,y,v) for u,v in t],True)
        for u,v in ((a,c),(d,b)):
            m.quad(key,*((u[0],y-.4,u[1]),(v[0],y-.4,v[1]),(v[0],y,v[1]),(u[0],y,u[1])))


def plant(m,x0,x1,z0,z1,y,h,key="Pylon"):
    # Louvred roof plant box with an open grille lid.
    r=rect(x0,x1,z0,z1)
    m.wall("Dark",r,y,y+h-.6)
    for e in edges(r):
        for v in bays(h-1.2,.52):
            m.rib("Grid" if key=="Pylon" else key,e,0,e.L,y+.4+v,y+.62+v,0,.13,"ft")
        for t in bays(e.L,4): m.fin(key,e,min(max(t,.15),e.L-.15),.3,y,y+h,0,.24,"t")
        m.rib(key,e,0,e.L,y+h-.65,y+h,-.3,.24,"fktb")
    m.flat("Dark",r,y+h-.62)
    for i in range(int((x1-x0)/4.6)):
        for j in range(int((z1-z0)/6.5)):
            c=(x0+(i+.5)*(x1-x0)/int((x1-x0)/4.6),z0+(j+.5)*(z1-z0)/int((z1-z0)/6.5))
            m.lathe("Light",*c,[(1.5,y+h-.6),(1.5,y+h-.1),(1.25,y+h-.1),(.01,y+h-.35)],12)
    m.collider(r,y,y+h)


# ---- toward the ring road -----------------------------------------------------------------------------------------
def south_face(x0,x1,z): return Edge((x1,z),(x0,z))


def ashlar(m,e,t0,t1,y0,y1,d=0,course=.61,run=1.9,verticals=True):
    """Fine joints of coursed limestone: rows in running bond."""
    n=max(1,round((y1-y0)/course)); h=(y1-y0)/n
    for i in range(n):
        y=y0+i*h
        if i: m.panel("Joint",e,t0,t1,y-.013,y+.013,d+.035)
        if not verticals: continue
        t=t0+run*(.35+.31*(i*2%3))
        while t<t1-.3:
            m.panel("Joint",e,t-.011,t+.011,y,y+h,d+.035); t+=run*(.86+.23*((i*5+int(t*3))%3)/2)


def louvres(m,e,t0,t1,y0,y1,d,step=.24,post=None):
    m.panel("Dark",e,t0,t1,y0,y1,d)
    n=max(1,round((y1-y0)/step)); h=(y1-y0)/n
    for i in range(n):
        y=y0+i*h
        m.quad("Pylon",e.at(t0,y+.03,d+.16),e.at(t0,y+h*.82,d+.05),e.at(t1,y+h*.82,d+.05),e.at(t1,y+.03,d+.16))
    if post: m.fin("Pylon",e,t0+(t1-t0)*post,.42,y0,y1,d,d+.42)


def rail(m,path,y,h=1.08):
    """Frameless glass balustrade along an open plan polyline."""
    for p,q in zip(path,path[1:]):
        L=hypot(q[0]-p[0],q[1]-p[1])
        a,b,c,d=(p[0],y,p[1]),(p[0],y+h,p[1]),(q[0],y+h,q[1]),(q[0],y,q[1])
        m.quad("Clear",a,b,c,d); m.quad("Clear",d,c,b,a)
        m.beam("Light",(p[0],y+h,p[1]),(q[0],y+h,q[1]),.05,.04,False)
        n=max(1,round(L/1.9))
        for i in range(n+1):
            u,v=p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n
            m.beam("Light",(u,y-.02,v),(u,y+.16,v),.09,caps=False)


def terrace(m,x0,x1,top,low):
    """Stone parapet with hedge and balustrade behind the street wall."""
    m.flat("Honey",rect(x0,x1,147.75,149),top)
    m.block("Green",x0+.05,x1-.05,top-.3,top+.42,146.47,147.75)
    m.wall("Honey",[(x0,146.4),(x1,146.4)],0,top,closed=False)
    rail(m,[(x0,148.4),(x1,148.4)],top)


STREET=(9.7,134.5)


def south(m, low):
    top=2.35; z=149; head=-1.5
    X0,X1=STREET
    e=south_face(X0,X1,z)
    T=lambda x: X1-x
    def opening(a,b,h,depth): # one stone reveal
        m.windows(e,"Honey",None,[(T(b),T(a))],[(low,h)],0,depth,T(b),T(a),low,h,sill=False)
    # Upper band of the wall, uninterrupted except at the forecourt.
    west,east=(63.4,75.4)
    m.panel("Honey",e,T(55.4),T(X0),head,top)
    ashlar(m,e,T(55.4),T(X0),head,top)
    m.panel("Honey",e,0,T(83.4),head,top)
    ashlar(m,e,0,T(83.4),head,top)
    solids=[(X0,10.6),(17.5,22.3),(26.8,29.3),(33.3,34.7),(38.7,40.3)]
    solids+=[(83.4,89),(101,102.2),(106.4,107.9),(112.2,113.7),(118,119.6),(124,125.3),(130,130.7),(133.6,X1)]
    for a,b in solids:
        m.panel("Honey",e,T(b),T(a),low,head)
        ashlar(m,e,T(b),T(a),-6.95,head,run=1.35)
    for a,b in ((22.3,26.8),(29.3,33.3),(34.7,38.7),(102.2,106.4),(107.9,112.2),(113.7,118),(119.6,124),(125.3,130),(130.7,133.6)):
        opening(a,b,head,.62)
        louvres(m,e,T(b),T(a),low+.9,head,-.6,.25,.62 if b-a>3.5 else None)
        m.panel("Pylon",e,T(b),T(a),low,low+.92,-.55)
    for a,b in ((29.5,30.8),(31.9,33.1),(34.8,36.2),(130.9,132.2)): # plain steel doors in the louvres
        m.rib("Pylon",e,T(b),T(a),low,-4.6,-.6,-.3,"flrt")
        m.fin("Light",e,T(b)+.2,.05,-5.95,-5.75,-.3,-.22,"tb")
    # Garage mouth, 4 m deep.
    g0,g1=10.6,17.5
    opening(g0,g1,-1.4,1)
    r=rect(g0,g1,z-9,z-1)
    m.wall("Dark",[(g0,z-1),(g0,z-9),(g1,z-9),(g1,z-1)],low,-1.4,closed=False)
    m.flat("Dark",r,-1.4,False)
    for i in range(5): m.rib("Lit",e,T(g1-1),T(g0+1),-1.5,-1.42,-2.2-i*1.5,-2.1-i*1.5,"fkb")
    # Bank entrance: a wedge-shaped porch, doors at its narrow west end, slanting stone wall.
    for a,b,k in ((40.3,55.4,46.6),(89,101,95.6)):
        ring=[(a,z),(a,z-4.6),(k,z-4.6),(b,z)]
        m.wall("Honey",[ring[1],ring[0]],low,head,closed=False)
        m.wall("Honey",[ring[0],ring[1]],low,head,closed=False)
        m.wall("Honey",[ring[3],ring[2]],low,head,closed=False)
        slant=Edge(ring[3],ring[2]) 
        ashlar(m,slant,0,slant.L,-6.95,head,run=1.6)
        m.poly("Honey",[(u,head,v) for u,v in ring],False)
        d=south_face(a,k,z-4.6)
        curtain(m,d,"Shop","Pylon",0,d.L,low,head,0,1.35,2.6,.1,.14)
        for t in (d.L*.3,d.L*.7): doors(m,d,t,-6.92,.12,2,2.9)
        m.rib("Lit",d,.5,d.L-.5,head-.08,head-.01,1.2,1.3,"fkb")
    halk_logo(m,e,T(41.8),.2,.1,2.35,True)
    m.sign(e,T(49.7),.2,.28,11.6,2.05,"HALKBANK",(27,63,132))
    m.rib("White",e,T(100.3),T(89.8),-1.05,2.42,0,.4,"flrtb")
    m.sign(e,T(96.6),1.25,.46,7,.9,"BANKACILIK DÜZENLEME VE",(30,48,128))
    m.sign(e,T(96.6),.05,.46,7,.9,"DENETLEME KURUMU",(30,48,128))
    q=T(91.6)
    for p1,p2 in (((q-1.2,-.62),(q-1.2,1.98)),((q+1.2,-.62),(q+1.2,1.98)),((q-1.2,1.98),(q+1.2,1.98)),((q-1.2,-.62),(q+1.2,-.62))):
        strap(m,"Navy",e,p1,p2,.1,.45)
    for j in range(4):
        P=[(q-1.05+2.1*i/8,.55+.36*j+.16*sin(i/8*tau)) for i in range(9)]
        for p1,p2 in zip(P,P[1:]): strap(m,"Navy",e,p1,p2,.15,.46)
    m.sign(e,q,-.13,.46,1.9,.7,"BDDK",(30,48,128))
    # Tops, returns and the terrace edge.
    terrace(m,X0,55.4,top,low); terrace(m,83.4,X1,top,low)
    side=Edge((X1,107.9),(X1,z))
    m.panel("Roof",side,0,side.L-2.4,low,top); m.panel("Honey",side,side.L-2.4,side.L,low,top)      # grey render and ivy along the lane
    ashlar(m,side,side.L-2.4,side.L,-6.95,top,run=1.2)
    m.panel("Green",side,.4,side.L-2.8,low,-.7,.12); m.rib("Pylon",side,.4,side.L-2.8,-.7,-.55,0,.2)
    for t in bays(side.L-3.2,3.1): m.fin("Pylon",side,.4+t,.12,low,-.6,0,.2)
    m.flat("Honey",rect(X1-.9,X1,107.9,147.75),top)
    m.wall("Honey",[(X1-.9,147.7),(X1-.9,107.9)],0,top,closed=False)
    rail(m,[(X1-.45,107.9),(X1-.45,148.4)],top)
    m.collider(rect(18,40,147,z),low,top+1); m.collider(rect(40,55.4,144.4,145),low,-1.5)
    m.collider(rect(40,55.4,146.4,z),-1.5,top+1); m.collider(rect(83.4,89,147,z),low,top+1); m.collider(rect(89,101,146.4,z),-1.5,top+1)
    m.collider(rect(101,X1,147,z),low,top+1); m.collider(rect(X1-.9,X1,107.9,z),low,top+1)
    wedges(m,low,top,west,east)
    portal(m,low)
    garden(m)


def wedges(m,low,top,west,east):
    """Leaning stone wedges either side of the forecourt mouth, louvres and raked glass below."""
    z0,z1=138.2,149
    for s,mouth,back in ((-1,west,55.4),(1,east,83.4)):
        X=lambda y: mouth+s*(1.1*(top-min(max(y,-1.5),top))/(top+1.5)+(1.9*(-1.5-y)/5.4 if y<-1.5 else 0))
        def q(key,p):    # p listed for the west side, mirrored windings for the east
            m.quad(key,*(p if s<0 else p[::-1]))
        def front(key,a,b,d=0,l=None,r=None):
            l0,l1=(back,back) if l is None else (X(a)+s*l,X(b)+s*l)
            r0,r1=X(a)+(s*r if r else 0),X(b)+(s*r if r else 0)
            q(key,[(l0,a,z1+d),(r0,a,z1+d),(r1,b,z1+d),(l1,b,z1+d)])
        def inner(key,a,b,d=0,u=z1,v=z0):
            q(key,[(X(a)-s*d,a,u),(X(a)-s*d,a,v),(X(b)-s*d,b,v),(X(b)-s*d,b,u)])
        front("Honey",-1.5,top); inner("Honey",-1.5,top)
        n=6
        for i in range(1,n):
            y=-1.5+(top+1.5)*i/n
            front("Joint",y-.013,y+.013,.035); inner("Joint",y-.013,y+.013,.035)
        for i in range(n):
            a,b=-1.5+(top+1.5)*i/n,-1.5+(top+1.5)*(i+1)/n
            for v in np.arange(z1-1-.9*(i%2),z0,-2): inner("Joint",a,b,.035,v+.011,v-.011)
            for w in np.arange(1+.8*(i%2),abs(X(top)-back)-.3,1.9): front("Joint",a,b,.035,w+.011,w-.011)
        # Soffit where the stone overhangs the metal storey, then louvres and glazing 0.45 m back.
        for a,b,key in ((-3.35,-1.5,"Dark"),(low,-3.35,"Shop")):
            q(key,[(back,a,z1-.45),(X(a)+s*.45,a,z1-.45),(X(b)+s*.45,b,z1-.45),(back,b,z1-.45)])
            inner(key,a,b,-.45,z1-.45,z0)
        q("Reveal",[(back,-1.5,z1-.45),(X(-1.5)+s*.45,-1.5,z1-.45),(X(-1.5),-1.5,z1),(back,-1.5,z1)])
        q("Reveal",[(X(-1.5)+s*.45,-1.5,z1-.45),(X(-1.5)+s*.45,-1.5,z0),(X(-1.5),-1.5,z0),(X(-1.5),-1.5,z1)])
        for i in range(8):
            y=-3.3+i*.225
            for ya,yb,o in ((y,y+.17,.1),):
                q("Pylon",[(back,ya,z1-.3),(X(ya)+s*.3,ya,z1-.3),(X(yb)+s*.4,yb,z1-.4),(back,yb,z1-.4)])
                q("Pylon",[(X(ya)+s*.3,ya,z1-.3),(X(ya)+s*.3,ya,z0),(X(yb)+s*.4,yb,z0),(X(yb)+s*.4,yb,z1-.4)])
        for v in (z1-.38,z1-2.6,z1-4.8,z1-7,z1-9.2,z0+.2):
            m.beam("Pylon",(X(low)+s*.38,low,v),(X(-1.5)+s*.38,-1.5,v),.26 if v<z1-1 else .5,.24,False)
        for y in (-3.38,-5.1):
            m.beam("Pylon",(X(y)+s*.4,y,z1-.4),(X(y)+s*.4,y,z0),.12,.14,False)
            m.beam("Pylon",(back,y,z1-.4),(X(y)+s*.4,y,z1-.4),.12,.14,False)
        dx=X(-6)+s*1.75
        for w in (-.62,.62): m.beam("Light",(dx+w,low,z1-.36),(dx+w,-4.5,z1-.36),.09,caps=False)
        m.beam("Light",(dx-.66,-4.5,z1-.36),(dx+.66,-4.5,z1-.36),.09,caps=False)
        # Top with hedge, back wall toward the court, and the court's side wall.
        x=sorted((back,mouth))
        m.flat("Honey",rect(*x,z0,z1),top)
        g=sorted((back,mouth+s*1.3)); m.block("Green",*g,top-.2,top+.4,z0+1,z1-1.2)
        path=[(back,z1-.6),(mouth+s*.6,z1-.6),(mouth+s*.6,z0+.4)]
        rail(m,path,top)
        outer=52.3 if s<0 else 87.7
        x=sorted((outer,mouth))
        rear=Edge((x[0],z0),(x[1],z0)); m.panel("Honey",rear,0,rear.L,low,top); ashlar(m,rear,0,rear.L,-6.95,top,verticals=False)
        court=Edge((outer,126.1),(outer,z0)) if s<0 else Edge((outer,z0),(outer,126.1))
        court=court if court.n[0]*s<0 else court.flip()
        m.panel("Honey",court,0,court.L,low,1.1); ashlar(m,court,0,court.L,-6.95,1.1,verticals=False)
        rim=rect(*sorted((outer,outer+s*.6)),126.1,z0); m.prism("Honey",rim,0,1.1)
        rail(m,[(outer+s*.3,126.1),(outer+s*.3,z0)],1.1)
        m.collider(rect(*sorted((back,mouth+s*1.4)),z0,z1),low,top+.4)
        m.collider(rim,low,2.2)


def portal(m,low):
    """Six bent bronze-grey blades and the 41 m canopy they carry (sw-east-02, -03)."""
    e=south_face(49,90,149)
    T=lambda x: 90-x
    prof=[(1.1,low),(4,low),(4,10.55),(-9,10.55),(-9,0),(-7.8,0),(-7.8,8.98),(1.1,8.98)]
    for x in (56.05,57.8,59.55,79.3,81.05,82.8):
        m.extrude("Pylon",e,T(x),prof,.9)
        for y in np.arange(-5.4,10,1.55):
            m.panel("Dark",e,T(x)-.45,T(x)+.45,y,y+.03,4.04)
        for s in (-1,1):
            f=Edge(e.plan(T(x)+s*.45,4),e.plan(T(x)+s*.45,1.1)); f=f if (f.n[0]*e.u[0])*s>0 else f.flip()
            for y in np.arange(-5.4,9,1.55): m.panel("Dark",f,0,f.L,y,y+.03,.04)
        m.collider([e.plan(T(x)+u,d) for u,d in ((-.5,1.1),(.5,1.1),(.5,4),(-.5,4))],low,8.9)
    slab=rect(49,90,139.4,150.6)
    n=8; a,b=60.6,78.4; w=(b-a)/n
    holes=[ccw(rect(a+i*w+.24,a+(i+1)*w-.24,141.2,144.2)) for i in range(n)]
    m.moulding("Pylon",slab,[(-1.6,7.75),(-.12,8.35),(-.12,8.6)])
    m.moulding("Light",slab,[(-.12,8.6),(0,8.6),(0,9.2),(-.12,9.2)])
    m.moulding("Pylon",slab,[(-.12,9.2),(.16,9.2),(.16,9.78),(-.35,9.78)])
    m.flat("Pylon",offset(slab,-1.6),7.75,False,holes)
    m.flat("Roof",offset(slab,-.35),9.78,True,holes)
    for h in holes: m.wall("Light",h,7.75,9.78,inward=True)
    for u in bays(41-3.2,2.52)[1:-1]:           # panel joints in the soffit
        x=50.6+u
        m.quad("Dark",(x-.02,7.71,144.5),(x+.02,7.71,144.5),(x+.02,7.71,148.9),(x-.02,7.71,148.9))
    m.collider(slab,7.8,9.8)


def garden(m):
    """Terrace on the street wall: four beds under white wave-shaped ribs (satellite-07, drone-27, sw-east-20)."""
    x0,x1,z0,z1=93,126,121,144.6
    m.flat("Stone",rect(x0-1.2,x1+1.2,z0-1.2,z1+1.2),.16)
    m.wall("Reveal",rect(x0-1.2,x1+1.2,z0-1.2,z1+1.2),-.1,.16)
    rows=4; p=(z1-z0)/rows
    for j in range(rows):
        c=z0+(j+.5)*p
        m.prism("Green",rect(x0,x1,c-1.9,c+1.9),.1,.5)
        for o,ph,hh in ((-1.75,0,2.9),(1.75,pi*.55,2.35)):
            path=[]
            for i in range(43):
                u=i/42; f=abs(sin(u*pi*5+ph))**.75
                path.append((x0+u*(x1-x0),.35+hh*f,c+o+.55*sin(u*pi*5*.5+j)))
            for a,b in zip(path,path[1:]):
                w=.62
                P=[(a[0],a[1],a[2]-w),(a[0],a[1],a[2]+w),(b[0],b[1],b[2]+w),(b[0],b[1],b[2]-w)]
                Q=[(u,v+.2,t) for u,v,t in P]
                up=[Q[0],Q[1],Q[2],Q[3]]; dn=[P[3],P[2],P[1],P[0]]
                m.quad("White",*up); m.quad("White",*dn)
                m.quad("White",P[1],P[2],Q[2],Q[1]); m.quad("White",P[3],P[0],Q[0],Q[3])
        m.collider(rect(x0,x1,c-2.4,c+2.4),0,1.2)


# ---- toward Finans Caddesi, drawn on +Z and reflected -----------------------------------------------------------
def north(m, low):
    """Limestone garden walls and the wave canopy at Halk B's drop-off (ne-05, -09, -10; plan from the satellite mosaic)."""
    top=1.2
    a=rect(77.6,88.8,112.6,156)
    b=[(122,107),(127.6,107),(127.6,134.5),(138,134.5),(138,153.2),(122,153.2)]
    for k,ring in enumerate((a,b)):
        for e in edges(ring):
            if e.n[1]<-.9 and e.p[1]<120 and k==0: continue
            grey=k==1 and e.n[0]>.9
            if e.n[1]>.9 and k==0:
                t0=e.L-2.6      # duct outlet over a steel door, at the corner toward the tower
                m.windows(e,"Honey",None,[(t0,t0+1.5)],[(low,-1.1)],0,.45,0,e.L,low,top,sill=False)
                m.panel("Pylon",e,t0,t0+1.5,low,-4.3,-.4); m.panel("White",e,t0,t0+1.5,-4.3,-3.4,-.4); m.panel("Pylon",e,t0,t0+1.5,-3.4,-1.1,-.4)
                m.tube("Light",[e.at(t0+.75,-2.25,-.38),e.at(t0+.75,-2.25,.05)],.66,14,False)
                ring_=[e.at(t0+.75+.6*cos(i*tau/14),-2.25+.6*sin(i*tau/14),-.3) for i in range(14)]
                for p,q in zip(ring_,ring_[1:]+ring_[:1]): m.tri("Dark",e.at(t0+.75,-2.25,-.3),q,p)
                ashlar(m,e,0,t0,-6.95,top,run=2.1); ashlar(m,e,t0,e.L,-1.1,top,run=2.1)
                continue
            m.panel("Reveal" if grey else "Honey",e,0,e.L,low,top)
            if grey:
                for t in bays(e.L,6)[1:-1]: m.panel("Jamb",e,t-.02,t+.02,low,top,.035)
            elif e.n[1]>.9:     # wide panel of grey louvres
                t0,t1,y0,y1=1.5,12.9,-6.75,-.45
                ashlar(m,e,0,e.L,y1,top,run=2.1); ashlar(m,e,0,t0,-6.95,y1,verticals=False); ashlar(m,e,t1,e.L,-6.95,y1,run=1.6)
                louvres(m,e,t0,t1,y0,y1,.05,.22)
                for t in bays(t1-t0,1.9): m.fin("Pylon",e,t0+t,.08,y0,y1,.05,.26)
                m.rib("Pylon",e,t0,t1,y1,y1+.1,0,.26); m.rib("Pylon",e,t0,t1,(y0+y1)/2-.04,(y0+y1)/2+.04,.05,.26,"ftb")
            else: ashlar(m,e,0,e.L,-6.95,top,run=2.1)
        # Planted tray behind a stone rim.
        inner=offset(ring,-.7)
        m.flat("Honey",ring,top,holes=[inner]); m.wall("Honey",inner,top-.35,top,inward=True)
        m.flat("Green" if k==0 else "Tile",inner,top-.35)
        q=offset(ring,-.35); rail(m,q+q[:1],top)
        for r in ([a] if k==0 else [rect(122,127.6,107,134.5),rect(122,138,134.5,153.2)]): m.collider(r,low,top)
    # Pale flat roof along the drop-off court, and the wall under the west wing.
    r=rect(114.6,122,111,139.2)
    m.prism("Roof",r,1.1,1.75,bottom=True); m.collider(r,1.1,1.75)
    for z in (113,121.5,130,137.6): m.block("Pylon",115,115.4,low,1.1,z-.2,z+.2)
    r=rect(39.5,52.4,107,114.6); y=1.8
    for e in edges(r):
        if e.n[1]<-.9 or e.n[0]>.9: continue
        if e.n[1]>.9:
            t0,t1=2.3,9.2
            m.windows(e,"Honey",None,[(t0,t1)],[(low,-1.9)],0,.7,0,e.L,low,y,sill=False)
            louvres(m,e,t0,t1,-3.5,-1.9,-.68); curtain(m,e,"Shop","Pylon",t0,t1,low,-3.5,-.68,1.35,3.4,.12,.14)
            doors(m,e,(t0+t1)/2,-6.92,-.55,2.1,2.9)
            ashlar(m,e,0,e.L,-1.9,y); ashlar(m,e,0,t0,-6.95,-1.9,run=1.2); ashlar(m,e,t1,e.L,-6.95,-1.9,run=1.4)
        else:
            m.panel("Honey",e,0,e.L,low,y); ashlar(m,e,0,e.L,-6.95,y,verticals=False)
    m.flat("Honey",r,y); m.wall("Honey",[(39.5,107),(52.4,107)][::-1],0,y,closed=False); m.wall("Honey",[(39.5,107),(52.4,107)],0,y,closed=False); m.collider(r,low,y)
    rail(m,[(39.8,107.5),(39.8,114.3),(52,114.3)],y)
    canopy(m,low)


def canopy(m,low):
    """Shallow glass vault on long trusses, tips dipping at both ends (heights by ray from ne-05, -09 and -10)."""
    x0,x1,z0,z1=84,121.4,138.3,150.6
    N=18; lines=[z0+.5+(z1-z0-1)*j/3 for j in range(4)]
    X=[x0+(x1-x0)*(1-cos(pi*i/N))/2*.35+(x1-x0)*i/N*.65 for i in range(N+1)]
    def y(x):
        u=abs(2*(x-x0)/(x1-x0)-1); return 4.5+4.6*(1-u**2.6)
    def depth(x):
        u=abs(2*(x-x0)/(x1-x0)-1); return .12+1.15*(1-u**2)
    grid=[[(x,y(x)+.22,z) for x in X] for z in np.linspace(z0,z1,5)]
    m.surface("Clear",grid,both=True)
    for z in (z0,z1):
        for a,b in zip(X,X[1:]): m.beam("Light",(a,y(a)+.2,z),(b,y(b)+.2,z),.07,.16,False)
    for x in X: m.beam("Light",(x,y(x)+.1,z0),(x,y(x)+.1,z1),.1,.17)
    for z in lines:
        for i,(a,b) in enumerate(zip(X,X[1:])):
            m.beam("Steel",(a,y(a)-.03,z),(b,y(b)-.03,z),.2,.2,False)
            m.beam("Steel",(a,y(a)-depth(a),z),(b,y(b)-depth(b),z),.2,.22,False)
            if 1<i<N-2: m.beam("Steel",(a,y(a)-(depth(a) if i%2 else 0),z),(b,y(b)-(0 if i%2 else depth(b)),z),.1,caps=False)
    for x in (92,103,114):
        for z in lines[::3]:
            m.tube("Pylon",[(x,low,z),(x,y(x)-depth(x),z)],.23,10,False)
            m.collider(circle(x,z,.3,6),low,2)
