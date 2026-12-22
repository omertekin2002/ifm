"""Finans Caddesi 10, the three timber-screened restaurants along the north edge."""
from kit import *
from site_levels import base

m = Model("PavilionsNorth")
m.mat("Render", "Concrete", (156, 152, 153))
m.mat("Recess", "Wood", (91, 58, 40))
m.mat("Ceiling", "Metal", (62, 68, 65))
m.mat("Fascia", "Metal", (88, 94, 90))
m.mat("Timber", "Wood", (163, 92, 56))
F = footprints()
m.mat("Stripe", "Metal", (192, 193, 184))
m.mat("Frame", "Metal", (44, 48, 49))
m.mat("Glass", "Glass", (57, 81, 88), .16)
m.mat("Shade", "Glass", (41, 56, 61), .14)
m.mat("Roof", "Concrete", (103, 100, 98))
m.mat("Plant", "Metal", (180, 181, 176))

# Square up the traced chamfers under the eaves. Satellite-01 and west-07 put the
# roof centres ~12 m along the row from the concept plan, at a spacing of 34.5 m.
axis = Edge((-380,-64),(-379,-65))


def plan(a,b,c,d):
    return [axis.plan(u,-v) for u,v in rect(a,b,c,d)]


def restaurant(i):
    traced = F[f"Rec{i}"]
    u = [((x+380)-(z+64))/sqrt(2) for x,z in traced]
    middle = (min(u)+max(u))/2 + (13,12.6,11.9)[i-1]
    w = (max(u)-min(u))/2
    v = [((x+380)+(z+64))/sqrt(2) for x,z in traced]
    depth = max(v)-min(v)
    ring = plan(middle-w,middle+w,-84.2,-84.2+depth-1.1)
    A = edges(ring)
    front = nearest(A,*axis.plan(middle,85))
    low = min(base(*p,below=1.8) for p in ring)
    m.wall("Render",ring,low,0)
    m.flat("Render",ring,0)
    m.collider(ring,low,6.16)
    for e in A:
        end = e.L < 21
        n = 3 if end else 5
        # Four amber blades separate the three-light bays. The central light has a high transom.
        a,b = 1.27,e.L-1.27
        m.panel("Render",e,0,a,0,3.78)
        m.panel("Render",e,b,e.L,0,3.78)
        m.panel("Glass",e,a,b,0,3.78,-.28)
        for t in (a,b):
            m.fin("Frame",e,t,.105,0,3.78,-.28,.05)
        bounds = bays(e.L,(b-a)/n,a,b)
        for j,(p,q) in enumerate(zip(bounds,bounds[1:])):
            l,h = p+.18,q-1.10
            for k in range(4):
                t = h+.15+.24*k
                m.rib("Recess",e,t-.048,t+.048,0,3.55,-.28,.115,"lr")
                m.rib("Timber",e,t-.048,t+.048,0,3.55,.115,.18,"flr")
            for k in range(4):
                m.fin("Frame",e,l+(h-l)*k/3,.067,0,3.78,-.28,-.13)
            m.rib("Frame",e,l,h,2.54,2.61,-.28,-.17,"ftb")
            if e is front or not end:
                m.panel("Shade",e,l,h,2.61,3.49,-.225)
            if j>0: m.fin("Render",e,p,.17,0,3.78,-.28,-.035)
            if end and j==1:
                m.fin("Frame",e,(l+h)/2,.085,0,2.55,-.28,-.12)
                for sign in (-1,1):
                    t = (l+h)/2+sign*.115
                    m.fin("Stripe",e,t,.04,.88,1.48,-.15,-.06,"ktb")
        m.rib("Frame",e,a,b,3.51,3.78,-.29,.07,"fb")
        m.rib("Frame",e,a,b,0,.13,-.29,.07,"ft")
    # Horizontal ledges and alternating light/dark metal fascias, including soffits.
    m.moulding("Ceiling",ring,[(-.32,3.78),(1.68,3.78),(1.68,3.85)])
    m.moulding("Fascia",ring,[(1.68,3.85),(2.28,3.85),
                              (2.28,4.17),(.55,4.17)])
    for y in (3.885,4.03):
        m.wall("Stripe",offset(ring,2.32),y,y+.06)
    band = offset(ring,.55)
    for e in edges(band):
        m.panel("Shade",e,0,e.L,4.17,5.52)
        m.rib("Fascia",e,0,e.L,4.17,4.28,0,.22,"ft")
        for t in (0,e.L-.51):
            m.rib("Fascia",e,t,t+.51,4.17,5.52,0,.2,"flr")
        # Three rows of cells between four rails; some uprights of the middle row are shifted (west-18).
        n = round((e.L-1.15)/.47)
        for row in range(3):
            y = 4.31+.4*row
            for k in range(n+1):
                t = .575+(k+(.24 if row==1 and k%4<2 else 0))*(e.L-1.15)/n
                if t > e.L-.55: continue
                m.panel("Timber",e,t-.05,t+.05,y+.03,y+.37,.15)
        for y in (4.31,4.71,5.11,5.49):
            m.rib("Timber",e,.5,e.L-.5,y-.05,y+.05,.02,.19,"ftb")
    m.moulding("Fascia",ring,[(.52,5.52),(1.56,5.52),(1.56,5.72),(2.03,5.72),
                              (2.03,5.93),(2.56,5.93),(2.56,6.34),(1.35,6.34),(1.35,6.16)])
    m.flat("Roof",offset(ring,1.35),6.16)
    for e in A:
        # Folded joints in the two sheet-metal fascias.
        for t in bays(e.L,2.24):
            m.panel("Ceiling",e,t-.017,t+.017,5.93,6.34,2.61)
            m.panel("Ceiling",e,t-.017,t+.017,3.85,4.17,2.36)
    m.collider(offset(ring,2.56),5.93,6.16)
    m.collider(offset(ring,2.28),3.78,4.17)
    if i != 2:
        # The western plant compound is denser, with a row of smaller extract units.
        for j in range(4 if i==3 else 2):
            for k in range(2):
                u0,v0 = middle-4.5+5.1*k,-78.6+4.65*j
                machine = plan(u0,u0+3.65,v0,v0+2.65)
                m.prism("Plant",machine,6.16,7.41)
                for face in edges(machine):
                    m.panel("Fascia",face,.18,face.L-.18,6.3,7.2,.064)
                    for k0 in range(4):
                        m.panel("Stripe",face,.2,face.L-.2,6.42+.18*k0,6.47+.18*k0,.136)
                for dx in (1,2.65):
                    x,z = axis.plan(u0+dx,-v0-1.3)
                    m.flat("Frame",circle(x,z,.7,10),7.48)
                    m.flat("Plant",circle(x,z,.23,6),7.55)
        for u0 in (middle-5.35,middle+.16):
            m.prism("Stripe",plan(u0,u0+.52,-79,-60),6.16,6.7)
    return middle,w


units = [restaurant(i) for i in (1,2,3)]
for (u,w),(v,r) in zip(units,units[1:]):
    a,b = v+r+.09,u-w-.09
    cover = plan(a,b,-81,-56)
    m.prism("Fascia",cover,3.51,3.72,bottom=True,top_key="Roof")
    m.collider(cover,3.51,3.72)
    for x in bays(b-a,2.8)[1:-1]:
        x += a
        for z in (-80.7,-56.3):
            post = plan(x-.102,x+.102,z-.102,z+.102)
            m.prism("Fascia",post,base(*post[0],below=1.8),3.51,top=False)
            m.collider(post,base(*post[0],below=1.8),3.51)
        m.prism("Fascia",plan(x-.1,x+.1,-81,-56),3.28,3.51,top=False,bottom=True)
    for z in bays(25,1.5)[1:-1]:
        m.prism("Frame",plan(a,b,z-81.06,z-80.94),3.35,3.51,top=False,bottom=True)
    for z in bays(25,2.7)[1:-1]:
        m.prism("Fascia",plan(a,b,z-81.08,z-80.92),3.72,3.81)
m.export()
