import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from ifc import *

material('Shell','Marble',[244,242,234])
material('Stone','Limestone',[215,200,172])
material('Glass','Glass',[92,123,134],.15)
material('Trim','Metal',[180,152,102],.17)
material('Plinth','Pavement',[185,182,175])
# First build in the axes of the OSM polygon, then rotate once about its
# specified origin. The mosque and its forecourt are offset from that origin.
base=[(x-395.97,z+3.97) for x,z in [(383.64,4.72),(370.5,1.53),(379.96,-37.08),(427.58,-25.51),(418.12,13.09),(408.36,10.72)]]
cx,cz=6.1,-8.45
box('Stone',cx,cz,30.6,30.6,.28,4.5,1.15)
box('Glass',cx,cz,29.9,29.9,4.47,6.2,.8)
box('Stone',cx,cz,31.1,31.1,6,6.52,1)
# A four-point, double-curved canopy. Along each side the raised scalloped
# roof edge reveals a curved clerestory with radial metal ribs.
N=24
def edgepoint(i,k,f,drop=0):
    u=2*k/N-1
    x=15.85*u;z=11.35+4.5*u*u
    a,b=rotate((x*f,z*f),i*pi/2,(cx,cz))
    y=30-(1-sqrt(max(0,1-.965*f*f)))*(12.55+16.8*u*u*f*f)
    return (a,b,y-drop)
def sheet(key,grid,thickness):
    rows=len(grid);cols=len(grid[0]);n=rows*cols
    verts=[(x,z,y-offset) for offset in [0,thickness] for row in grid for x,z,y in row]
    faces=[]
    for i in range(rows-1):
        for j in range(cols-1):
            a=i*cols+j
            for start in (a,a+n):
                faces.extend([(start,start+1,start+cols),(start+cols,start+1,start+cols+1)])
    border=list(range(cols))+list(range(2*cols-1,n,cols))+list(range(n-2,n-cols-1,-1))+list(range(n-2*cols,0,-cols))
    for a,b in edges(border):faces.append((a,a+n,b+n,b))
    solid(key,verts,faces)
for i in range(4):
    sheet('Shell',[[edgepoint(i,k,j/18) for k in range(N+1)] for j in range(1,19)],.68)
    # Curved glazing below the canopy rises from a horizontal sill.
    upper=[edgepoint(i,k,1,.35) for k in range(N+1)]
    def inwards(p,t):
        x,z,y=p
        return (cx+(x-cx)*t,cz+(z-cz)*t,y)
    for k,(a,b) in enumerate(zip(upper,upper[1:])):
        c,d=inwards(a,.97),inwards(b,.97)
        solid('Glass',[(x,z,h) for h0 in [True,False] for x,z,y in [a,b,d,c] for h in [y if h0 else 5.86]],
            [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
        beam('Trim',a,b,.21,.2)
        if k%2==0:
            beam('Trim',a,(*a[:2],6.05),.17)
    # Barrel-shaped secondary white shell and its recessed glazing
    def point(x,z,h):
        return (*rotate((x,z),i*pi/2,(cx,cz)),h)
    for step in range(3 if i==1 else 1):
        radius=12.65-step*1.62
        start=11.25+step*2.35
        end=start+2.9
        def arch(k,l,r):
            a=pi*k/N
            return point(r*cos(a),l,5.6+r*sin(a))
        contour=[arch(k,end,radius) for k in range(N+1)]
        verts=[arch(k,l,r) for l in [start,end] for r in [radius,radius-.64] for k in range(N+1)]
        q=N+1;faces=[]
        for k in range(N):
            for m,n in [(0,1),(1,3),(3,2),(2,0)]:
                a=m*q+k;b=n*q+k
                faces.append((a,a+1,b+1,b))
        for k in (0,N):faces.append((k,k+q,k+3*q,k+2*q))
        solid('Shell',verts,faces)
        for a,b in zip(contour,contour[1:]):beam('Stone',a,b,.26,.27)
        for s in [-1,1]:
            beam('Shell',point(s*(radius-.33),(start+end)/2,.35),point(s*(radius-.33),(start+end)/2,5.75),.76,2.93)
        verts=[arch(k,l,radius-.48) for l in (end-.64,end-.28) for k in range(N+1)]
        faces=[list(range(q)),list(range(q,2*q))]+[(k,(k+1)%q,(k+1)%q+q,k+q) for k in range(q)]
        solid('Glass',verts,faces)
        for k in range(1,N,2):
            beam('Trim',arch(k,end-.21,2.5),arch(k,end-.21,radius-.5),.14)
        a,b=point(0,end-.82,.35)[:2]
        w,d=(1.25,2*radius) if i%2 else (2*radius,1.25)
        box('Glass',a,b,w,d,.35,5.75)
        for k in range(-4,5):
            beam('Stone',point(k*radius/5,end-.1,.35),point(k*radius/5,end-.1,5.8),.23)
slab('Shell',ring(32,1.31,cx,cz),29.24,30)
# Recessed entry portal, steps and a small covered approach
for k in range(4):
    box('Stone',-16.65+k*.57,cz,1.43,11-k,.28,.41+.15*k)
box('Trim',-14.5,cz,2.8,8.6,5.62,5.94)
for z in [cz-3.7,cz+3.7]:
    box('Stone',-15.4,z,.7,.7,.32,5.7)
# Single fluted blade minaret with a split lantern and a sloping cap.
mx,mz=-14.2,7.68
def column(r):
    return rect(r,1.08*r,mx,mz,.17*r)
loft('Shell',[(.3,column(4.2)),(7,column(3.85)),(34.7,column(2.65)),(38,column(4.08)),(39.3,column(3.34))])
for i in range(4):
    for j in (-1,0,1):
        a=rotate((j*.76,1.94),i*pi/2,(mx,mz))
        b=rotate((j*.56,1.33),i*pi/2,(mx,mz))
        beam('Stone',(*a,6.8),(*b,34.6),.19)
slab('Trim',column(4.18),37.86,38.23)
box('Trim',mx,mz,1.18,1.1,39,53.94)
for s in [-1,1]:
    contour=rect(.85,2.64,mx+s*.97,mz,.16)
    solid('Shell',[(x,z,y) for x,z in contour for y in [39]]+[(x,z,55-(z-mz+1.32)*.63) for x,z in contour],
          [list(range(8)),list(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)])
box('Shell',-14.1,cz+8.1,4.6,14.8,4.9,5.36)
for z in (cz+3,cz+8,cz+13):box('Stone',-16,z,.42,.42,.28,5.04)
angle=atan2(11.57,47.62)
for key,items in parts.items():
    for j,(vs,fs) in enumerate(items):
        items[j]=([(*rotate((x,z),angle),y) for x,z,y in vs],fs)
slab('Plinth',base,0,.34)
export('Mosque',[395.97,-3.97],'The single minaret stands at −X, +Z of the origin. The three nested entrance arches face back along the boulevard (mostly −X).')
