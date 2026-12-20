from ifc import *

def tower(name,origin,h,n,sign,cx,cz,depth):
    material('Glass','Glass',[67,96,127],.2)
    material('Stone','Limestone',[209,194,173])
    material('Frame','Metal',[102,120,137],.11)
    material('Lattice','Metal',[195,178,150],.14)
    material('Recess','Glass',[32,55,71],.07)
    material('Garden','Slate',[71,106,73])
    w=34.7;d=depth-2.1
    base=(cx,cz-sign*.95)
    def block(key,x,z,wid,dep,y,t):
        box(key,base[0]+x,base[1]+z*sign,wid,dep,y,t)
    def wall(key,s,u,offset,width,thickness,y,t):
        if s%2: block(key,(1 if s==1 else -1)*(w/2+offset),u,thickness,width,y,t)
        else: block(key,u,(1 if s==0 else -1)*(d/2+offset),width,thickness,y,t)
    def face(s,u,offset,y):
        if s%2: return (base[0]+(1 if s==1 else -1)*(w/2+offset),base[1]+sign*u,y)
        return (base[0]+u,base[1]+sign*(1 if s==0 else -1)*(d/2+offset),y)
    floor=(h-6)/n
    # The gateway wraps the outer end of the shaft. Office packs step away
    # from the recessed technical storeys and their planted setbacks.
    segments=4 if sign==1 else 3
    cuts=[round(n*i/segments) for i in range(segments+1)]
    for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
        y,t=a*floor,b*floor
        top=t-(2*floor if b<n else 0)
        block('Glass',0,0,w,d,y,top)
        for side in range(4):
            span=w if side%2==0 else d
            count=round(span/2.05)
            for i in range(1,count):
                wall('Frame',side,(i/count-.5)*span,.055,.115,.2,y,top)
            for i in range(a,b-(2 if b<n else 0)):
                z=i*floor
                wall('Frame',side,0,.10,span,.25,z,z+.19)
                if (i+side)%3==1:
                    wall('Frame',side,span*((i*7+side)%11-5)/16,.14,span*.21,.19,z+.38,z+floor-.6)
        if b==n:continue
        block('Recess',0,0,w-4,d-4,top,t)
        block('Stone',0,0,w+.35,d+.35,top-.4,top+.09)
        block('Frame',0,0,w+.31,d+.31,t-.32,t+.06)
        for side in range(4):
            span=w if side%2==0 else d
            m=round(span/4.2)
            wall('Garden',side,0,-1.2,span-2,1.3,top,top+.86)
            for i in range(m):
                left=span*(i/m-.5);right=left+span/m
                # Interlocked triangular panels in two tiers
                for tier in range(2):
                    y0=top+(t-top)*tier/2;y1=y0+(t-top)/2
                    for u in (left,right):
                        beam('Lattice',face(side,u,-.54,y0),face(side,(left+right)/2,-.54,y1),.2)
                        beam('Lattice',face(side,u,-.54,y1),face(side,(left+right)/2,-.54,y0),.14)
                wall('Frame',side,left,-.61,.19,.4,top,t)
            wall('Lattice',side,0,-.52,span,.28,(top+t)*.5-.1,(top+t)*.5+.1)
    for s in [-1,1]:
        block('Stone',s*(w/2-1.04),d/2-4.9,2.39,13.7,0,h)
        for k in range(5):
            block('Stone',s*(w/2+.2),d/2-1.3-2.25*k,.67,.57,0,h-6)
        block('Frame',s*(w/2-2.32),d/2+1.24,.45,1.4,0,h-2)
    block('Stone',0,d/2-5,w+.32,13.5,h-2.3,h)
    block('Recess',0,d/2-5,w-4,10,h-6,h-2.3)
    for j in range(-5,6):
        block('Frame',j*2.52,d/2+.47,.21,.94,0,h-2.3)
    for i in range(14):
        for x in (-14+2*i,-12+2*i):
            beam('Lattice',face(0,x,.26,h-6),face(0,-13+i*2,.26,h-2.3),.16)
    block('Stone',0,0,w-1,d-3,h-6,h-5.4)
    block('Frame',0,-6,w-6,d-21,h-5.4,h-4.65)
    block('Stone',0,d/2+1.1,13,2.6,6.4,7.15)
    export(name,origin,'The full-height limestone Taç Kapı and projecting entry are on '+('+Z, facing the motorway.' if sign==1 else '−Z, facing away from the plaza.'))
