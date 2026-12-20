import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from ifc import *

material('Stone','Limestone',[224,211,188])
material('Glass','Glass',[64,98,114],.15)
material('CrownGlass','Glass',[67,135,125],.18)
material('Metal','Metal',[130,168,155],.11)
material('Bronze','Metal',[173,145,100],.12)

# Stepped square tower and paired fins framing the central glass slot.
for y,t,r,n in [(0,108,26.0,21),(108,230,24.85,25),(230,268,23.6,9),(268,285,22.2,4)]:
    box('Glass',0,0,2*r,2*r,y,t,3.8)
    for i in range(1,n):
        h=y+i*(t-y)/n
        text='Stone' if y==230 else 'Metal'
        delta=.72 if y==230 else .14
        box(text,0,0,2*(r+delta),2*(r+delta),h-.17,h+.17,3.9)
    for side in range(4):
        for sign in [-1,1]:
            for j in range(6):
                x=sign*(6.2+j*(r-10.6)/5)
                if y!=230:
                    facade('Stone',side,x,r+.24,1.03 if j in (0,5) else .76,1.04,y,t)
                facade('Metal',side,x,r+(.86 if y!=230 else .25),.25,.49,y,t)
            for x in [1.45,4]:
                facade('Metal',side,sign*x,r+.35,.33,.98,y,t)
            # Corner reveals and deep pier returns
            facade('Stone',side,sign*(r-3.9),r-.06,.86,1.16,y,t)
        a=rotate((r-3.8,r),side*pi/2);b=rotate((r,r-3.8),side*pi/2)
        for f in [.33,.67]:
            u,v=[(1-f)*aa+f*bb for aa,bb in zip(a,b)]
            box('Metal',u,v,.4,.4,y,t)
    for dh,over,k in [(0,1.14,'Stone'),(-1.22,.85,'Bronze')]:
        box(k,0,0,2*(r+over),2*(r+over),t+dh-.59,t+dh,4.1)

def roof(x,z,r,y,top,tip,tiers):
    # The glazed pyramid has stepped transoms and converging standing seams.
    def plan(f,e=0):
        s=r*(1-.95*f)+e
        return rect(s*2,s*2,x,z,s*.152)
    loft('CrownGlass',[(y,plan(0)),(top,plan(1))])
    for i in range(tiers):
        f=i/tiers;h=y+f*(top-y)
        slab('Metal',plan(f,.32),h,h+.33)
    for (a,b),(c,d) in zip(edges(plan(0,.09)),edges(plan(1,.09))):
        count=max(1,round(dist(a,b)/3))
        for i in range(count):
            f=i/count
            beam('Metal',(*(s+f*(t-s) for s,t in zip(a,b)),y),(*(s+f*(t-s) for s,t in zip(c,d)),top),.14,.17)
    loft('Bronze',[(top-.5,ring(12,r*.072,x,z)),(top+2,ring(12,r*.043,x,z)),(tip,ring(12,.07,x,z))])
    for f in [.12,.28,.45,.63]:
        h=top+f*(tip-top)
        slab('Bronze',ring(12,r*.058*(1-f),x,z),h,h+.32)

roof(0,0,22.4,285,330,353.9,13)
# Arcaded base and four lantern pavilions
box('Glass',0,0,89,91,0,28,5)
for i in range(4):
    r=45.5 if i%2==0 else 44.5
    for j in range(-8,9):
        facade('Stone',i,j*2.9,r+.3,.63,1.05,7.8,28)
        if abs(j)>1 and j%2==0: facade('Stone',i,j*2.9,r+.45,1.18,1.33,0,8)
    for h in [8,13,26.4,28]:
        facade('Stone',i,0,r+.4,51,1.62,h-.61,h)
    for j in [-1,1]:
        facade('Bronze',i,j*3.94,r+.37,.69,1.25,0,11)
    facade('Bronze',i,0,r+.38,8.6,1.24,10.7,11.4)
box('Stone',0,0,92,94,27.9,28.9,4)
box('Metal',0,47.2,17.6,4.6,7.7,8.4)
for x in [-35.65,35.65]:
    for z in [-36.9,36.9]:
        box('Glass',x,z,22.5,22.5,0,45,2.6)
        for side in range(4):
            for j in range(-3,4):
                facade('Stone',side,j*2.78,11.52,1.22,1.08,0 if abs(j)==3 or j%2 else 8.3,36,(x,z))
                facade('Metal',side,j*2.78,11.42,.43,.82,36,45,(x,z))
            for h in (8.3,33.9,36,44.5):
                facade('Stone',side,0,11.6,18.5,1.1,h-.5,h,(x,z))
        for h in (35,44.8):box('Stone',x,z,24.6,24.6,h,h+1,3)
        roof(x,z,11.8,45.8,68,75,8)
export('CBRT',[-12.51,-103.33],'The projecting entrance canopy at 8 m is on +Z, toward the boulevard.')
