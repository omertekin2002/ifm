import sys, os
sys.path.insert(0,os.path.dirname(__file__))
from ifc import *

material('Glass','Glass',[89,115,134],.17)
material('Gold','Metal',[220,177,105],.12)
material('Screen','Metal',[139,111,77],.08)
material('Frame','Metal',[66,71,77],.09)
material('Stone','Limestone',[214,207,188])
material('Planting','Slate',[83,107,66])
origin=(-76.93,79.415)

def wing(cx,cz,w,d):
    x,z=cx-origin[0],cz-origin[1]
    def shape(e):
        return rounded(w+2*e,d+2*e,7+e,x,z)
    slab('Glass',shape(-1.3),0,14.4)
    for y in [4.5,9,13.5]:
        slab('Frame',shape(-1.15),y,y+.18)
    for a,b in edges(shape(-.98)):
        span=dist(a,b)
        m=max(1,round(span/7))
        for j in range(m):
            def loc(t,h):return (*(aa+(bb-aa)*(j+t)/m for aa,bb in zip(a,b)),h)
            beam('Frame',loc(0,0),loc(0,14.3),.55,.61)
            if span>5:
                for k in range(8):
                    def curve(q):
                        return loc(.5-.5*cos(q*pi/8),12.1+1.85*sin(q*pi/8))
                    beam('Frame',curve(k),curve(k+1),.55,.52)
                for f in [.33,.67]:beam('Frame',loc(f,0),loc(f,14),.115)
    # Bowed curtain wall. Fins follow each change in slope.
    section=[(14.45,-.55),(17,.2),(24.8,.82),(32,.35),(35.3,-.56)]
    loft('Screen',[(h,shape(e)) for h,e in section])
    for h,e in section:
        slab('Frame',shape(e+.18),h-.1,h+.12)
    for (h,e),(t,f) in zip(section,section[1:]):
        for (a,b),(c,dest) in zip(edges(shape(e+.34)),edges(shape(f+.34))):
            m=max(2,round(dist(a,b)/1.09))
            for i in range(m):
                def at(p,q,y):return (*(v+(u-v)*i/m for v,u in zip(p,q)),y)
                beam('Gold' if i%5 else 'Stone',at(a,b,h),at(c,dest,t),.34 if i%5 else .46,.53)
    slab('Stone',shape(.5),14,14.52)
    slab('Stone',shape(.54),35.32,36)
    for y in [20.75,28.75]:
        slab('Frame',shape(.93),y,y+.17)
    for side in [-1,1]:
        box('Planting',x+side*(w/2-4),z,2.65,d-17,35.85,36.04,.7)

wing(-107.6,74,43,86)
wing(-32.5,97,71,37)
# Glazed bridge between the two offset screen blocks, with a gridded skylight.
x,z=-76.9-origin[0],83-origin[1]
box('Glass',x,z,27,54,0,30.9)
for i in range(-5,6):
    box('Frame',x+i*2.6,z,.17,54.48,0,31.4)
for i in range(-10,11):
    box('Frame',x,z+i*2.67,27.46,.17,0,31.5)
for j in range(1,10):
    box('Frame',x,z,27.4,54.58,j*3.2,j*3.2+.22)
box('Stone',x,z+28,21,4,6.5,7.12)
for s in [-1,1]:
    box('Frame',x+s*8.8,z+29,.54,.54,0,6.5)
slab('Glass',rounded(8,14,3,61,19),35.9,36.04)
export('ZiraatPodium',origin,'The long screen wing parallel to Z is at −X. The shorter wing projects toward +X, with a rooftop skylight near its +X end.')
