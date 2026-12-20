from ifc import *

def tower(name,origin,h,n,sign):
    material('Glass','Glass',[83,111,136],.21)
    material('Louvers','Metal',[183,181,169],.15)
    material('Spandrel','Metal',[57,69,83],.08)
    material('Trim','Metal',[202,185,152],.13)
    # The outer caps and louvres determine the plan envelope. A deeper service
    # blade backs the atrium side and terminates under the curved roof cap.
    def outline(y,e=0):
        f=min(1,y/h)
        return rounded(34.3+7.7*f**1.45+2*e,51.4+11.7*f**1.45+2*e,9.6+3*f+e)
    roof=h-5.6
    floor=roof/n
    heights=[i*floor for i in range(n+1)]
    loft('Glass',[(y,outline(y)) for y in heights])
    for i,y in enumerate(heights[1:]):
        slab('Spandrel',outline(y,.17),y-1.32,y-.15)
        for j in range(2):
            b=y-1.1+.72*j
            slab('Louvers',outline(b,.76 if j else .53),b,b+.18)
        if i%4==0: slab('Trim',outline(y,.34),y-.13,y+.05)
    # Slender mullions follow the changing section in four runs.
    for s in range(4):
        y0=roof*s/4;y1=roof*(s+1)/4
        for (a,b),(c,d) in zip(edges(outline(y0,.065)),edges(outline(y1,.065))):
            m=max(1,round(dist(c,d)/2.35))
            for k in range(m):
                u=k/m
                beam('Spandrel',(*(x+(z-x)*u for x,z in zip(a,b)),max(.01,y0)),(*(x+(z-x)*u for x,z in zip(c,d)),y1),.145,.16)
    loft('Louvers',[(roof,outline(roof,.67)),(h-1.1,outline(h,.78)),(h,outline(h,.05))])
    box('Spandrel',sign*19.7,0,3.3,31,0,roof-6)
    for j in range(-6,7):
        box('Trim',sign*21.36,2.39*j,.22,.17,0,roof-6)
    for y in heights[1:-2]:
        box('Louvers',sign*21.36,0,.22,31,y-.23,y)
    box('Trim',sign*19.7,0,3.59,31.5,roof-6,roof-5.3)
    export(name,origin,'The flat dark service blade with pale ribs is on the '+ ('+X' if sign==1 else '−X')+' long face, toward the other tower.')
