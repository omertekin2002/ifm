"""The gated residential slab. Distances along F start at the mosque end of the road elevation."""
from ornament import *
from site_levels import base

F = Edge((389.6, 42), (311, 123))
# The two upper tiers bend back at the mosque end (east-04, east-17: eave through (408,22) and (392,41.6)).
G = Edge(F.plan(-28.9,-2.6), F.plan(0,0))
L, D = 114.7, 23.4
B = Edge(F.plan(L, -D), F.plan(0, -D))
levels = [11.3, 14.6, 18, 21.3, 24.6, 27.9, 31.2, 34.5, 37.8, 41.1, 44.4, 47.8]
m = Model("BlockA")
m.mat("White", "SmoothPlastic", (212,209,201))
m.mat("Taupe", "SmoothPlastic", (172,163,157))
m.mat("Wall", "Concrete", (152,142,137))
m.mat("Pier", "SmoothPlastic", (142,126,123))
m.mat("Eave", "Metal", (125,111,111))
m.mat("Slate", "Slate", (70,78,86))
m.mat("Glass", "Glass", (49,74,84), .18)
m.mat("Dark", "Metal", (50,52,53))
m.mat("Clear", "Glass", (158,184,183), .12, .62, shadow=False)


def plan(a,b,d,h,e=F):
    return [e.plan(a,d),e.plan(b,d),e.plan(b,h),e.plan(a,h)]


m.mat("Recess","Concrete",(104,96,89))
m.mat("Shop","Glass",(69,84,89),.14)
m.mat("Blue","Glass",(84,125,149),.23)
m.mat("Joint","SmoothPlastic",(131,123,115))
m.mat("Screen","SmoothPlastic",(198,181,154))
m.mat("Gold","SmoothPlastic",(178,144,104))
m.mat("Marble","Marble",(42,41,43))
m.mat("Bronze","Metal",(122,106,92))
m.mat("Paving","Pavement",(198,189,176))
m.mat("Roof","Concrete",(156,154,149))
m.mat("Solar","Glass",(36,50,61),.15)
m.mat("Plaster","Concrete",(203,197,188))
m.mat("Leaf","LeafyGrass",(87,108,59))


def guard(path,y,panes=True):
    """Frameless glass, with a thin channel top and a shadow at each vertical joint."""
    for a,b in zip(path,path[1:]):
        e=Edge(a,b)
        m.panel("Clear",e,0,e.L,y,y+1.07)
        m.panel("Clear",e.flip(),0,e.L,y,y+1.07)
        m.rib("Joint",e,0,e.L,y+1.04,y+1.085,-.035,.035,"ftk")
        if panes:
            for t in bays(e.L,1.65)[1:-1]:
                m.panel("Joint",e,t-.012,t+.012,y,y+1.04,.035)


def tray(e,a,b,y,d,k,thick=.83,turn=False):
    # The corner tray continues down the gable as one L-shaped slab.
    path=[e.plan(a,-2.65),e.plan(a,d),e.plan(b,d),e.plan(b,-2.65)]
    if turn:
        path=[e.plan(1.66,-9.95),e.plan(a,-9.95),*path[1:],e.plan(1.66,-2.65)]
    m.prism(k,path,y-thick,y)
    m.flat("Recess",path,y-thick,False)
    guard(path[:-1] if turn else path,y)
    for t in bays(b-a,2.7)[1:-1]:
        m.panel("Joint",e,a+t-.012,a+t+.012,y-thick,y,d+.04)


def apartments(e):
    # Five modules per field, groups of narrow punched lights and wider sliding doors.
    for a,b,n in [(1.6,44,5),(45.6,69.1,3),(70.7,L-1.6,5)]:
        middle=n==3
        starts=([24.3] if middle else [6.5]+levels[:4])+levels[4 if not middle else 5:]
        spans=[]
        for i in range(n):
            p=(b-a)/n
            u=a+i*p
            pattern=[(.42,1.5),(2.02,3.9),(4.4,5.6),(6.65,7.62)]
            if (i%2==0) != (e is F): pattern=[(8-v,8-u) for u,v in pattern[::-1]]
            spans.extend((u+l*p/8,u+r*p/8) for l,r in pattern)
        rows=[(y+.05,h-.42) for y,h in zip(starts,starts[1:]+[51])]
        k=1 if middle else 5
        m.windows(e,"Wall","Glass",spans,rows[:k],-2.6,.23,a,b,starts[0],starts[k])
        wide=[]
        for i in range(n*2):
            q=(b-a)/n/2; u=a+i*q
            wide+=[(u+.35,u+q*.62),(u+q*.62+.42,u+q-.12)]
        m.windows(e,"Wall","Glass",wide,rows[k:],-2.6,.23,a,b,starts[k],51)
        for l,r in wide:
            if r-l>1.6: m.panel("Dark",e,(l+r)/2-.04,(l+r)/2+.04,starts[k],51,-2.76)
        for l,r in spans:
            if r-l>1.45:
                m.panel("Dark",e,(l+r)/2-.04,(l+r)/2+.04,starts[0],starts[k],-2.75)
            m.panel("Recess",e,l-.17,l-.14,starts[0],starts[k],-2.55)
    for c in (44.8,69.9):
        m.fin("Pier",e,c,1.6,5.1,51,-3,.58,"b")
        for y in levels: m.panel("Recess",e,c-.8,c+.8,y,y+.042,.63)
    # Alternating lengths at the corners. The upper bands continue over the portal.
    for i,y in enumerate(levels):
        color="Taupe" if i%3==1 else "White"               # counted on Street View: white, mauve, white from the bottom
        d=[-.22,-.6,.48,-.08,.33,-.46,.14][i%7]
        for mirror in (False,True):
            ne=(e is F)!=mirror
            start=(-.7+d if ne else 1.56)
            ranges=[
                [(start,18.2),(19.1,26),(27,43.96)],
                [(8,15.7),(19.1,26),(27.6,34.1),(38,43.96)],
                [(start,18.2),(19.1,26),(27,43.96)],
                [(start,18.2),(19.1,26),(27,43.96)],
                [(8,15.7),(19.1,26),(27.6,34.1),(38,43.96)]]
            for u,v in (ranges[i] if i<5 else [(start,43.96)]):
                a,b=(L-v,L-u) if mirror else (u,v)
                tint="Taupe" if i<5 and (i in (1,4) or u==19.1) else color
                front=d if i>=5 else (.45 if u==19.1 else -.25)
                if ne and u==start and mirror:
                    # Courtyard half of the pointed end stack stops at the glass slot.
                    path=[e.plan(b,-10.95),e.plan(113.04,-10.95),e.plan(113.04,-2.67),
                          e.plan(a,-2.67),e.plan(a,front),e.plan(b,front)]
                    m.prism(tint,path,y-1.05,y)
                    m.flat("Recess",path,y-1.05,False)
                    guard(path[3:]+path[:2],y)
                else:
                    end=ne and u==start
                    tray(e,a,b,y,front,tint,1.2 if i<5 and tint=="Taupe" else 1.05,end)
            if ne and i in (1,4):
                g=Edge(F.plan(1.6,-D+2.6),F.plan(1.6,-2.6))
                u,v=(g.L-7.35,g.L+.07) if e is F else (.5,8.35)
                tray(g,u,v,y,1.35,"Taupe")
        if i>=5: tray(e,45.64,69.06,y,d-.06,color,1.05)


def gables():
    sw=Edge(F.plan(L-1.6,-2.6),F.plan(L-1.6,-D+2.6))
    ne=Edge(F.plan(1.6,-D+2.6),F.plan(1.6,-2.6))
    # Deep blue continuous slot between the two banks of projecting balconies.
    for a,b in [(0,8.35),(8.35,10.85),(10.85,ne.L)]:
        if a==8.35: curtain(m,ne,"Blue","Dark",a,b,6.5,51,0,1.2,1.65)
        else:
            m.windows(ne,"Wall","Glass",[(a+.55,a+2.6),(b-3.4,b-2.2),(b-1.95,b-.6)],
                      [(l+.07,h-.36) for l,h in zip([6.5]+levels,levels+[51])],0,.26,a,b,6.5,51)
    m.fin("Pier",ne,.22,.44,6.5,51,0,1.24)
    # Looking at the west gable, t runs from the motorway to the court.
    m.windows(sw,"Wall","Blue",[(3.35,6.85),(11.25,15.45)],[(7.1,8.9),(10.35,12.2)],0,.32,
              y0=6.5,y1=13.1,bars=("Dark",.07,.1,[.25,.5,.75],[]))
    for y,k in ((9.2,"White"),(12.55,"Taupe")): m.rib(k,sw,-.1,sw.L+.1,y,y+.75,0,.34)
    for a,b in [(0,2.05),(4.25,4.8),(8.15,9.35),(11.6,12.15),(16.95,17.3)]:
        m.rib("Wall",sw,a,b,13.1,51,0,1.52,"flrb")
        for y in levels[1:]: m.panel("Joint",sw,a,b,y,y+.035,1.57)
    for a,b,n in [(4.8,8.15,3),(12.15,16.95,5)]:
        curtain(m,sw,"Blue","Dark",a,b,13.1,51,0,(b-a)/n,1.55)
    for a,b in [(2.05,4.25),(9.35,11.6),(17.3,sw.L+2.45)]:
        curtain(m,sw,"Glass","Dark",a,min(b,sw.L),13.1,51,0,1.2,3.3)
        for i,y in enumerate(levels[1:]):
            dist=1.62 if b<sw.L else 2.4+.55*sin(i*1.65)
            path=[sw.plan(a+.04,0),sw.plan(a+.04,dist),sw.plan(b-.04,dist),sw.plan(b-.04,0)]
            m.prism("White",path,y-.84,y,bottom=True)
            guard(path,y)


def upper():
    for e in (F,B): apartments(e)
    gables()
    for a,b in [(1.6,50.4),(64.3,L-1.6)]:
        m.collider(plan(a,b,-2.6,-D+2.6),.6,51)
    m.collider(plan(50.4,64.3,-2.6,-D+2.6),17.6,51)
    m.prism("Eave",plan(-1.55,L+1,1,-D-1),51,52.7,bottom=True,top_key="Roof")


def grille(origin,right,up,outline,pitch,width,key="Screen"):
    """Pattern 5, Süleymaniye fountain. Clip the three families of straps to the mitres
    in the plane of the reveal. The hexagonal construction grid is from the detail sheet."""
    U,V=np.array(right),np.array(up)
    normal=np.cross(U,V)
    origin=np.array(origin)
    def place(pt,d):
        return tuple(origin+U*pt[0]+V*pt[1]+d*normal)
    m.quad("Slate" if key=="Screen" else "Recess",*(place(p,0) for p in outline))
    W,H=max(x for x,y in outline),max(y for x,y in outline)
    def line(a,b,layer):
        x,y=a
        s,t=b[0]-x,b[1]-y
        r=width*.5/hypot(s,t)
        poly=[(x+t*r,y-s*r),(x+s+t*r,y+t-s*r),(x+s-t*r,y+t+s*r),(x-t*r,y+s*r)]
        for (x0,y0),(x1,y1) in zip(outline,outline[1:]+outline[:1]):
            def cross(p): return (p[1]-y0)*(x1-x0)-(p[0]-x0)*(y1-y0)
            new=[]
            for p,q in zip(poly,poly[1:]+poly[:1]):
                u,v=cross(p),cross(q)
                if u>=0: new.append(p)
                if (u<0)!=(v<0):
                    new.append(tuple(i+(j-i)*u/(u-v) for i,j in zip(p,q)))
            poly=new
            if len(poly)<3: return
        pts=[place(p,.052+layer*.033) for p in poly]
        for i in range(2,len(pts)): m.tri(key,pts[0],pts[i-1],pts[i])
    dx=pitch*sqrt(3)/2
    for i in range(-1,ceil(W/dx)+2):
        for j in range(-1,ceil(H/pitch)+2):
            ox,oy=i*dx,(j+.5*(i%2))*pitch
            for k in range(6):
                c,s=cos(k*pi/3)*pitch,sin(k*pi/3)*pitch
                def pt(u,v): return (ox+c*u-s*v,oy+s*u+c*v)
                if k<3:
                    line(pt(0,0),pt(.8660254,.5),0)
                    line(pt(1/sqrt(3),0),pt(.5/sqrt(3),.5),1)
                for sign in (-1,1):
                    line(pt(.235,.136*sign),pt(.5,-.134*sign),2)


def gate():
    # The two mitred mouths meet the same clear 13.9 m passage. No solid spans it below 17.6.
    for e,low in [(F,-5.7),(B,0)]:
        for a,b in [(45.6,47.2),(67.5,69.1)]:
            m.rib("Slate",e,a,b,low,24.3,-2.6,.18,"flrbt")
            for y in np.arange(low+1.4,24,1.4): m.panel("Dark",e,a,b,y,y+.025,.22)
        m.rib("Slate",e,47.2,67.5,22,24.3,-2.6,.18,"ftb")
        for t in bays(20.3,1.5)[1:-1]: m.panel("Dark",e,t+47.2,t+47.23,22,24.3,.22)
        for a,b in [(47.2,50.4),(67.5,64.3)]:
            side=Edge(e.plan(a,.18),e.plan(b,-2.2))
            if a>b: side=side.flip()
            h0,h1=(22-low,17.6-low) if a<b else (17.6-low,22-low)
            grille(side.at(side.L,low),(-side.u[0],0,-side.u[1]),(0,1,0),
                   [(0,0),(side.L,0),(side.L,h0),(0,h1)],3.7,.25)
        # At the head take local +x along the opening and +y up the sloping face.
        length=hypot(4.4,2.38)
        grille(e.at(67.5,17.6,-2.2),(-e.u[0],0,-e.u[1]),
               (2.38*e.n[0]/length,4.4/length,2.38*e.n[1]/length),
               [(3.2,0),(17.1,0),(20.3,length),(0,length)],3.7,.25)
        # Dark inner reveal before the warmer panels. Solid backing closes the spandrel.
        m.rib("Slate",e,45.6,69.1,17.6,24.3,-3.65,-2.2,"bt")
        for a,b in [(45.6,50.4),(64.3,69.1)]:
            m.rib("Slate",e,a,b,low,17.6,-3.65,-2.2,"lr")
    for t in (50.4,64.3):
        edge=Edge(F.plan(t,-D+3.65),F.plan(t,-3.65))
        if t<60: edge=edge.flip()
        curtain(m,edge,"Shop","Bronze",0,edge.L,.6,4.4,0,1.42,2.7)
        m.rib("Bronze",edge,0,edge.L,4.25,4.5,0,.16)
        grille(edge.at(edge.L,4.5),(-edge.u[0],0,-edge.u[1]),(0,1,0),
               [(0,0),(edge.L,0),(edge.L,13.1),(0,13.1)],3.7,.19,"Gold")
        for t0 in (3.7,edge.L-3.7):
            for u in (-1.3,0,1.3):
                m.fin("Bronze",edge,t0+u,.11,.6,3.8,0,.15)
            m.rib("Bronze",edge,t0-1.35,t0+1.35,3.7,3.85,0,.15)
    grille(F.at(64.3,17.6,-D+3.65),(-F.u[0],0,-F.u[1]),(F.n[0],0,F.n[1]),
           [(0,0),(13.9,0),(13.9,D-7.3),(0,D-7.3)],3.7,.19,"Gold")
    # White bridge and its gentle ramp down into the courtyard.
    bridge=plan(50.38,64.32,-2.2,-D+2.2)
    m.prism("White",bridge,-1.4,.6,bottom=True,top_key="Paving")
    m.collider(bridge,-1.4,.6)
    guard([F.plan(50.4,-2.28),F.plan(64.3,-2.28)],.6)
    m.collider(plan(50.4,64.3,-2.2,-2.38),.6,1.66)
    m.loft("Paving",[(-.05,plan(50.4,64.3,-D-4.6,-D+2.25)),(.6,plan(50.4,64.3,-D+2.16,-D+2.25))])
    for i in range(7):
        m.collider(plan(50.4,64.3,-D+2.2-i,-D+1.2-i),-.2,.57-.09*i)


def frieze5(e,a,b,y,d):
    grille(e.at(b,y,d),(-e.u[0],0,-e.u[1]),(0,1,0),
           [(0,0),(b-a,0),(b-a,.85),(0,.85)],1.08,.055)


def shops(e,a,b,intervals,y0=.6,y1=5.1,d=-2.6):
    for l,r in intervals:
        curtain(m,e,"Shop","Dark",l,r,y0,y1-.85,d,(r-l)/6,3.35)
        frieze5(e,l,r,y1-.85,d)
        m.rib("Bronze",e,l,r,y1-1,y1-.82,d,d+.13)
        for t in (l+.13,r-.13): m.fin("Bronze",e,t,.1,y0,y1-.91,d,d+.1)
    for (_,l),(r,_) in zip([(0,a)]+intervals,intervals+[(b,0)]):
        if r<=l: continue
        m.rib("Recess",e,l,r,y0,y1,d,d+.15,"flr")
        for t in bays(r-l,.37)[:-1]:
            m.fin("Taupe",e,l+t+.15,.17,y0,y1,d+.15,d+.47)


def band(e,a,b,lo,hi,back,front,key="White",glass=True):
    m.rib(key,e,a,b,lo,hi,back,front)
    for t in bays(b-a,2.55)[1:-1]:
        m.panel("Joint" if key=="White" else "Recess",e,t+a,t+a+.033,lo,hi,front+.042)
        spot=plan(t+a-.105,t+a+.105,front-.68,front-.9,e)
        m.flat("Dark",spot,lo-.045,False)
    if glass: guard([e.plan(a,front-.09),e.plan(b,front-.09)],hi)


def podium():
    # Shops on both sides. The end bay nearest the mosque is glazed around the corner.
    intervals=[(1.6,5.62),(7.2,13.9),(15.3,21.9),(23.1,30.2),(31.8,37.5),(39.5,44.4)]
    for e in (F,B):
        for a,b,spans in [(1.6,45.6,intervals),(69.1,L-1.6,[(L-r,L-l) for l,r in intervals[::-1]])]:
            shops(e,a,b,spans,.6 if e is F else -.15)
            band(e,a,b,5.38,6.5,-3,1.15,"Pier")
            m.extrude("Pier",e,(a+b)/2,[(-2.95,4.94),(1.15,5.38),(-2.95,5.46)],b-a)
            m.collider(plan(a,b,-2.6,-11.75,e),-.15,6.5)
    for sw in (False,True):
        e=Edge(F.plan(L-1.6,-2.6),F.plan(L-1.6,-D+2.6)) if sw else Edge(F.plan(1.6,-D+2.6),F.plan(1.6,-2.6))
        shops(e,0,e.L,[(.9,5.3),(6.8,11.9),(13.4,17.6)],-.12,5.1,0)
        band(e,-1.2 if sw else -3.75,e.L+(2.3 if sw else 3.75),5.1,6.5,-.38,2.1 if sw else 3.04,"Pier")
    # Passage below the bridge and the two white ledges step back above the garage.
    for e,a,b,spots in [(F,0,45.6,None),(F,69.1,113.1,None),(G,0,G.L,[2.9,9.4,16.2,23.1])]:
        band(e,a,b,-1.4,.6,-3,1.73)
        p=(b-a)/7 if e is F else 6.8
        for c in spots or [a+(i+.5)*p for i in range(7)]:
            l,h=max(a,c-p/2),min(b,c+p/2)
            if e is G: l,h=[(0,6.15),(6.15,12.8),(12.8,19.65),(19.65,G.L)][spots.index(c)]
            left,right=c-1.2,c+1.2
            m.windows(e,"Plaster","Shop",[(left,right)],[(-5.84,-1.4)],.13,.36,l,h,-5.9,-1.4)
            frieze5(e,left,right,-2.28,-.15)
            m.fin("Dark",e,c,.063,-5.9,-2.25,-.23,-.13)
            for t in (c-1.75,c-2.45,c+1.75,c+2.45,c+3.1):
                if l+.2<t<h-.1: m.fin("Joint",e,t,.33,-5.9,-1.4,.13,.31)
    curtain(m,F,"Shop","Bronze",50.4,64.3,-5.7,-1.4,-2.36,1.5,2.3)
    for t in [53,61.7]: m.fin("White",F,t,.72,-5.7,-1.4,-2.36,-2.14)
    band(F,-28.4,32,-7.1,-5.9,-2.65,2.22)
    band(F,82,111.2,-7.1,-5.9,-2.65,2.22)
    band(F,32,82,-7,-5.7,-3.2,6.35)
    m.collider(plan(32,82,-2.6,6.35),-7,-5.7)
    for a,b,n in [(-6.4,38.6,6),(76,111.2,5)]:
        p=(b-a)/n
        for i in range(n):
            l=a+i*p
            low=min(base(*F.plan(t)) for t in (l,l+p))
            x,z=l+1.95,l+p-1.95
            m.windows(F,"Plaster","Recess",[(x,z)],[(low,-7.14)],.38,.52,l,l+p,low,-7)
            for y in np.arange(low+.14,-7.2,.24): m.rib("Recess",F,x,z,y,y+.12,-.14,.013,"ftb")
            for t in (l+.7,l+1.48,l+p-.89): m.fin("Joint",F,t,.33,low,-7,.38,.56)
            m.collider(plan(l,l+p,.2,-D+2.6),low,-.08)
    for a,b in [(38.6,50.1),(64.6,76)]:
        m.rib("Marble",F,a,b,-16,-7,-2.55,.48,"flr")
        for t in bays(b-a,1.8)[1:-1]: m.panel("Dark",F,a+t,a+t+.03,-14,-7,.53)
    curtain(m,F,"Shop","Dark",50.1,64.6,-15,-7,-2.51,1.34,2.31)
    revolving(m,F,57.35,-13.2,-2.34,1.78,3.78,glass="Shop")
    m.collider(plan(38.6,76,-2.51,-D+2.6),-16,-.08)
    m.collider(plan(38.6,50.1,.48,-2.51),-16,-7)
    m.collider(plan(64.6,76,.48,-2.51),-16,-7)
    for t in (37.6,44.5,53.5,61.3,69.4,78):
        x,z=F.plan(t,4.4)
        low=base(x,z)-1.5
        m.wall("White",circle(x,z,.85,28),low,-7)
        m.collider(obb(x,z,1.53,1.53),low,-7)
    # Close the podium behind the roadside skin and join the garden to the mosque terrace.
    garden=[G.plan(0,-.6),(396.6,17.4),F.plan(-22.5,-D+2.6),F.plan(1.55,-D+2.6),F.plan(1.55,-.87),G.plan(G.L,-.6)]
    m.prism("White",garden,-18,.49,top_key="Paving")
    m.collider([G.plan(0,0),(396.6,17.4),F.plan(1.55,-13),F.plan(1.55,0)],-18,.49)
    m.collider([(396.6,17.4),F.plan(-22.5,-D+2.6),F.plan(1.55,-D+2.6),F.plan(1.55,-13)],-18,.49)
    side=Edge((396.6,17.4),G.plan(0,-.6)) if Edge((396.6,17.4),G.plan(0,-.6)).n[1]<0 else Edge(G.plan(0,-.6),(396.6,17.4))
    for t in bays(side.L,1.6)[1:-1]: m.panel("Joint",side,t-.016,t+.016,-18,.49,.045)
    for y in range(-17,0): m.panel("Joint",side,0,side.L,y,y+.03,.05)
    guard([F.plan(-22.5,-D+2.7),F.plan(1.55,-D+2.7)],.49)
    # Roof garden: long beds, clipped hedge and loose shrubs that show over the white band.
    bed=[G.plan(1.2,-3),G.plan(1.2,-9),G.plan(G.L-3.5,-9),G.plan(G.L-3.5,-3)]
    m.prism("White",bed,.48,.95); m.prism("Leaf",offset(bed,-.2),.95,1.15)
    dice=random.Random(5)
    for i in range(30):
        x,z=G.plan(2+i*.83,-3.6-dice.random()*4.6)
        r,h=.55+dice.random()*.55,.9+dice.random()*1.3
        m.lathe("Leaf",x,z,[(r*.6,1.1),(r,1.1+h*.45),(r*.62,1.1+h*.85),(.02,1.1+h)],7,dice.random())
    m.panel("White",B,0,L,-18,-.16,-2.6)

    for a,b in [(0,45.6),(69.1,113.1)]:
        m.collider(plan(a,b,-2.6,1.73),-1.4,.6)
    for a,b in [(45.6,50.4),(64.3,69.1)]:
        m.collider(plan(a,b,-2.55,-D+2.55),-5.7,24.3)
    # Recessed closure behind the stepped roller shutters, plus the sheltered forecourt.
    m.wall("Recess",plan(0,112.9,-2.83,-D+3),-17.9,-.18)
    m.prism("White",plan(33,81,-2.65,7.3),-17.5,-13.2,top_key="Paving")
    m.collider(plan(33,81,-2.65,7.3),-17.5,-13.2)
    for x in [39.8,74.2]:
        m.prism("Marble",plan(x-1.24,x+1.24,.84,4.72),-13.3,-12.55)
        m.prism("Leaf",plan(x-1.08,x+1.08,1,4.56),-12.55,-11.89)
    vents()


def vents():
    """Louvred garage block in front of the garden wing. Its face continues the mosque's front line:
    (412.4,23.3) to (404.5,47.4), crossed from east-04 and east-17; openings read on that plane."""
    e=Edge((412.4,23.3),(404.5,47.4)); L=e.L
    low=min(base(*e.p),base(*e.q))-.6
    back=[F.plan(-6.4,.3),F.plan(-28.4,.3)]
    ring=[e.p,e.q,*back]
    m.windows(e,"Plaster","Dark",[(.85,6.6),(9.2,11.8),(14.3,17.2),(21.6,23.5)],[(low,-8.1)],-.12,.55,0,L,low,-8)
    for l,r in [(.85,6.6),(9.2,11.8),(14.3,17.2),(21.6,23.5)]:
        for y in np.arange(low+1,-8.2,.19): m.rib("Dark",e,l,r,y,y+.085,-.67,-.5,"ftb")
        for t in bays(r-l,1.45)[1:-1]:
            m.tube("Dark",[e.at(l+t,low,-.4),e.at(l+t,-8.1,-.4)],.075,6,False)
        for t in (l-.22,r+.22): m.fin("Plaster",e,t,.44,low,-8.05,-.12,.08)
    for t in (7.85,13.05,18.6,20.2): m.fin("Plaster",e,t,.5,low,-8.05,-.12,.03)
    # Deep plain parapet all round; the terrace behind it lies one metre down.
    rim=ccw(ring)
    m.wall("White",rim,-8.05,-5.97)
    m.moulding("White",rim,[(0,-5.97),(-.35,-5.97),(-.35,-7)])
    m.flat("Roof",offset(rim,-.3),-7)
    m.flat("White",rim,-8.05,False)
    for q in edges(rim):
        for t in bays(q.L,3.1)[1:-1]: m.panel("Joint",q,t-.016,t+.016,-8.05,-5.97,.045)
    end=Edge(e.q,back[0])
    m.panel("Plaster",end,0,end.L,low,-8.05,-.12)
    for t in bays(end.L,1.9)[1:-1]: m.fin("Joint",end,t,.33,low,-8.05,-.12,.06)
    m.panel("Dark",end,end.L-4.6,end.L-1.2,low,-9.6,-.06)
    close=Edge(back[1],e.p)
    m.panel("White",close,0,close.L,low,-8.05)
    m.collider(ring,low,-7); m.collider(plan(0,L,0,-.35,e),-7,-5.97)
    # Pit with three rows of four extract fans (satellite, centred on (406, 35)).
    for i in range(4):
        for j in range(3):
            x,z=e.plan(9.4+i*2.42,-2.1-j*2.35)
            if j==2 and i==0: continue
            m.prism("Joint",obb(x,z,2.1,2.1,degrees(atan2(e.u[1],e.u[0]))),-7,-6.35)
            m.wall("Dark",circle(x,z,.92,16),-6.35,-6.05); m.flat("Dark",circle(x,z,.92,16),-6.12)
            for k in range(6):
                u=k*tau/6; m.flat("Roof",obb(x+.46*cos(u),z+.46*sin(u),.7,.18,degrees(u)+18),-6.06)


def west_corner():
    # Ray intersection of east-15 with sw-east-10: eave tips (277,121), (310,123).
    # Carry the obliquity through the last wing only; the gate stays square to the spine.
    def shear(x,z):
        t=(x-F.p[0])*F.u[0]+(z-F.p[1])*F.u[1]
        depth=-((x-F.p[0])*F.n[0]+(z-F.p[1])*F.n[1])
        dt=max(0,min(1,(t-76)/37.1))*.824*max(0,depth-2.6)
        return x+F.u[0]*dt,z+F.u[1]*dt
    def point(p):
        x,z=shear(p[0],p[2])
        return x,p[1],z
    for key,faces in m.tris.items():
        m.tris[key]=[tuple(map(point,tri)) for tri in faces]
    for c in m.colliders:
        c["ring"]=[list(shear(*v)) for v in c["ring"]]
    # The deck projects past the angled west gable, to the B/C forecourt on columns.
    front=[F.plan(112.8,1.75),(289.4,127.6),(277.1,117.0),(284.1,110.1),(301,106)]
    m.prism("Eave",front,-2.17,.52,bottom=True,top_key="Paving")
    m.collider(front,-2.17,.52)
    guard(front[:3],.52)
    for p,q in zip(front,front[1:3]):
        e=Edge(p,q)
        for t in bays(e.L,2.7)[1:-1]: m.panel("Dark",e,t-.02,t+.02,-2.17,.52,.045)
        for t in bays(e.L,2.2)[1:-1]:
            m.flat("Dark",plan(t-.085,t+.085,-.8,-1,e),-2.21,False)
    wall=[F.plan(111.2,.38),(291.8,122.8),(282.1,113.8),(287,106)]
    for i,(p,q) in enumerate(zip(wall,wall[1:])):
        e=Edge(p,q)
        shops(e,0,e.L,[(1.9,e.L/2-1.25),(e.L/2+1.25,e.L-1.9)],-8.55,-2.15,0)
        m.rib("White",e,0,e.L,-11,-8.55,-1,.2)
        m.collider(plan(0,e.L,-2.1,.1,e),-11,-2.17)
        if i==1:
            for t in (3.52,9.45):
                for dt in (-1.35,0,1.35): m.fin("Bronze",e,t+dt,.14,-7.15,-3.86,0,.13)
                m.rib("Bronze",e,t-1.4,t+1.4,-3.86,-3.61,0,.14)
    m.rib("White",F,111.2,113.1,-10.7,-1.4,-4,.22)
    m.collider([shear(*p) for p in plan(-1.55,L+1,1,-D-1)],51,52.7)


def roof():
    # The upper slab falls slightly away from the ridge. The southwest end of the slab
    # and the apartment wing beneath follow the oblique line of the glazed gable.
    rim=plan(-1.55,L+1,1,-D-1)
    m.moulding("Taupe",rim,[(0,52.7),(0,53.06),(-.35,53.06),(-.35,52.7)])
    for e in edges(rim):
        for t in bays(e.L,2.6)[1:-1]:
            m.panel("Recess",e,t-.018,t+.018,51.1,52.7,.038)
    def top(t,d):
        return 60.46-.032*abs(56-t)-.038*abs(d+D/2)
    def point(t,d,diff=0):
        return F.at(t,top(t,d)+diff,d)
    # Leave an actual opening above the steel trusses visible from the courtyard.
    ts=[9.8,19.6,31.1,56,89,108,117.9]
    ds=[-D+.85,-19.6,-D/2,-5,-.85]
    for i,(a,b) in enumerate(zip(ts,ts[1:])):
        for j,(l,r) in enumerate(zip(ds,ds[1:])):
            opening=(i==1 and j in (1,2))
            p=[(a,l),(a,r),(b,r),(b,l)]
            if opening:
                m.quad("Clear",*(point(t,d,-.2) for t,d in p))
                m.quad("Clear",*(point(t,d,-.2) for t,d in p[::-1]))
                continue
            m.quad("Roof",*(point(t,d) for t,d in p[::-1]))
            m.quad("Recess",*(point(t,d,-1.08) for t,d in p))
            for k,((t,d),(u,v)) in enumerate(zip(p,p[1:]+p[:1])):
                if (k==0 and (i==0 or (i==2 and j in (1,2)))) or (k==2 and (i==5 or (i==0 and j in (1,2)))) or (k==1 and (j==3 or (j==0 and i==1))) or (k==3 and (j==0 or (j==3 and i==1))):
                    m.quad("Pier",point(t,d),point(t,d,-1.08),point(u,v,-1.08),point(u,v))
    m.collider(plan(9.8,117.9,-D+.85,-.85),57.98,59.48)
    for a,b in [(13.4,19.55),(31.15,110.4)]:
        ring=plan(a,b,-4.94,-D+4.94)
        m.wall("Dark",offset(ring,-.5),52.7,58.41)
        for e in edges(ring):
            curtain(m,e,"Glass","Bronze",0,e.L,52.7,58.55,0,1.92,2.3)
            n=max(1,round(e.L/8.1))
            for i in range(n):
                l,r=i*e.L/n,(i+1)*e.L/n
                if n<=2 or i not in (3,4,5,6):
                    for y in np.arange(52.91,58.1,.19):
                        m.rib("Eave",e,l,r,y,y+.089,0,.31,"ftb")
                m.fin("Pier",e,l,.22,52.7,58.7,0,.46)
        m.collider(ring,52.7,58.45)
    for d in (-4.3,-D+4.3):
        for t in np.linspace(15,111,13):
            m.prism("Pier",plan(t-.23,t+.23,d-.23,d+.23),52.7,top(t,d)-.99)
        for t in np.linspace(19.6,31.1,5):
            m.beam("Joint",F.at(t,52.7,d),point(t,d,-.4),.16)
        for y in (57.28,58.27):
            m.beam("Dark",F.at(19.4,y,d),F.at(31.35,y,d),.11)
    for t in np.linspace(19.6,31.1,6):
        m.beam("Joint",point(t,-4.2,-.52),point(t,-D+4.2,-.52),.21)
    for t in (19.6,23.4,27.25):
        m.beam("Eave",point(t,-19.6,-.54),point(t+3.85,-5,-.54),.12)
    # Three rafts on the south-facing roof and two pairs of rooftop chillers (satellite).
    for start in (56.6,66.3,76):
        for i in range(5):
            for j in range(5):
                t,d=start+i*1.68,-3.3-j*1.23
                p=[point(t,d,.14),point(t+1.57,d,.14),point(t+1.57,d-1.13,.39),point(t,d-1.13,.39)]
                m.quad("Solar",*p[::-1])
                m.quad("Joint",*p)
                if j in (0,4): m.prism("Dark",plan(t+.28,t+1.3,d-.44,d-.65),top(t,d)-.3,top(t,d)+.23)
    for d in (-4.6,-15.8):
        for t in (36,40.55):
            h=top(t,d)
            m.prism("Joint",plan(t,t+4.1,d,d-2.55),h-.12,h+1.12)
            for i in (1.09,3.02):
                x,z=F.plan(t+i,d-1.26)
                m.prism("Dark",circle(x,z,.78,16),h+1.12,h+1.2)
                for k in range(7):
                    ang=k*tau/7
                    m.flat("Roof",obb(x+.39*cos(ang),z+.39*sin(ang),.69,.16,degrees(ang)+19),h+1.25)
    for i in range(7):
        for d in (-2.8,-13.1):
            m.prism("Joint",plan(1.5+i,2+i,d,d-7.22),52.7,53.46)


def build():
    upper()
    gate()
    podium()
    roof()
    west_corner()
    m.export()


if __name__=="__main__": build()
