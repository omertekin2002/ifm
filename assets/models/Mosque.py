"""Finans Merkezi Camii. Build in the axes of the hall, then turn to the site."""
from legacy import *
from collections import defaultdict
import legacy
from kit import Edge, circle
from ornament import strap

edges = edges2; parts = defaultdict(list)
ORIGIN = (395.4, -0.05)                                        # hall centre (401.5, -8.5): rebuild-spec, conflict 17
m = begin("Mosque", ORIGIN)


def solid(key, verts, faces): parts[key].append((verts, faces))


SOLID = legacy.solid; legacy.solid = solid                                           # collected first, turned to the site at the end

material('Shell', 'Marble', [241, 240, 233])
material('Stone', 'Limestone', [218, 213, 198])
material('Glass', 'Glass', [56, 79, 84], .14)
material('Screen', 'SmoothPlastic', [235, 235, 228])
material('Frame', 'Metal', [180, 183, 171], .12)
material('Gold', 'Metal', [224, 174, 72], .24)
material('Plinth', 'Granite', [183, 180, 171])
for k_, v_ in dict(Lattglass=('Glass', (104, 140, 130), .12), Panel=('Metal', (212, 214, 207), .03), Joint=('Metal', (150, 152, 148)), Green=('Glass', (78, 100, 98), .18), Beige=('Concrete', (168, 156, 138)), Render=('Concrete', (190, 184, 172)),
                   Dark=('Metal', (44, 50, 50)), Grey=('Metal', (150, 154, 156)), Void=('SmoothPlastic', (38, 38, 40)), Paving=('CeramicTiles', (190, 184, 168)), Rail=('Glass', (170, 200, 192), .1, .55)).items(): m.mat(k_, *v_)

# Facade coordinates (u, depth, height), with side 1 facing the plaza.
def point(i,u,d,y):
    return (*rotate((u,d),i*pi/2),y)


def strip(k,a,b):
    """Join corresponding 3-D contours into a solid section."""
    n=len(a)
    sides=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    solid(k,a+b,[list(range(n)),list(range(n,2*n))]+sides)


def sweep(k, sections, closed=False):
    n=len(sections)
    faces=[]
    for j in range(n if closed else n-1):
        for m,l in edges([0,1,2,3]):
            a=j*4
            b=(j+1)%n*4
            faces.append((a+m,a+l,b+l,b+m))
    if not closed:
        faces.extend([(3,2,1,0),tuple(range(4*n-4,4*n))])
    solid(k,[v for sec in sections for v in sec],faces)


def frame(k,i,outer,inner,back,front,closed=False):
    sweep(k,[[point(i,u,d,y) for (u,y),d in
              [(a,back),(b,back),(b,front),(a,front)]]
             for a,b in zip(outer,inner)],closed)


def panel(k,i,path,back,front):
    strip(k,*[[point(i,u,d,y) for u,y in path] for d in (back,front)])


def arc(r,h,rise=None,n=40):
    return [(r*cos(pi*j/n),h+(r if rise is None else rise)*sin(pi*j/n)) for j in range(n+1)]


def arch(r,h,bottom,rise=None,n=40):
    return [(r,bottom)]+arc(r,h,rise,n)+[(-r,bottom)]


# Use one continuous vault. The boundary draws inward over the middle
# of each face, opening a crescent between it and the outer arch.
def vault(u,v):
    x = u*(12.5-3.28*(1-v*v)**2)
    z = v*(12.5-3.28*(1-u*u)**2)
    y = 2.7+18.3*sqrt(max(0,1-(x*x+z*z)/312.5))
    return x,z,y


def sheet(k,grid,drop):
    rows=len(grid)
    cols=len(grid[0])
    n=rows*cols
    verts=[(x,z,y-offset) for offset in (0,drop) for row in grid for x,z,y in row]
    faces=[]
    for i in range(rows-1):
        for j in range(cols-1):
            for base in (0,n):
                a=i*cols+j+base
                faces.extend([(a,a+1,a+cols),(a+cols,a+1,a+cols+1)])
    border=list(range(cols))+list(range(2*cols-1,n,cols))+list(range(n-2,n-cols-1,-1))+list(range(n-2*cols,0,-cols))
    for a,b in edges(border):
        faces.append((a,a+n,b+n,b))
    solid(k,verts,faces)


# Cosine spacing keeps the arch shoulders round at the four springings.
N=40
params=[cos(j*pi/N) for j in range(N+1)]
sheet('Shell',[[vault(u,v) for u in params] for v in params],.48)
for side in range(4):
    def clerestory(j,t):
        u=params[j]
        x,d,h=vault(u,1)
        x*=.995
        outer=2.7+13.27*sin(j*pi/N)
        return point(side,x,d-.105+(12.37-d+.105)*t,h-.16+(outer-h+.16)*t+.24*sin(pi*t))
    sheet('Glass',[[clerestory(j,t) for j in range(5,N-4)] for t in (0,.5,1)],.27)
    for j in range(6,N-5,2):
        beam('Screen',clerestory(j,0),clerestory(j,1),.16,.43)
    # Continuous reveals follow each curved glazing boundary.
    for t in (.036,.946):
        rim=[]
        start = 4 if t < .5 else 6
        for j in range(start,N+1-start):
            x,z,y=clerestory(j,t)
            rim.append([(x+dx,z+dz,y+dy) for w,dy in ((-.15,-.26),(.15,-.26),(.15,.26),(-.15,.26))
                        for dx,dz in [rotate((0,w),side*pi/2)]])
        sweep('Shell',rim)
    foot = -.16 if side%2 else -.09
    frame('Shell',side,arch(12.64,2.7,foot,13.55),arch(11.62,2.7,foot,12.48),11.87,12.74)
    frame('Stone',side,arch(11.95,2.7,.25,12.84),arch(11.52,2.7,.25,12.39),12.05,12.55)
    panel('Glass' if side == 1 else 'Lattglass',side,arch(11.76,2.7,foot+.12,12.65),11.54,12.19)
    if side==1:
        # A second reveal and lighter mullions behind the barrel.
        frame('Shell',1,arch(11.36,2.7,.09,12.15),arch(10.93,2.7,.09,11.66),12.12,12.52)
        for j in range(1,24):
            a=pi*j/24
            beam('Frame',*[point(1,q*cos(a),12.28,2.7+1.07*q*sin(a))
                           for q in (8.62,11.1)],.22,.124)
for x in (-11.93,11.93):
    for z in (-11.93,11.93):
        box('Shell',x,z,1.59,1.59,.06,3.51,.24)


# Entrance barrel, its nested archivolts and two bands of fretwork.
spring=3.18
for r,inner,back,front in [(9.45,8.81,11.58,20.69),(6.77,6.33,19.89,20.82),(4.23,3.68,19.94,20.93)]:
    frame('Shell',1,arch(r,spring,.15),arch(inner,spring,.15),back,front)
    frame('Stone',1,arch(r-.08,spring,.26),arch(r-.21,spring,.26),front-.09,front+.11)
panel('Glass',1,arch(9.07,spring,.17),19.69,20.02)
# Narrow joints follow the white barrel's semicircular section.
for j in range(1,6):
    d=12.16+j*1.31
    frame('Stone',1,arch(9.49,spring,.25),arch(9.33,spring,.25),d,d+.082)


def rosette(u,y,r,d,angle=0):
    # Alternating long and short radii form the eight-pointed star.
    def star(rad):
        return [(u+rad*f*cos(angle+k*pi/8),y+rad*f*sin(angle+k*pi/8))
                for k in range(16) for f in [1 if k%2==0 else .66]]
    frame('Screen',1,star(r),star(r-.134),d,d+.14,True)


for r,count in ((7.8,24),(5.28,16)):
    for j in range(count):
        a=pi*(j+.5)/count
        for shift in (-.51,.51):
            rosette((r+shift)*cos(a),spring+(r+shift)*sin(a),.63,20.08+.1*shift+.046*(j%2),a)
        u=r*cos(a)
        y=spring+r*sin(a)
        rosette(u,y,.46,20.204+.05*(j%2),a+pi/8)
    for j in range(1,count):
        a=pi*j/count
        rosette(r*cos(a),spring+r*sin(a),.39,20.166,a)
    for j in range(count+1):
        a=pi*j/count
        beam('Screen',*[point(1,q*cos(a),20.49,spring+q*sin(a)) for q in (r-1.12,r+1.12)],.129,.13)
    for q in (r-.88,r+.88):
        frame('Screen',1,arc(q+.074,spring),arc(q-.074,spring),19.96,20.5)
    for s in (-1,1):
        for j in range(3):
            for shift in (-.51,.51):
                rosette(s*(r+shift),.76+j*1.02,.6,20.127+.105*shift+.054*(j%2))
            rosette(s*r,.79+j*1.02,.45,20.25)
        for du in (-.85,.85):
            facade('Screen',1,s*(r+du),20.26,.16,.37,.24,3.14)
for j in range(1,7):
    h=3.25+j*.38
    w=sqrt(3.04**2-(h-spring)**2)
    facade('Screen',1,0,20.08,2*w,.18,h,h+.085)
frame('Shell',1,arch(3.95,spring,.28),arch(2.96,spring,.28),20.11,20.74)
for j in range(3):
    for k in range(-3,4):
        u=k*.8
        y=3.57+.78*j
        if hypot(u,y-spring)<2.84:
            rosette(u,y,.48,20.1+.052*((k+j)%2))
facade('Shell',1,0,20.53,6.38,.69,2.93,3.39)
for x in (-2.89,0,2.89):
    facade('Shell',1,x,20.42,.37,.76,.12,3.15)
for x in (-1.43,1.43):
    facade('Shell',1,x,20.55,.14,.33,.28,3.06)
for x in (-2.06,-.79,.79,2.06):
    facade('Frame',1,x,20.21,1.23,.37,.27,3.05)
    facade('Glass',1,x,20.42,1.06,.16,.43,2.86)
    for j in range(3):
        rosette(x,.87+j*.77,.46,20.46+.05*(j%2))
    for offset in (-.5,.5):
        facade('Screen',1,x+offset,20.57,.094,.19,.36,2.94)
    for h in (.41,2.77):
        facade('Screen',1,x,20.54,1.08,.17,h,h+.12)
    facade('Gold',1,x+copysign(.43,1.5-abs(x))*copysign(1,x),20.65,.074,.13,1.06,1.77)
for j in range(3):
    box('Stone',-22.1+j*.62,0,1.25,10-j*.74,.06+.05*j,.31+j*.12)


# Turned gilded finial at the centre of the vault.
profile=[(20.81,.46),(21.12,.48),(21.21,.25),(21.34,.38),(21.51,.44),(21.72,.34),
         (21.82,.16),(21.95,.13),(22.07,.27),(22.22,.3),(22.39,.21),(22.47,.108),
         (22.57,.1),(22.69,.19),(22.82,.18),(22.93,.08),(23.52,.042)]
loft('Gold',[(h,ring(18,r)) for h,r in profile])

# Square minaret, one projecting gallery, pointed lancets and a single hip.
mx,mz=-17.32,12.65
def shaft_radius(h):
    return 1.86-.51*h/34


def column(r):
    return rect(2*r,2*r,mx,mz,.12)


loft('Shell',[(h,column(shaft_radius(h))) for h in (-.3,33.53)])
for y,r,t,k in [(25.94,2.04,26.38,'Stone'),(26.28,2.52,26.94,'Shell'),
                (26.87,2.57,27.09,'Stone'),(33.42,1.42,33.61,'Stone')]:
    slab(k,column(r),y,t)
loft('Shell',[(33.51,rect(2.82,2.82,mx,mz)),(35,rect(.08,.08,mx,mz))])
for side in range(4):
    def face(u,y,d):
        return (*rotate((u,shaft_radius(y)+d),side*pi/2,(mx,mz)),y)
    def inset(k,p,back,front):
        strip(k,*[[face(u,h,d) for u,h in p] for d in (back,front)])
    for h in (1.73,8.96,16.19,27.28):
        def lancet(w,lo,hi):
            if h>27: hi-=.61
            return [(w,lo),(w,hi-.72),(.9*w,hi-.48),(.56*w,hi-.21),(0,hi),
                    (-.56*w,hi-.21),(-.9*w,hi-.48),(-w,hi-.72),(-w,lo)]
        inset('Stone',lancet(.65,h-.1,h+4.89),-.045,.08)
        outer=lancet(.75,h-.17,h+4.99)
        inner=lancet(.56,h-.05,h+4.81)
        sweep('Shell',[[face(*o,.018),face(*p,.018),face(*p,.21),face(*o,.21)]
                       for o,p in zip(outer,inner)],True)
        inset('Glass',lancet(.54,h,h+4.79),.03,.13)
        beam('Frame',face(0,h,.145),face(0,h+(4.1 if h>27 else 4.71),.145),.064,.1)
        for dy in (1.48,3.02):
            beam('Frame',face(-.53,h+dy,.16),face(.53,h+dy,.16),.091,.067)
    for j in range(-2,3):
        loft('Stone',[(y,[rotate((u+j*.56,d),side*pi/2,(mx,mz)) for u,d in rect(w,depth,0,z)])
                      for y,z,w,depth in [(24.44,1.51,.14,.2),(25.41,1.71,.36,.49),(26.19,1.9,.53,.91)]])
    inset('Frame',ring(20,.48,0,32.61),-.04,.094)
    inset('Shell',ring(20,.395,0,32.61),.045,.156)
    inset('Frame',[(r*cos(j*pi/8),32.61+r*sin(j*pi/8))
                   for j in range(16) for r in [.32 if j%2==0 else .19]],.12,.21)


angle=atan2(11.57,47.62)
hall=rotate((6.1,-8.45),angle)
for items in parts.values():  # turn to the site
    for j,(vs,fs) in enumerate(items):
        items[j]=([(*rotate((x,z),angle,hall),y) for x,z,y in vs],fs)
TERRACE = [(x, z) for x, z in [(383.64, 4.72), (370.5, 1.53), (379.96, -37.08), (427.58, -25.51), (416.6, 13.09), (408.36, 10.72)]]
slab('Plinth', [(x - ORIGIN[0], z - ORIGIN[1]) for x, z in TERRACE], -.17, .22)
for key, items in parts.items():
    for v, f in items: SOLID(key, v, f)


# ---- the three plain sides: white panel wall with lattice triangles below, lattice over green glass above
def world(x, z):
    u, v = rotate((x, z), angle, hall); return (u + ORIGIN[0], v + ORIGIN[1])


def star_cell(e, t, y, s, inside, d, w=.1):
    """Six-pointed star with a hexagon round it; repeated on a triangular grid it reads as the site's girih lattice."""
    P = [(t + cos(k * pi / 6 + pi / 6) * s * (.577 if k % 2 == 0 else .3), y + sin(k * pi / 6 + pi / 6) * s * (.577 if k % 2 == 0 else .3)) for k in range(12)]
    for k in range(12):
        a, b = P[k], P[(k + 1) % 12]
        if inside(*a) and inside(*b): strap(m, 'Screen', e, a, b, w, d)
    for k in range(1, 12, 2):
        a = P[k]; b = (t + cos(k * pi / 6 + pi / 6) * s * .5, y + sin(k * pi / 6 + pi / 6) * s * .5)
        if inside(*a) and inside(*b): strap(m, 'Screen', e, a, b, w, d)


def lattice(e, t0, t1, y0, y1, s, inside, d, w=.1):
    for j in range(int((y1 - y0) / (s * .866)) + 2):
        for i in range(int((t1 - t0) / s) + 2): star_cell(e, t0 + (i + (j % 2) / 2) * s, y0 + j * s * .866, s, inside, d, w)


for side in (0, 2, 3):
    pq = [world(*rotate((u, 12.22), side * pi / 2)) for u in (-11.5, 11.5)]
    e = Edge(*pq); c = world(0, 0)
    if (e.p[0] - c[0]) * e.n[0] + (e.p[1] - c[1]) * e.n[1] < 0: e = Edge(*pq[::-1])
    L = e.L; arch_y = lambda t: 2.7 + 12.3 * sqrt(max(0, 1 - ((t - L / 2) / 11.45) ** 2))
    n = 24                                                      # wall up to Y 7.5, its ends following the arch
    for i in range(n):
        a, b = L * i / n, L * (i + 1) / n; ya, yb = min(7.5, arch_y(a)), min(7.5, arch_y(b))
        m.quad('Shell', e.at(a, 0, .06), e.at(a, ya, .06), e.at(b, yb, .06), e.at(b, 0, .06))
    for y in (2, 3.85, 5.7): m.rib('Frame', e, 1.1, L - 1.1, y - .012, y + .012, .06, .075, 'f')
    for t in [L * k / 7 for k in range(1, 7)]: m.rib('Frame', e, t - .012, t + .012, .1, 7.4, .06, .075, 'f')
    m.rib('Shell', e, .9, L - .9, 7.4, 7.75, 0, .34, 'ftb')
    tri = []
    for g in (L / 2 - 4.4, L / 2 + 4.4): tri += [(g - 1.05, .35, 5.9, 1.55, 1), (g + 1.05, .35, 5.9, 1.55, 1), (g, 7.2, 2.5, 1.55, -1)]
    tri += [(1.2, .35, 5.4, 1.5, 1), (L - 1.2, .35, 5.4, 1.5, 1)]
    for t, y0, y1, w, up in tri:
        P = [e.at(t - w / 2, y0, .085), e.at(t, y1, .085), e.at(t + w / 2, y0, .085)]; m.tri('Lattglass', *(P if up > 0 else P[::-1]))
        inside = lambda a, b, t=t, y0=y0, y1=y1, w=w: abs(a - t) < (w / 2 - .03) * (1 - (b - y0) / (y1 - y0)) and 0 < (b - y0) / (y1 - y0) < 1
        lattice(e, t - w / 2, t + w / 2, min(y0, y1), max(y0, y1), .62, inside, .11, .065)
        for a, b in (((t - w / 2, y0), (t, y1)), ((t, y1), (t + w / 2, y0)), ((t - w / 2, y0), (t + w / 2, y0))): strap(m, 'Screen', e, a, b, .09, .12)
    top = lambda a, b: 7.7 < b < arch_y(a) - .5
    if side == 2:                                              # north-east tympanum: plain vertical bars
        for t in [L * k / 24 for k in range(3, 22)]: m.fin('Screen', e, t, .11, 7.7, arch_y(t) - .4, -.01, .16)
    else: lattice(e, .5, L - .5, 7.7, 15, .9, top, .04, .085)

# ---- white building front below the terrace (east-18, east-04)
from site_levels import base
from kit import offset, ccw, bays, nearest, edges as faces
A, B = (413.5, 23.2), (425.0, -9.2); F = Edge(B, A)             # t runs from the stair tower (right) to the car park (left)
F = F if F.n[0] > 0 else Edge(A, B); LF = F.L; T = lambda t: LF - t if F.p == B else t
span = lambda a, b: tuple(sorted((T(a), T(b))))
low = base(420, 8, 1.2); inn = (-F.n[0], -F.n[1])
body = ccw([A, B, (B[0] + inn[0] * 11, B[1] + inn[1] * 11), (396.6, 17.4)])
m.flat('Paving', body, .06)
for e in faces(body):
    if abs(e.n[0] - F.n[0]) + abs(e.n[1] - F.n[1]) > .02: m.panel('Panel', e, 0, e.L, low, 1)
m.wall('Panel', offset(body, -.4), .06, 1, inward=True); m.flat('Panel', body, 1, True, [offset(body, -.4)[::-1]])
g = F.shifted(-.2); m.panel('Rail', g, 0, LF, 1, 2.05); g = g.flip(); m.panel('Rail', g, 0, LF, 1, 2.05); m.rib('Frame', F, 0, LF, 2.05, 2.1, -.23, -.17)
p0, p1 = span(0, 10.7); m.windows(F, 'Panel', 'Green', [span(1.5, 10)], [(-11.5, -7), (-6.3, -1.4)], 0, .55, p0, p1, -14, 1, bars=('Panel', .17, .7, [k / 7 for k in range(1, 7)], []))
for y in (-9.25, -3.85): m.rib('Dark', F, *span(1.5, 10), y - .05, y + .05, -.55, -.45, 'ftb')
m.windows(F, 'Panel', 'Void', [span(1.3, 10.2)], [(low + .5, -14)], 0, 9, p0, p1, low, -14)
for a, b in ((1.6, 5.5), (6, 9.9)): x, y = span(a, b); m.rib('Grey', F, x, y, -13.8, -13.1, 0, .1, 'flrtb')
m.sign(F, T(3.55), -13.45, .13, 2.4, .5, "ÇIKIŞ", (222, 92, 40)); m.sign(F, T(7.95), -13.45, .13, 2.4, .5, "GİRİŞ", (90, 170, 70))
for t in (3.6, 7.9): c = F.plan(T(t), .8); m.beam('Shell', (*(c[0], low + 2.2), c[1]), (F.plan(T(t + 1.7), .8)[0], low + 2.2, F.plan(T(t + 1.7), .8)[1]), .1)
bay = [(11.4, 18.1), (19.7, 25.1), (26.7, 33.0)]; p0, p1 = span(10.7, LF)
m.windows(F, 'Panel', 'Beige', sorted(span(*b) for b in bay), [(-11.6, -6.8), (-5.9, -1.4)], 0, 5, p0, p1, low, 1)
for b, up, dn in zip(bay, ((.4, 1), None, (.15, 1)), ((.4, 1), None, None)):
    for rng, y in ((up, -5.9), (dn, -11.6)):
        if rng:
            q0, q1 = b[0] + (b[1] - b[0]) * rng[0], b[0] + (b[1] - b[0]) * rng[1]; x, y1 = span(q0, q1); m.panel('Green', F, x, y1, y + .05, y + 2.3, -4.93)
            for t in np.linspace(x, y1, 6)[1:-1]: m.fin('Frame', F, t, .08, y + .05, y + 2.3, -4.93, -4.86)
    x, y1 = span(*b)
    for y in (-5.9, -11.6): m.panel('Rail', F, x, y1, y, y + 1, -.25)
for y in (-13.1, -11.1, -9.1, -6.35, -3.6, -.3): m.rib('Joint', F, 0, LF, y - .012, y + .012, 0, .012, 'f') if y in (-13.1, -.3) else None
for t in [k * 1.65 for k in range(1, 21)]: m.rib('Joint', F, T(t) - .012, T(t) + .012, -1.2, .95, 0, .012, 'f')
m.sign  # (posts on the terrace edge)
for t in (4, 30): x, z = F.plan(T(t), -.8); m.block('Dark', x - .09, x + .09, .06, 5.2, z - .09, z + .09)
x, y = span(19, 24.2); m.rib('Panel', F, x, y, -15.6, -13, .05, .4, 'flrt')
lat = lambda a, b: x + .1 < a < y - .1 and -15.5 < b < -13.1
lattice(F, x, y, -15.5, -13.1, .7, lat, .44, .07)
# ---- stair tower: beige render in a white frame with eight slits, green curtain wall on its flank
# corners solved from two views: the glass flank faces the road junction, the render face looks along the loggia front
ring_ = ccw([(423.6, -10.8), (428.3, -7.0), (431.4, -15.8), (426.7, -19.6)]); tl = base(431, -16, 1.2)
S = nearest(faces(ring_), 429.85, -11.4); G = nearest(faces(ring_), 425.95, -8.9)
m.flat('Panel', ring_, 6)
for e in faces(ring_):
    if abs(e.n[0] - S.n[0]) + abs(e.n[1] - S.n[1]) < .02:
        m.rib('Panel', e, 0, .85, tl, 6, -.25, 0, 'fr'); m.rib('Panel', e, e.L - .85, e.L, tl, 6, -.25, 0, 'fl'); m.rib('Panel', e, .85, e.L - .85, 5, 6, -.25, 0, 'fb'); m.panel('Render', e, .85, e.L - .85, tl, 5, -.25)
        W = e.L - 1.7
        for f, y0, y1 in ((.12, -12.5, -2.7), (.28, -13.5, -6.6), (.46, -16, -14), (.52, -6, -.8), (.62, -14.8, -7.3), (.76, -16, -14), (.83, -11.2, -3.5), (.2, -16.3, -14.4)):
            t = e.L - .85 - f * W; m.panel('Dark', e, t - .18, t + .18, y0, y1, -.21); m.panel('Green', e, t - .13, t + .13, y0 + .1, y1 - .1, -.18)
    elif abs(e.p[0] - G.p[0]) + abs(e.p[1] - G.p[1]) < .01:
        m.rib('Panel', e, 0, .6, tl, 6, -.2, 0, 'fr'); m.rib('Panel', e, e.L - .6, e.L, tl, 6, -.2, 0, 'fl'); m.rib('Panel', e, .6, e.L - .6, 5.2, 6, -.2, 0, 'fb'); m.panel('Panel', e, .6, e.L - .6, tl, -12, -.2)
        m.panel('Green', e, .6, e.L - .6, -12, 5.2, -.2)
        for t in np.linspace(.6, e.L - .6, 7)[1:-1]: m.fin('Dark', e, t, .07, -12, 5.2, -.2, -.1)
        for y in np.linspace(-12, 5.2, 10)[1:-1]: m.rib('Dark', e, .6, e.L - .6, y - .035, y + .035, -.2, -.1, 'ftb')
    else: m.panel('Panel', e, 0, e.L, tl, 6)
# ---- white blocks round the minaret and the open fan well
for r_, y in (((368, 380, -13, -11), .9), ((368, 370, -11, 10), .9), ((380, 395, -39, -29), 4.2)): m.block('Panel', r_[0], r_[1], -.3, y, r_[2], r_[3])
m.collider(TERRACE, -.17, .22); m.collider(body, low, .06); m.collider(ring_, tl, 6)
hc = [world(x, z) for x, z in ((-12.4, -12.4), (12.4, -12.4), (12.4, 12.4), (-12.4, 12.4))]
for i in range(4): p, q = hc[i], hc[(i + 1) % 4]; m.collider(ccw([p, q, (q[0] * .97 + 401.5 * .03, q[1] * .97 - 8.5 * .03), (p[0] * .97 + 401.5 * .03, p[1] * .97 - 8.5 * .03)]), 0, 8)
m.export()
