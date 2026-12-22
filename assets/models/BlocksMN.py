"""East end of the campus. M and N wrap the stepped terraces over the lowest part of the ring road."""
from ornament import *
from site_levels import base

m = Model("BlocksMN")
m.mat("White","SmoothPlastic",(213,210,202))
m.mat("Mauve","SmoothPlastic",(102,92,95))
m.mat("Eave","Metal",(97,91,93))
m.mat("Dark","Metal",(53,49,51))
m.mat("Glass","Glass",(98,136,155),.2)
m.mat("Green","Glass",(88,138,143),.22)
m.mat("Paving","Pavement",(164,146,129))
m.mat("Clear","Glass",(168,190,190),.12,.74,shadow=False)
R = Edge((375.1,-123.2),(436.1,-145.5))
S = Edge((476.9,-93.9),(439.3,-31.9))
T = Edge((459.6,-141.8),S.p)
N = [T.p,S.p,S.q,S.plan(S.L,-24), (455.1,-95.5),(441.3,-135.4)]
M = [R.p,R.q,R.plan(R.L,-20),R.plan(0,-20)]
entrance = Edge((448,-33),(431.4,-15.8))


def strip(e,a,b,d,h):
    return [e.plan(a,d),e.plan(b,d),e.plan(b,h),e.plan(a,h)]


def arc(r,n=64):
    return [(457+r*cos(a),-120+r*sin(a)) for a in np.linspace(radians(-110),radians(31),n+1)]


m.mat("Joint","SmoothPlastic",(166,163,158))
m.mat("Shadow","Concrete",(97,88,88))
m.mat("Louvre","Metal",(124,116,110))
m.mat("Shop","Glass",(62,79,84),.13)
m.mat("Slit","Glass",(74,92,98),.18)
m.mat("Trim","Metal",(82,87,88))
m.mat("Mask","SmoothPlastic",(185,182,174))
m.mat("Roof","Concrete",(163,159,155))
m.mat("Solar","Glass",(35,47,62),.16)
m.mat("Bronze","Metal",(127,104,87))
m.mat("Red","Metal",(151,51,43))
m.mat("Leaf","LeafyGrass",(93,109,62))


def seam(e,a,b,y0,y1,d,pt=1.5,py=4.1,k="Joint"):
    for t in bays(b-a,pt)[1:-1]: m.panel(k,e,a+t-.016,a+t+.016,y0,y1,d+.045)
    for y in bays(y1-y0,py)[1:-1]: m.panel(k,e,a,b,y0+y-.02,y0+y+.02,d+.05)


def rail(path,y):
    for p,q in zip(path,path[1:]):
        e=Edge(p,q)
        m.panel("Clear",e,0,e.L,y,y+1.1)
        m.panel("Clear",e.flip(),0,e.L,y,y+1.1)
        m.rib("Trim",e,0,e.L,y+1.07,y+1.125,-.04,.04,"fkt")
        for t in bays(e.L,1.7)[1:-1]: m.panel("Trim",e,t-.015,t+.015,y,y+1.08,.035)


def box(e,a,b,groups,d=0,top=33.6,side=False):
    """Paired lights. Photograph east-19 resolves 2+4+4+2 and five across the return."""
    widths=[]
    for g in groups:
        for i in range(g):
            broad=(len(widths)%2==0)
            if (side or groups==[5] and a>0) and i==4: broad=False
            widths.append((1.78 if broad else 1.12,1.39 if i==g-1 else .58))
    fac=(b-a-2.18)/(sum(u+v for u,v in widths)-1.39)
    t=a+1.09
    cols=[]
    for w,p in widths:
        cols.append((t,t+w*fac))
        t+=(w+p)*fac
    rows=[(11.3,19),(19.78,23.38),(24.16,top-1.84)]
    m.windows(e,"White","Glass",cols,rows,d,.355,a,b,10.3,top)
    for l,r in cols:
        for u,v in rows:
            tall=v-u>5
            for f in ([.13,.43,.57,.7] if tall else [.28,.63]):
                y=u+(v-u)*f
                m.panel("Trim",e,l,r,y-.04,y+.04,d-.27)
            if tall: m.panel("Green",e,l,r,u+.44*(v-u),u+.56*(v-u),d-.305)
            if r-l<1.45: m.rib("Trim",e,l,r,v-.125,v,d-.355,d-.17,"fb")
        m.panel("Mask",e,r+.22,r+.25,10.3,top,d+.042)
    for y in [14.6,19.39,23.75,28.12]:
        for (_,l),(r,_) in zip([(0,a)]+cols,cols+[(b,0)]):
            m.panel("Mask",e,l,r,y,y+.033,d+.044)


def slit(e,a,b,start,lo,hi,head,d=0,reverse=False):
    cols=[(start+t*2.79,start+t*2.79+1.2) for t in range(6)]
    if reverse: cols=[(b+a-r,b+a-l) for l,r in cols[::-1]]
    m.windows(e,"White","Slit",cols,[(lo,hi)],d,.26,a,b,lo,head)
    for l,r in cols:
        for y in np.arange(hi-.82,lo,-4.18):
            for dy in (0,-1.08,-1.86):
                if y+dy>lo+.12: m.panel("Trim",e,l,r,y+dy-.056,y+dy+.056,d-.185)
    for (_,l),(r,_) in zip([(0,a)]+cols,cols+[(b,0)]):
        seam(e,l,r,lo,head,d,1.4,4.2,"Mask")
    seam(e,a,b,hi,head,d,1.4,9,"Mask")


def eave(e,a,b,y,d=2.3,back=-1.5,h=1.8):
    m.rib("Eave",e,a,b,y-h,y,back,d,"flrtb")
    seam(e,a,b,y-h,y,d,2.45,5,"Shadow")
    rail([e.plan(a+.12,back),e.plan(a+.12,d-.14),e.plan(b-.12,d-.14),e.plan(b-.12,back)],y)


def n_facades():
    # Offset stair core, two projecting white boxes and their end returns.
    end=Edge(S.q,N[3])
    north=Edge(N[5],T.p)
    court=Edge(N[3],N[4])
    inner=Edge(N[4],N[5])
    box(S,0,12.3,[5])
    box(S,43.25,S.L,[2,4,4,2])
    box(end,0,11.6,[5],side=True)
    box(T,0,T.L,[4,3,4,4,4,3],top=33.1)
    box(north,north.L-9,north.L,[3],top=33.1)
    box(court,0,court.L,[2,4,4,4,4,4,2])
    box(inner,0,inner.L,[4,4,4,4,2])
    for e,a,b,y in [(north,0,north.L-9,39.6),(end,11.6,end.L,41.5)]:
        m.panel("Mauve",e,a,b,10.3,y)
        seam(e,a,b,10.3,y,0,1.42,4.1,"Dark")
    slit(S,12.3,43.25,26.15,-3.5,36,40,-1.5)
    for a,b,y in [(12.3,43.25,33.6)]:
        m.rib("White",S,a-.01,a,10.3,y,-1.55,0,"r")
        m.rib("White",S,b,b+.01,10.3,y,-1.55,0,"l")
    m.flat("White",N,10.3,False)
    m.flat("Roof",N[:2]+[S.plan(12.3),S.plan(12.3,-1.5),S.plan(43.25,-1.5),S.plan(43.25)]+N[2:],33.1)
    for e,a,b in [(S,43.25,S.L),(S,0,12.3),(end,0,11.6),(court,0,court.L),(inner,0,inner.L)]:
        m.rib("White",e,a,b,33.1,33.6,-.52,0,"ktlr")
    # Edge in front of the stair wall is recessed from the window faces.
    m.rib("White",S,12.3,43.25,33.6,40,-3,-1.5,"lr")
    m.rib("Shadow",S,12.3,43.25,33.1,40,-3,-1.5,"kt")
    m.rib("Mauve",end,11.52,12.75,0,42.3,-5,1.42,"flrtk")
    m.rib("Mauve",end,12.75,end.L,33.15,41.5,-.85,0,"lrtk")
    m.rib("Mauve",north,0,north.L-9,33.1,39.6,-.72,0,"lrtk")
    for e,a,b in [(T,0,T.L),(S,0,12.3),(S,43.25,S.L),(end,0,end.L),
                  (north,0,north.L),(court,0,court.L),(inner,0,inner.L)]:
        curtain(m,e,"Shop","Trim",a,b,7.6,10.3,-1.05,1.32,5)
        for t in bays(b-a,7.4):
            m.fin("White",e,a+t,.87,7.6,10.3,-1.25,-.74)
    for e,a,b in [(T,-1.9,T.L+1.9),(S,0,12.3),(S,43.25,S.L-4),
                  (court,0,court.L),(inner,0,inner.L)]:
        eave(e,a,b,7.6,1.9)
    m.collider(N,10.3,33.1)


def green_box(e,a,b,y0,y1,n,front=1.42):
    """Shadowed bronze perimeter, pairs of panes and full-height external blades."""
    m.rib("Mauve",e,a,b,y0,y1,-.24,front,"lrtb")
    m.rib("Shadow",e,a,b,y0,y1,-.24,0,"k")
    for l,r in [(a,a+.72),(b-.72,b)]:
        m.rib("Mauve",e,l,r,y0,y1,front-.74,front,"flr")
    for y in [y0,y1-.54]:
        m.rib("Mauve",e,a+.72,b-.72,y,y+.54,front-.74,front,"ftb")
    l,r=a+.72,b-.72
    d=front-.53
    curtain(m,e,"Green","Trim",l,r,y0+.54,y1-.54,d,(r-l)/(2*n),1.35,.075,.105)
    for t in np.linspace(l,r,n+1):
        m.fin("Dark",e,t,.185,y0+.16,y1+.23,d,front+.26,"tb")
    for y in np.arange(y0+4.23,y1-.75,4.16):
        m.rib("Trim",e,l,r,y-.12,y+.09,d,d+.16,"ftb")
    for i in range(1,n,2):
        for y in np.arange(y0+1.6,y1-2,8.32):
            t=l+(r-l)*i/n
            for yy in (y,y+1.33): m.panel("Dark",e,t,t+(r-l)/(2*n),yy,yy+.074,d+.19)


def m_facades():
    court,west,e,east=edges(M)[2:]+edges(M)[:2]
    cut=20.65
    slit(e,cut,44.42,29.55,-1.8,44.8,53,reverse=False)
    green_box(e,44.42,e.L-1.23,7.6,46.5,7)
    green_box(e,0,cut,11.6,23.7,8)
    green_box(e,0,cut,31.5,46.9,8)
    for a,b in [(0,cut),(44.42,e.L)]:
        eave(e,a,b,7.6,2.05,h=2.2)
    curtain(m,e,"Glass","Trim",0,cut,7.6,11.6,0,1.38,1.7)
    m.rib("Mauve",e,-1,cut,10.64,11.6,-1,1.94)
    # The open notch goes round the west end. The core is set back behind a row of white posts.
    for y0,y1 in [(10.3,23.7),(31.5,53)]:
        m.rib("Mauve",west,0,west.L,y0,y1,-.6,0,"flrtbk")
        seam(west,0,west.L,y0,y1,0,2.45,30,"Dark")
    for y0,y1 in [(7.6,10.3),(23.7,31.5)]:
        for t in np.linspace(1.35,west.L-1.35,4):
            m.rib("White",west,t-.51,t+.51,y0,y1,-2.6,-1.45,"flrk")
        for t in (6.7,13.45,19.65):
            m.rib("White",e,t-.55,t+.55,y0,y1,-1.75,-.62,"flrk")
    m.prism("Shop",strip(e,5,cut+.1,-3,-17),23.7,31.5)
    for q in edges(strip(e,5,cut+.1,-3,-17)):
        for t in bays(q.L,1.35): m.fin("Trim",q,t,.09,23.7,31.5,0,.13)
    for y in [23.7,31.5]:
        m.prism("Mauve",strip(e,0,cut,-20,.45),y-.15,y+.1,bottom=True)
    rail([e.plan(cut,.33),e.plan(.12,.33),e.plan(.12,-19.8)],23.8)
    m.panel("Mauve",east,0,east.L,7.6,53)
    seam(east,0,east.L,7.6,53,0,2.15,4.32,"Dark")
    m.rib("Mauve",e,e.L-1.23,e.L,7.6,53,-.6,.05)
    # Courtyard: two banks spanning the entire long face (IMG_0438, 4m41).
    for y0,y1 in [(11.55,24.15),(31.5,47.1)]:
        green_box(court,0,court.L,y0,y1,24,1.05)
    for y0,y1 in [(7.6,11.55),(24.15,31.5)]:
        curtain(m,court,"Green","Trim",0,court.L,y0,y1,-1.8,1.4,1.84)
        m.flat("White",strip(court,0,court.L,-1.9,-.2),y1-.02,False); m.flat("Paving",strip(court,0,court.L,-1.9,.1),y0+.03)
        for t,f in ((0,"r"),(court.L,"l")): m.rib("White",court,t,t+.01,y0,y1,-1.9,-.2,f)
        for t in bays(court.L,8.1):
            m.fin("White",court,t,.95,y0,y1,-1.82,-.12,"tb")
        if y0>20: rail([court.plan(0),court.plan(court.L)],y0)
    eave(court,0,court.L,7.6)
    eave(west,0,west.L,7.6)
    m.flat("Roof",M,47.1)
    m.flat("Shadow",M,7.6,False)
    m.collider(strip(e,cut,e.L,-20,0),7.6,47.1)
    for a,b in [(7.6,23.8),(31.5,47.1)]: m.collider(strip(e,0,cut,-20,0),a,b)
    m.collider(strip(e,5,cut,-17,-3),23.8,31.5)


def podium_path(r,west,south,detail=60,stop=31):
    """West end on M's line and south end on N's line, each (t, d) or None, joined by the arc.
    The ends come from east-06, 08 and 24: eaves 1 and 2 pass M, 1 and 3 pass N, 4 stops on the curve."""
    angles=np.linspace(radians(-110),radians(stop),detail+1)
    pts=[(457+r*cos(a),-120+r*sin(a)) for a in angles]
    if west: pts=([R.plan(*west)] if west[0]>49 or west[0]==43 else [R.plan(*west),R.plan(50,west[1])])+pts
    if south: pts=pts+([S.plan(*south)] if south[0]<17 else [S.plan(15,south[1]),S.plan(*south)])
    return pts


def terrace_ring(r,west,south,detail=60,stop=31):
    ring=podium_path(r,west,south,detail,stop)
    if south and south[0]>17: ring+=[S.plan(south[0],-2.5),S.plan(16,-2.5)]
    if not south: ring.append((457+33*cos(radians(stop)),-120+33*sin(radians(stop))))
    ring+=[S.plan(15,-14),R.plan(51,-14)]
    if west and west[0]<49: ring+=[R.plan(50,-2.5),R.plan(west[0],-2.5)]
    return ring


def ledge(path,y,depth=1.6):
    """Sloped dark fascia, white downstand, square recessed spots and glass parapet."""
    m.moulding("Eave",path,[(-depth,y-1.04),(-.53,y-1.04),(0,y-.34),(0,y)],False)
    m.moulding("White",path,[(-.74,y-1.92),(-.74,y-1.04)],False)
    rail(path,y)
    for p,q in zip(path,path[1:]):
        e=Edge(p,q)
        m.panel("Shadow",e,0,.029,y-.34,y,.044)
        n=max(1,round(e.L/3))
        if e.L<1: n=0
        for j in range(n):
            t=(j+.5)*e.L/n
            m.flat("Dark",strip(e,t-.115,t+.115,-1.12,-1.38),y-1.98,False)
    for p,q,f in [(path[0],path[1],-1),(path[-1],path[-2],1)]:
        e=Edge(p,q)
        m.rib("White",e,-.08,.08,y-1.92,y,min(0,(depth+.8)*f),max(0,(depth+.8)*f),"lrtb")


def drum():
    # radius, top, foot of the wall, wall radius, bays; ends of the eave, ends of the wall
    tiers=[(41,-15.8,-25,38.65,26,(43,4.2),None,(43,2.6),None),
           (37,-11.4,-15.8,34.65,18,(47.5,4.3),(58,6),(47,3),(15,4.9)),
           (32.3,-7,-11.4,30.05,16,(-1.6,3.3),(14.2,2.9),(47,1),(15,1)),
           (30,-3.5,-7,27.85,15,(-1,1.4),(67,1.4),(47,.12),(15,.2))]
    for i,(radius,y,low,r,n,we,so,ww,ws) in enumerate(tiers):
        stop=26 if i==0 else 31
        path=podium_path(radius,we,so,60,stop)
        ledge(path,y,2.62 if i<2 else 1.76)
        # Full plate below walkable crescent, undercut at the front edge.
        m.flat("Paving",terrace_ring(radius,we,so,60,stop),y)
        drop=lambda v: v and (v[0],v[1]-.74)
        m.flat("White",terrace_ring(radius-.74,drop(we),drop(so),60,stop),y-1.92,False)
        m.collider(terrace_ring(radius,we,so,24,stop),y-1.92,y)
        wall=podium_path(r,ww,ws,2*n,stop)
        for j,(p,q) in enumerate(zip(wall,wall[1:])):
            e=Edge(p,q)
            if i==0:
                bottom=min(base(*p),base(*q),-23.9)
                if j==0:
                    # Open driveway loggia on the northwest tangent, 1.6 m piers, glazed lobby at the back.
                    n0=2; p0=e.L/n0
                    for k in range(n0+1):
                        t=min(max(k*p0,.8),e.L-.8)
                        m.rib("White",e,t-.8,t+.8,bottom,-17.7,-1.7,.1,"flrk")
                        m.collider(strip(e,t-.8,t+.8,-1.7,.1),bottom,-17.7)
                    m.flat("White",strip(e,0,e.L,-7,0),-17.72,False)
                    m.flat("Paving",strip(e,0,e.L,-7,0),bottom+1.3)
                    m.collider(strip(e,0,e.L,-7,0),bottom,bottom+1.3)
                    m.panel("White",e,0,e.L,bottom,-17.7,-7)
                    for k in range(n0):
                        l,h=k*p0+1.3,(k+1)*p0-1.3
                        if k==n0-1:
                            m.panel("Dark",e,l,h,bottom,-18.4,-6.95)
                            for t in np.linspace(l+.1,h-.1,17): m.fin("Red",e,t,.1,bottom,-18.9,-6.85,-6.7)
                            for v in (-22.2,-20.4,-19.1): m.rib("Red",e,l,h,v,v+.15,-6.85,-6.64)
                        else: curtain(m,e,"Shop","Trim",l,h,bottom,-18.5,-6.94,1.5,2.4)
                    m.collider(strip(e,0,e.L,-7.4,-7),bottom,-17.7)
                    continue
                # Office lights, wide and narrow in turn, over long dark openings between piers.
                if e.L>5: cols=cells(bays(e.L,1.85),.62)
                else:
                    gap=.5 if j%2 else .92
                    cols=[(gap/2,e.L-gap/2)]
                m.windows(e,"White","Shop",cols,[(-20.2,-17.8)],0,.42,0,e.L,-20.95,-17.7)
                pier=j%5==0
                if e.L>5:
                    m.windows(e,"White","Dark",cells(bays(e.L,7.5),1.6),[(bottom,-20.95)],0,.7,y1=-20.95)
                elif pier: m.panel("White",e,0,e.L,bottom,-20.95)
                else:
                    m.panel("Dark",e,0,e.L,bottom,-20.95,-.9)
                    m.flat("White",strip(e,0,e.L,-.9,0),-20.95,False)
                    if j%5==1: m.rib("White",e,-.02,0,bottom,-20.95,-.9,0,"r")
                    if j%5==4: m.rib("White",e,e.L,e.L+.02,bottom,-20.95,-.9,0,"l")
                    for h in np.arange(bottom+.3,-21.2,.36): m.rib("Trim",e,0,e.L,h,h+.1,-.9,-.74,"ft")
                m.panel("Mask",e,0,.025,-20.95,-20.2,.04)
                m.fin("White",e,0,.3,-20.2,-17.7,-.3,.12)
                m.collider(strip(e,0,e.L,-3,0),bottom,-17.7)
            else:
                # Twelve to sixteen pairs on each curved line, narrow and broad in turn.
                if e.L>5:
                    cols=cells(bays(e.L,2.65),.84)
                else:
                    gap=.61 if j%2 else 1.12
                    cols=[(gap*.5,e.L-gap*.5)]
                high=y-1.92
                m.windows(e,"White","Shop",cols,[(low+.05,high-.13)],0,.31,0,e.L,low,high)
                for l,h in cols:
                    m.rib("Trim",e,l,h,high-.29,high-.2,-.31,-.13,"ftb")
                    if i==3: m.fin("Trim",e,(l+h)/2,.08,low,high,-.31,-.17)
                m.fin("White",e,0,.34,low,high,-.18,.14)
                m.collider(strip(e,0,e.L,-3,0),low,high)
        # Return cheeks at the clipped ends.
        t0,t1=ww[0],15
        back=R.plan(t0,-2)
        m.wall("White",[wall[0],back] if np.dot(Edge(wall[0],back).n,R.u)<0 else [back,wall[0]],low,y-1.88,False)
        if i==0:
            q=wall[-1]; back=(457+33*cos(radians(stop)),-120+33*sin(radians(stop)))
            tip=(457+40.3*cos(radians(stop)),-120+40.3*sin(radians(stop)))
            for a_,b_ in ((q,back),(back,q)): m.wall("White",[a_,b_],low,y-1.88,False)
            m.wall("White",[tip,back],y-1.92,y-.02,False); m.wall("White",[back,tip],y-1.92,y-.02,False)
    # Glazed storey between eave 1 and the pergola; the half-moon terrace on it lies at plaza level.
    lip=[(453+28.2*cos(a),-117+28.2*sin(a)) for a in np.linspace(radians(-106),radians(28),41)]
    m.flat("Paving",[*lip,S.plan(4,-3),(462,-112),R.plan(54,-3)],.32)
    m.collider([*lip[::4],S.plan(4,-3),R.plan(54,-3)],-3.5,.32)
    m.moulding("White",lip,[(-1.4,-.75),(0,-.75),(0,.32)],False)
    rail(lip,.32)
    # Side walls of that storey back to N's corner and to M.
    for p,q in ((lip[-1],S.plan(.6,-1.5)),(R.plan(54.5,-1.5),lip[0])):
        e=Edge(p,q); m.panel("White",e,0,e.L,-3.5,.32); seam(e,0,e.L,-3.5,.32,0,2.2,4,"Mask")
    glazed=[(453+26.9*cos(a),-117+26.9*sin(a)) for a in np.linspace(radians(-106),radians(28),31)]
    for j,(p,q) in enumerate(zip(glazed,glazed[1:])):
        e=Edge(p,q); m.windows(e,"White","Shop",[(.3,e.L-.05 if j%3 else e.L-.3)],[(-3.35,-1)],0,.25,0,e.L,-3.5,-.7)
    # Forty open cells above it.
    def beamring(r):
        return [(453+r*cos(a),-117+r*sin(a)) for a in np.linspace(radians(-106),radians(28),41)]
    for r in (28.3,32.6):
        p=beamring(r)
        m.moulding("Mauve",p,[(-.2,.5),(.2,.5),(.2,1.15),(-.2,1.15),(-.2,.5)],False)
    for i,(p,q) in enumerate(zip(beamring(28.3),beamring(32.6))):
        m.beam("Mauve",(p[0],.84,p[1]),(q[0],.84,q[1]),.3,.46)
        if i%4==0:
            m.prism("Mauve",obb(*p,.37,.37),.32,.55)
    for i,e in enumerate(edges(podium_path(25,None,None,24)+[(457,-120)])):
        if 4<i<22 and i%3==0:
            m.prism("Paving",strip(e,.3,e.L-.3,-1.75,-.5),.32,.8)
            m.prism("Leaf",strip(e,.42,e.L-.42,-1.63,-.64),.8,1.25)


def ornament():
    """Outline of the cropped, interwoven pentagons, from SPDO detail sheet 6.
    Coordinates are in the 154 by 153 drawing, with the panel's upper left as origin."""
    e=Edge(S.q,N[3])
    def point(p,d):
        x,y=p
        return e.at(24-x*.072,41.43-y*.073,d)
    # Each strip has mitred ends. Alternating raised crossings are a third shade.
    strips=[
        [(0,133),(13,133),(46,34),(98,0),(126,0),(63,47),(28,153),(0,153)],
        [(0,67),(18,54),(122,54),(131,26),(94,0),(126,0),(154,20),(137,74),(25,74),(0,91)],
        [(0,91),(0,67),(68,116),(89,101),(56,0),(77,0),(112,108),(68,140)],
    ]
    for i,polygon in enumerate(strips):
        v=np.array(polygon,float)
        from mapbox_earcut import triangulate_float64
        d=.15+i*.06
        for a,b,c in triangulate_float64(v,np.array([len(v)],np.uint32)).reshape(-1,3):
            m.tri("White",point(v[a],d),point(v[c],d),point(v[b],d))
        for a,b in zip(polygon,polygon[1:]+polygon[:1]):
            p,q=point(a,d),point(b,d)
            m.quad("Mask",point(a,0),point(b,0),q,p)
            m.quad("Mask",p,q,point(b,0),point(a,0))
    for poly in [[(34,54),(55,54),(49,74),(28,74)],[(73,54),(95,54),(101,74),(80,74)],
                 [(19,80),(36,93),(30,113),(12,100)],[(60,25),(78,13),(85,33),(67,45)]]:
        m.quad("Mask",*(point(p,.335) for p in poly[::-1]))


def shop(e,a,b,lo,hi,d,n,lace=True,slats=False):
    pitch=(b-a)/n
    for i in range(n):
        u=a+i*pitch
        l,r=u+.72,u+pitch-.72
        curtain(m,e,"Shop","Trim",l,r,lo,hi,d,(r-l)/5,1.73)
        if lace:
            m.panel("Dark",e,l,r,hi-.95,hi,d+.12)
            for h in (hi-.93,hi-.49): frieze(m,"Louvre",e,l,r,h,h+.45,d+.17,.06)
        if hi-lo>6: m.rib("Trim",e,l,r,lo+3.58,lo+3.88,d,d+.21,"ftb")
    for i in range(n+1):
        t=a+i*pitch
        l,r=max(a,t-.72),min(t+.72,b)
        m.rib("Mauve" if slats else "White",e,l,r,lo,hi,d-.08,d+.32,"flr")
        if slats:
            for s in np.arange(l+.12,r,.32):
                m.fin("Mask",e,s,.17,lo,hi,d+.32,d+.62)
        else: seam(e,l,r,lo,hi,d+.32,3,3,"Mask")


def base_storeys():
    # Tall glazing below the charcoal canopy, interrupted only by the continuous stair.
    for e,a,b,lo,n in [(S,0,12.3,-3.5,2),(S,43.25,68,-3.5,3),(T,0,T.L,.32,6),
                        (R,0,20.65,-3.5,2),(R,56.2,R.L,-3.5,1)]:
        shop(e,a,b,lo,5.8,-1.38,n)
    m.panel("White",R,20.65,44.42,-3.5,-1.8)
    m.windows(R,"White","Shop",[(51.2,52.7)],[(-3.5,4.6)],-.1,.3,44.42,56.2,-3.5,5.8)
    m.panel("Dark",R,51.2,52.7,4.6,5.8,-.06); seam(R,44.42,51,-3.5,5.8,-.1,2.1,4.4,"Mask")
    for a,b in [(0,20.65),(44.42,R.L)]: m.panel("Shadow",R,a,b,5.38,5.82,-1.44)
    # All backs close into the deck; the corner bays on N face the circular terrace.
    for ring in (M,N):
        m.wall("Shadow",offset(ring,-2.02),-3.55,10.3)
        m.collider(offset(ring,-1.12),-3.5,10.3 if ring is N else 7.6)
        for e in edges(ring)[2:-1 if ring is M else None]:
            shop(e,0,e.L,-.23,5.82,-1.12,max(1,round(e.L/8.55)),True,True)
            for t in bays(e.L,8.55)[1:-1:3]:
                c=t+3.8
                if c<e.L-2:
                    revolving(m,e,c,0,-1.03,1.38,3.35,glass="Shop")
    for e in [edges(M)[3],edges(M)[1]]:
        shop(e,0,e.L,-.2,5.55,-1.06,2,True,True)
    for e in [Edge(S.q,N[3]),edges(N)[-1]]:
        eave(e,0,e.L,7.59,.54,-1.55,1.78)
    # N's chamfered glass corner at the mosque.
    m.rib("Mauve",S,68,S.L,-3.5,10.3,-1.23,-.72)
    for e in [S,T,R]:
        for t in (0,e.L):
            m.rib("White",e,t-.38,t+.38,-3.4,5.74,-1.53,-.48,"flrk")
    # Behind the glass at the courtyard bend, close the underside of the corner.
    m.flat("Shadow",offset(N,-1.76),5.74,False)
    m.flat("Shadow",offset(M,-.83),5.32,False)
    m.wall("Mauve",offset(M,-.9),5.36,7.65)
    m.wall("Mauve",offset(N,-1.81),5.78,7.66)
    m.wall("Dark",offset(N,-1.86),7.65,10.32)
    straight_podia()


def low_walls(e,a,b,d,lo,small):
    """Office lights beside the drum: tall row, plain band, low row; the photograph is east-06."""
    cols=[]
    for i,(l,r) in enumerate(cells(bays(b-a,2.75),.72)): cols.append((a+l+(0 if i%2 else .3),a+r-(0 if i%2 else .3)))
    m.windows(e,"White","Shop",cols,[(-15.95,-13.45)],d,.42,a,b,-17.3,-13.18)
    if small: m.windows(e,"White","Shop",cols,[(lo+1.2,-17.3)],d,.42,a,b,lo,-17.3)
    else: m.panel("White",e,a,b,lo,-17.3,d)


def straight_podia():
    # N, south-east side. The wall under eave 3 stands close behind it and curves on into the drum.
    e=S
    lo=min(base(*e.plan(t,5)) for t in (15,67))-1.4
    m.prism("Shadow",strip(e,15,67,-14,-2.4),lo,-3.55)
    m.collider(strip(e,15,67,-14,-.25),lo,-3.55); m.collider(strip(e,15,58,-1,4.9),lo,-11.4)
    m.rib("White",e,14.98,15.02,-11.4,-7,-2,1.05,"r"); m.rib("White",e,14.98,15.02,-7,-5.4,-2,.25,"r")
    slit(e,15,43.25,26.15,-11.4,-5.55,-5.41,-.6)
    shop(e,43.25,67,-11.4,-5.38,-1.1,3,False)
    low_walls(e,15,30,4.9,lo,True)
    m.rib("White",e,58,58.03,lo,-11.4,-2,4.9,"r")
    p=(58-30)/3
    wide=[(30+i*p+.9,30+(i+.66)*p) for i in range(3)]
    thin=[(30+(i+.82)*p,30+(i+.82)*p+.9) for i in range(3)]
    m.windows(e,"White","Shop",sorted(wide+thin),[(lo,-13.75)],4.9,.85,30,58,lo,-13.18)
    for i,(l,r) in enumerate(wide):
        if i!=1:
            m.panel("Dark",e,l,r,-14.75,-13.75,4.14)
            for h in (-14.72,-14.25): frieze(m,"Louvre",e,l,r,h,h+.46,4.19,.06)
        for t in bays(r-l,1.5)[1:-1]: m.fin("Trim",e,l+t,.08,lo,-13.75,4.05,4.18)
    seam(e,15,58,-17.3,-16,4.9,2.15,3,"Mask")
    # Continuation of the drum wall under eave 3, where eave 4 no longer covers it.
    curve=[(457+34.65*cos(a),-120+34.65*sin(a)) for a in np.linspace(radians(26),radians(31),3)]+[S.plan(15,4.9)]
    for p,q in zip(curve,curve[1:]):
        f=Edge(p,q); bottom=base(*q)-1.4
        low_walls(f,0,f.L,0,bottom,True) if f.L>4 else m.panel("White",f,0,f.L,bottom,-13.18)
        m.collider(strip(f,0,f.L,-3,0),bottom,-13.3)
    # M, road side: small lights below eave 1, a tall recessed wall below eave 2, deck wall at -15.8.
    e=R
    lo=min(base(*e.plan(t,4)) for t in (0,20,43,47))-1.4
    m.prism("Shadow",strip(e,0,51,-14,-.5),lo,-3.55)
    m.collider(strip(e,0,51,-14,0),lo,-3.55)
    slits=[(29.55+k*2.79,30.75+k*2.79) for k in range(6)]
    m.windows(e,"White","Shop",[(1.4,9.2),(10.7,19.2),*slits],[(-6.95,-5.6)],0,.34,0,51,-7,-5.4)
    for l,r in ((1.4,9.2),(10.7,19.2)):
        for t in bays(r-l,1.5)[1:-1]: m.fin("Trim",e,l+t,.07,-6.95,-5.6,-.34,-.2)
    m.windows(e,"White","Slit",[(23.6,26),*slits[:3]],[(-15.8,-13.9),(-13.86,-8.95)],0,.34,0,51,-15.8,-8.9)
    m.panel("White",e,23.6,26,-13.86,-8.95,-.02)
    seam(e,0,23.5,-15.8,-8.9,0,2.2,3.4,"Mask"); seam(e,39,47,-15.8,-8.9,0,2.2,3.4,"Mask")
    m.rib("White",e,0,43,lo,-16.35,-1,3.9,"flr"); m.rib("Eave",e,-.1,43,-16.35,-15.8,-1,4.05,"flrb")
    m.flat("Paving",strip(e,-.1,43,-1,4.05),-15.8); rail([e.plan(0,3.95),e.plan(43,3.95)],-15.8)
    seam(e,0,43,lo,-16.35,3.9,2.6,3.2,"Mask"); m.collider(strip(e,0,43,-1,4),lo,-15.8)
    # Two glazed vestibules with a white parapet over a dark eave.
    for a,b,d in [(.2,16.6,3.1),(40.4,47.3,3.3)]:
        m.rib("White",e,a,b,-11.55,-10.45,0,d); m.rib("Eave",e,a-.25,b+.25,-12.2,-11.5,0,d+.3)
        box_=strip(e,a+.5,b-.5,0,d-.5)
        for q in edges(box_):
            if np.dot(q.n,e.n)>-.5: curtain(m,q,"Shop","Trim",0,q.L,-15.8,-12.2,0,1.4,1.9)
        m.collider(strip(e,a,b,0,d),-15.8,-10.45)
    revolving(m,e,12.6,-15.8,2.65,1.3,2.7,glass="Shop")


def entrance_block():
    e=entrance
    # Roof terrace, lower deck, freestanding square piers and twin revolving lobby doors.
    for y0,y1,front,k in [(-1.2,.9,.1,"Mauve"),(-7.85,-6.48,1.3,"Eave")]:
        ring=strip(e,0,e.L,-14,front)
        m.prism(k,ring,y0,y1,bottom=True,top_key="Paving")
        m.collider(ring,y0,y1)
        for q in edges(ring): seam(q,0,q.L,y0,y1,0,2.32,4,"Shadow")
        rail([e.plan(.1,-11),e.plan(.1,front-.12),e.plan(e.L-.1,front-.12),e.plan(e.L-.1,-11)],y1)
    m.rib("White",e,0,e.L,-8.42,-7.85,-14,.72)
    low=min(base(*p) for p in (e.p,e.q))
    for t in (.86,9.73,18.72,23.04):
        for y0,y1,d in [(low,-8.4,-1.15),(-6.48,-1.2,-1.93)]:
            ring=strip(e,t-.8,t+.8,d-1.6,d)
            m.prism("White" if t>23 and y0==low else "Mauve",ring,y0,y1)
            m.collider(ring,y0,y1)
            m.rib("Shadow",e,t-.84,t+.84,y0,y0+.48,d-.09,d+.07)
    rear=strip(e,.06,e.L-.55,-16,-6.8)
    for q in edges(rear):
        curtain(m,q,"Shop","Trim",0,q.L,low,-1.2,0,1.7,2.05)
    m.collider(rear,low,-1.2)
    for t in (9.73,18.72): m.rib("White",e,t-.62,t+.62,low,-7.86,-6.8,-6.35,"flr")
    # Closed panel flank toward the mosque's stair tower.
    m.rib("Mauve",e,e.L-.5,e.L-.07,low,-1.25,-13.9,-2.8,"flrk")
    flank=Edge(e.plan(e.L-.07,-2.8),e.plan(e.L-.07,-13.9))
    seam(flank,0,flank.L,low,-1.2,0,1.9,4.6,"Dark")
    for t in (5.2,14.4):
        revolving(m,e,t,-17,-6.41,1.75,3.88,glass="Shop")
        m.collider(strip(e,t-1.63,t+1.63,-6.8,-4.85),-17,-13)
        for u in (-2.05,2.05): m.fin("Bronze",e,t+u,.14,-17,-12.9,-6.82,-6.56)
    blind=strip(S,57.5,68.2,-1.8,4.35)
    m.prism("Mauve",blind,low,-7.98)
    m.collider(blind,low,-7.98)
    for q in edges(blind): seam(q,0,q.L,low,-7.98,0,1.66,4.5,"Dark")
    m.prism("Leaf",strip(e,.63,e.L-.63,-12.5,-.57),.9,1.1)
    for i in range(8):
        x=1.24+i*2.92
        m.prism("Leaf",strip(e,x-.6,x+1.87,-2,-.66),1.17,1.91)
        d=-4 if i%2 else -7
        m.prism("White",strip(e,x-.48,x+.58,d-1.08,d),1.18,1.87)
        m.prism("Leaf",strip(e,x-.35,x+.45,d-1,d-.12),1.87,2.23)


def link():
    # The west end t=-31 meets the north tip of L.
    a,b=-30.8,.03
    e=R
    lo=min(base(*e.plan(t)) for t in (a,b))
    ring=strip(e,a,b,-16.6,2.65)
    m.prism("Mauve",ring,-1.92,.4,bottom=True,top_key="Paving")
    m.collider(ring,-1.92,.4)
    rail([e.plan(a,2.52),e.plan(b,2.52)],.4)
    seam(e,a,b,-1.92,.4,2.65,2.5,6,"Shadow")
    shop(e,a,-11,-7.65,-1.9,-.64,3,True,True)
    m.rib("White",e,-11,b,-7.65,-1.9,-2,1.2,"flr"); seam(e,-11,b,-7.65,-1.9,1.2,2.7,6,"Mask")
    eave(e,a,b,-7.65,2.15,-2,1.47)
    m.rib("White",e,a,b,-9.69,-9.12,-2,1.7)
    m.windows(e,"White","Shadow",[(-9.6,-7.4),(-5.2,-2.4)],[(-14.6,-12.8)],0,.5,-11,b,lo,-9.67)
    for i in range(3):
        l=a+i*(-11-a)/3
        r=l+(-11-a)/3
        m.windows(e,"White","Shadow",[(l+.82,r-.82)],[(lo,-10.1)],0,.55,l,r,lo,-9.67)
        for h in np.arange(lo+.1,-10.2,.17): m.rib("Trim",e,l+.82,r-.82,h,h+.075,-.55,-.43,"ft")
    m.prism("White",strip(e,a,b,-16.58,-1.2),lo,-1.93)
    m.collider(strip(e,a,b,-16.58,0),lo,-1.92)


def solar(e,t0,gap,y,n,j):
    for i in range(n):
        for k in range(j):
            a,b=t0+i*2.14,gap+k*1.27
            p=[e.at(a,y+.48,-b),e.at(a+2.03,y+.48,-b),e.at(a+2.03,y+.14,-b-1.2),e.at(a,y+.14,-b-1.2)]
            m.quad("Solar",*p[::-1])
            m.quad("Trim",*p)
            if k%2==0:
                for t in (a+.17,a+1.85): m.fin("Trim",e,t,.08,y-.2,y+.47,-b-.14,-b,"k")


def louvers(e,y,h,a,b,d):
    m.panel("Dark",e,a,b,y,y+h,d)
    for v in np.arange(y+.12,y+h,.19):
        m.rib("Louvre",e,a,b,v,v+.06,d,d+.13,"ftb")
    for t in bays(b-a,1.54):
        m.fin("Trim",e,t+a,.085,y,y+h,d,d+.18)


def plant(e,a,b,d,y,n):
    for i in range(n):
        t=a+i*3.08
        r=strip(e,t,t+2.63,d,d-4.38)
        m.prism("Louvre",r,y,y+1.44)
        for q in edges(r):
            for h in np.arange(.19,1.31,.23): m.panel("Shadow",q,.11,q.L-.11,y+h,y+h+.1,.05)
        for j in range(2):
            x,z=e.plan(t+1.315,d-1.14-2.13*j)
            m.prism("Dark",circle(x,z,.94,16),y+1.44,y+1.62)
            m.prism("Mask",circle(x,z,.18,8),y+1.62,y+1.74)
            for k in range(8):
                ang=k*tau/8
                m.flat("Joint",obb(x+.53*cos(ang),z+.53*sin(ang),.63,.14,degrees(ang)+16),y+1.68)


def n_roof():
    # The roof turns in over the southern box leaving its corner terrace uncovered.
    ring=[T.plan(-1.65,2.15),S.plan(-1.72,2.25),S.plan(54.6,2.25),S.plan(54.6,-10.4),
          S.plan(S.L-.1,-10.4),S.plan(S.L-.1,-24.95),(453,-95.85),(439.34,-135.92)]
    def height(p):
        x,z=p
        return 41.25+.37*cos((x-471)*.275+(z+94)*.171)+.26*sin(z*.27)
    roof=[]
    for e in edges(ring):
        for t in bays(e.L,2.24)[:-1]:
            p=e.plan(t)
            roof.append((p[0],height(p),p[1]))
    soffit=[(x,y-1.12,z) for x,y,z in roof]
    m.surface("Joint",[soffit,roof],closed_u=True,flip=True)
    m.poly("Shadow",soffit,False)
    m.poly("Roof",roof)
    for i,p in enumerate(roof):
        q=roof[i-1]
        if i%2==0:
            edge=Edge((q[0],q[2]),(p[0],p[2]))
            m.panel("Shadow",edge,0,.042,q[1]-1.12,q[1],.046)
    m.collider(ring,40,41.26)
    for e,start,end,n in [(T,1.2,T.L-1.8,7),(S,1.6,11.4,3),(S,44.8,53.2,3),
                          (edges(N)[3],1.9,60,8),(edges(N)[4],2.4,39,6)]:
        for t in np.linspace(start,end,n):
            p=e.plan(t,-1.49)
            m.wall("White",circle(*p,.31,10),33.1,height(p)-.92)
        for t in np.arange(start,end,2.25):
            m.rib("Trim",e,t,t+.099,33.1,39.96,-2.5,-2.36,"flrk")
        for y in (34.12,38.6,39.56): m.rib("Trim",e,start,end,y,y+.12,-2.5,-2.3,"ftbk")
    for e,a,b,d in [(T,3,25,-3.8),(edges(N)[3],2,56,-3.1),
                    (edges(N)[4],2,39,-3.45),(S,4,11,-5.4),(S,45,52,-5.1)]:
        louvers(e,33.16,6.6,a,b,d)
    # Visible diagonal framing through the open corner of the plant level.
    for d in (-3.28,-9.84):
        for i in range(5):
            t=24+i*5
            m.beam("Trim",T.at(t,39.8,d),T.at(t+5,39.8,d),.23)
            m.beam("Trim",T.at(t,39.8,d),T.at(t+5,37.5,d),.13)
            m.beam("Trim",T.at(t+5,37.5,d),T.at(t+5,39.8,d),.16)
            m.beam("Trim",T.at(t+5,37.5,d),T.at(t,37.5,d),.15)
    for t in range(24,50,5):
        m.beam("Trim",T.at(t,39.3,-3.28),T.at(t,39.3,-9.84),.19)
    plant(T,22,43,-5.6,33.1,7)
    m.prism("Mauve",strip(S,14.2,43,-6.7,.6),39.06,42.62,top_key="Roof")
    m.prism("Mauve",strip(S,15.2,41.8,-6.1,-.25),42.62,42.84)
    solar(S,14.75,10.65,41.81,14,4)
    solar(T,6.3,11.7,41.83,13,4)
    plant(T,6,45,-3.3,41.72,11)
    # Low kerbs tie the solar panels to the undulating slab.
    for e,a,b,d0,d1 in [(T,5.95,34.4,11.4,17.15),(S,14.5,44.9,10.42,16.1),(T,5.7,40.1,3,8.1)]:
        m.prism("Roof",strip(e,a,b,-d0,-d1),40.85,41.92 if d0>10 else 41.72)
    m.prism("Dark",strip(T,8,39,-9,-9.68),41,42.08)
    m.prism("Trim",strip(T,9,36,-9.13,-9.52),42.08,42.41)


def m_roof():
    for e in [R,edges(M)[2]]:
        for t in np.linspace(1.16,e.L-1.16,7):
            m.rib("White",e,t-.46,t+.46,47,53.1,-2.28,-1.26,"flrk")
    m.prism("Shadow",strip(R,5,61,-4,-16),47.1,53.02)
    for q in edges(strip(R,5,61,-4,-16)):
        louvers(q,47.1,5.87,0,q.L,.05)
    m.rib("Mauve",R,20.65,44.42,47.12,55.28,-6,-.32,"flrtk")
    rim=offset(M,1.38)
    m.moulding("Eave",rim,[(-3.5,52.94),(0,53.15),(0,54.5),(-.4,54.5),(-.4,54.07)])
    m.flat("Roof",offset(rim,-.4),54.07)
    m.flat("Shadow",offset(rim,-3.5),52.94,False)
    m.collider(rim,53,54.07)
    solar(R,4,12.5,54.08,12,5)
    solar(R,39.8,12.5,54.08,10,5)
    plant(R,4,24,-3.24,54.07,5)
    m.prism("Trim",strip(R,30.6,37.8,-8,-12),54.07,55.6)
    m.prism("Louvre",strip(R,32.3,36.7,-8.6,-11.38),55.6,56.14)
    for t in (11,52):
        m.prism("Shadow",strip(R,t,t+1.6,-9,-11),54.07,54.85)
        m.prism("Mask",strip(R,t-.18,t+1.78,-8.82,-11.18),54.85,55.04)


def build():
    n_facades()
    m_facades()
    drum()
    ornament()
    base_storeys()
    entrance_block()
    link()
    n_roof()
    m_roof()
    m.export()


if __name__=="__main__": build()
