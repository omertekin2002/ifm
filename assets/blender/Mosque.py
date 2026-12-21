"""Finans Merkezi Camii. Build in the axes of the hall, then turn to the site."""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from ifc import *

material('Shell', 'Marble', [241, 240, 233])
material('Stone', 'Limestone', [218, 213, 198])
material('Glass', 'Glass', [56, 79, 84], .14)
material('Screen', 'SmoothPlastic', [235, 235, 228])
material('Frame', 'Metal', [180, 183, 171], .12)
material('Gold', 'Metal', [224, 174, 72], .24)
material('Plinth', 'Granite', [183, 180, 171])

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
    panel('Glass' if side==1 else 'Stone',side,arch(11.76,2.7,foot+.12,12.65),11.54,12.19)
    if side==1:
        # A second reveal and lighter mullions behind the barrel.
        frame('Shell',1,arch(11.36,2.7,.09,12.15),arch(10.93,2.7,.09,11.66),12.12,12.52)
        for j in range(1,24):
            a=pi*j/24
            beam('Frame',*[point(1,q*cos(a),12.28,2.7+1.07*q*sin(a))
                           for q in (8.62,11.1)],.22,.124)
    if side!=1:
        # Pale patterned infill over the side doors, clipped to the arch.
        for sign in (-1,1):
            for k in range(-15,16):
                # Solve intersection of y = k*pitch + slope*x with ellipse.
                slope = sign*.73
                b = k*.91
                A=1/11.63**2+(slope/12.45)**2
                B=2*b*slope/12.45**2
                C=(b/12.45)**2-1
                if B*B<=4*A*C:
                    continue
                lo,hi=[(-B+j*sqrt(B*B-4*A*C))/(2*A) for j in (-1,1)]
                if slope>0: lo=max(lo,(1.31-b)/slope)
                else: hi=min(hi,(1.31-b)/slope)
                if hi-lo>.15:
                    beam('Screen',*[point(side,x,12.27+sign*.045,2.7+b+slope*x) for x in (lo,hi)],.15,.125)
        facade('Glass',side,0,12.23,22.96,.21,.27,3.85)
        for j in range(-6,7):
            facade('Shell',side,j*1.87,12.38,.27,.32,.24,3.94)
        facade('Shell',side,0,12.34,23.43,.48,3.72,4.21)
    for j in range(-5,6):
        facade('Stone',side,j*2.2,12.02,.64,.71,-6.91,.31)
box('Glass',0,0,24.1,24.1,-7,.12)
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
box('Glass',-16.22,0,8.1,18.37,-6.97,.11)
for s in (-1,1):
    for x in (-19.55,-16.41,-13.21):
        box('Stone',x,s*9.21,.64,.61,-6.88,.19)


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


loft('Shell',[(h,column(shaft_radius(h))) for h in (-7,33.53)])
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
for items in parts.values():
    for j,(vs,fs) in enumerate(items):
        items[j]=([(*rotate((x,z),angle,hall),y) for x,z,y in vs],fs)
# Preserve the old surveyed forecourt relative to its original pivot.
base=[(x-395.97,z+3.97) for x,z in [(383.64,4.72),(370.5,1.53),(379.96,-37.08),
                                    (427.58,-25.51),(418.12,13.09),(408.36,10.72)]]
slab('Plinth',base,-.17,.22)
export('Mosque',[397.3,-5.7],'Entry faces mostly -X. The single minaret stands on the +Z side of the entry.')
