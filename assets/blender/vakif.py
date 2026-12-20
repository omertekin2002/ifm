from ifc import *

def tower(name,origin,h,floors,sign):
    material('Glass','Glass',[62,99,117],.17)
    material('ShadowGlass','Glass',[52,84,102],.14)
    material('Ribs','Metal',[102,131,143],.13)
    material('Frame','Metal',[51,66,78],.08)
    material('Stone','Granite',[164,164,159])
    # Straight ruled facets join two star sections. Every ridge leans in the
    # same direction, but the opposing diagonal runs through each glass bay.
    bottom=8; top=h-1.2
    modules=5 if sign==1 else 4
    def star(f,e=0):
        angle=radians(22.5+11.25*modules*(1-f))
        r=22.35+3.45*(2*f-1)**2
        return [rotate(((r*(.865 if j%2 else 1)+e),0),angle+j*pi/8) for j in range(16)]
    def level(i):return bottom+(top-bottom)*i/modules
    def lerp(a,b,f):return tuple(x+(y-x)*f for x,y in zip(a,b))
    def stripe(p,q,r):
        # Thin dark glazing backed by the continuous tower.
        pts=[p,q,r]
        solid('ShadowGlass',[(x*s,z*s,y) for s in (1.001, .981) for x,z,y in pts],
              [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)])
    loft('Glass',[(level(i),star(i/modules)) for i in range(modules+1)],True)
    for j in range(modules):
        y,t=level(j),level(j+1)
        p,q=star(j/modules,.065),star((j+1)/modules,.065)
        for i,((a,b),(c,d)) in enumerate(zip(edges(p),edges(q))):
            if i%2:
                stripe((*a,y),(*b,y),(*d,t))
                stripe((*a,y),(*d,t),(*c,t))
            beam('Ribs',(*a,y),(*c,t),.34 if i%2 else .46)
            beam('Ribs',(*a,y),(*d,t),.29)
            for k in [.25,.5,.75]:
                mid=(*lerp(a,d,k),y+(t-y)*k)
                beam('Frame',(*lerp(a,b,k),y),mid,.119)
                beam('Frame',mid,(*lerp(c,d,k),t),.119)
        for i in range(1,floors):
            f=modules*i/floors-j
            if 0<f<=1:
                contour=[]
                for (a,b),(c,d) in zip(edges(p),edges(q)):
                    contour.append(lerp(a,c,f))
                    if f<.9999:contour.append(lerp(a,d,f))
                v=y+f*(t-y)
                slab('Frame',[(x*1.005,z*1.005) for x,z in contour],v-.12,v+.07)
    slab('Frame',star(1,.27),top-.23,h-.6)
    slab('Ribs',star(1,.35),h-.6,h-.34)
    slab('Stone',star(1,-.68),h-.34,h)
    # Low rectangular glass hall and a deep canopy on the outward face
    box('ShadowGlass',0,0,52,61,0,11)
    for i in range(4):
        w,d=(52,61) if i%2==0 else (61,52)
        for j in range(1,round(w/2.7)):
            facade('Frame',i,-w/2+j*w/round(w/2.7),d/2,.23,.58,0,11)
    box('Frame',0,0,53.6,62,10.7,11.7)
    box('Stone',0,0,53,61.4,11.7,12.08)
    box('Frame',0,sign*32.5,49,5,6,6.78)
    for x in [-20,-7,7,20]:
        box('Stone',x,sign*33,.61,.62,0,4)
        for i in (-1,1):beam('Stone',(x,sign*33,3.52),(x+2*i,sign*33,6),.38)
    export(name,origin,'The four branching canopy supports are on the '+('+Z' if sign==1 else '−Z')+' side of the base.')
