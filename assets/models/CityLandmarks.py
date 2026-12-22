"""The adjoining Sarphan, school and hospital sites and the distant Ataşehir skyline.
Plans © OpenStreetMap contributors, ODbL 1.0. Coordinates in campus v2 metres.
See notes/west.md §7–8, ne.md §12 and motorway.md §7–8 for observations and levels.
"""
import kit
from kit import *
from City import SURVEY, terrain, poly_of, hip, T
from ornament import strap
from shapely.geometry import Polygon
from site_levels import base

# Additional mapped footprints, including the three schools *west* of Finans Cd.
# The rough school rectangle in the context survey actually falls on the IFM pavilions.
WEST = [(-558.5,-124),(-535.6,-108.5),(-516.5,-104.7),(-506.1,-104.8),(-500.3,-111.1),(-497.4,-116.4),(-495.6,-121.7),(-499.2,-130),(-514.4,-144.3),(-535.4,-157.4),(-545.4,-150.5),(-555,-136.5)]
EAST = [(-387.4,-259.5),(-388.2,-244.5),(-386.2,-233.6),(-379.8,-221.9),(-372.2,-213.4),(-363.8,-207.3),(-354.7,-202.8),(-345,-200.2),(-336.8,-202.6),(-331,-254.4),(-381.3,-262.4)]
SCHOOLS = [
    [(-545,67.3),(-511.3,66.3),(-512.1,59.2),(-511.8,23.5),(-529.7,23.6),(-543.1,24.5),(-550.8,55.1)],
    [(-513.1,-15.2),(-531,-15.2),(-531.3,19.1),(-513.4,19.1)],
    [(-545.7,-69.6),(-532.4,-44.3),(-542.3,-20.2),(-531,-15.2),(-513.1,-15.2),(-512.5,-69.7)]]
PAVILIONS = [
    [(-255.5,-191.3),(-235.7,-191.1),(-235.6,-196.9),(-233.9,-196.8),(-233.7,-206.7),(-234.8,-206.7),(-234.4,-225.1),(-254.7,-225.3)],
    [(-223.7,-191.4),(-205.4,-191.2),(-205.3,-198.8),(-204.6,-198.8),(-204.4,-207.8),(-202,-207.8),(-201.9,-216.2),(-214.5,-216.3),(-214.5,-218.5),(-223.4,-218.6),(-223.4,-217),(-224.3,-217),(-224.5,-206.9),(-225.7,-207),(-225.9,-197.2),(-223.6,-197.2)],
    [(-223.5,-259.2),(-223.8,-240.6),(-168.7,-240.3),(-168.4,-258.9)]]
TRAFIK = [(-93,-201.6),(-27.5,-226.5),(-61.7,-327.5),(-113.8,-307.8),(-105.3,-282.6),(-118.7,-277.5)]
NIDA = [(-601.7,725.8),(-583.5,731.9),(-582.1,727.3),(-574.8,729.8),(-575.3,731.2),(-564.4,734.9),(-555,705.4),(-566,701.7),(-566.4,703.2),(-573.2,700.9),(-574.6,705.4),(-593,699.3),(-596.6,710.4),(-590.7,712.4),(-592.4,717.6),(-598.4,715.5)]
WHITE = (232,231,225)


def palette(m, near):
    m.mat("Ivory","Concrete",WHITE)
    m.mat("Sand","Limestone",(201,187,164))
    m.mat("Pearl","Metal",(195,195,190))
    m.mat("Lead","Metal",(129,141,153),.08,smooth=28)
    m.mat("Glass","Glass",(89,123,147),.19)
    m.mat("Smoke","Glass",(54,72,82),.13)
    m.mat("Blue","Glass",(94,121,150),.2)
    m.mat("Graphite","Metal",(60,65,73))
    m.mat("Gold","Metal",(220,168,52),.12)
    m.mat("Red","CeramicTiles",(180,80,57))
    m.mat("Clay","Concrete",(183,177,165))
    m.mat("Orange","SmoothPlastic",(221,131,62))
    m.mat("Walnut","Wood",(98,65,54))
    if near:
        m.mat("Teal","Glass",(67,146,154),.15)
        m.mat("Green","Grass",(131,158,62))
        m.mat("Pink","Metal",(185,62,107))
        m.mat("Rail","Glass",(118,161,162),.12,.52)
        m.mat("Silver","Metal",(157,164,172))
        m.mat("Screen","Metal",(196,198,193),.05)
        m.mat("Balcony","Concrete",(166,161,147))
    else:
        m.mat("Verge","Grass",(125,138,90))
        m.mat("Ochre","SmoothPlastic",(213,162,93))
        m.mat("Sky","Glass",(131,151,165),.2)
        m.mat("Slate","Metal",(118,136,154))
        m.mat("Taupe","Concrete",(163,144,126))
        m.mat("Haze","SmoothPlastic",(160,167,172))
        m.mat("Carmine","Metal",(184,45,52))


def foot(r):
    return min(terrain(*e.plan(t)) for e in edges(r) for t in bays(e.L,5)) - 1


def solid(m, r, y, key, roof=None, low=None):
    a = min(foot(r), y-1, low if low is not None else y)
    m.prism(key,r,a,y,top_key=roof)
    m.collider(r,a,y)


def mix(a,b,t):
    return tuple(s+(v-s)*t for s,v in zip(a,b))


def scale(r,c,f):
    return [mix(c,p,f) for p in r]


def dome(m,x,z,r,y,h,n=16):
    m.lathe("Lead",x,z,[(r*cos(a),y+h*sin(a)) for a in np.linspace(0,pi/2,4 if n<=12 else 7)],n)


def minaret(m,x,z,low,top,near):
    s = 1 if near else 1.62
    tip = top - (7 if near else 11)
    m.lathe("Ivory",x,z,[(2.1*s,low),(2.1*s,low+10),(1.36*s,low+13),(s,tip)],16)
    m.lathe("Graphite",x,z,[(s,tip-.23),(1.15*s,tip),(.11,top-1)],16)
    m.collider(circle(x,z,1.45*s,8),low,tip)
    for j in range(1 if near else 3):
        y = tip-5*s-j*9
        m.lathe("Ivory",x,z,[(s,y-3.7),(1.25*s,y-3.5),(1.28*s,y-3.2),(1.7*s,y-1.7),
                              (1.94*s,y-1.5),(1.94*s,y),(.92*s,y)],16)
        for e in edges(circle(x,z,1.94*s,16)) if near else ():
            m.panel("Clay",e,.11,e.L-.11,y-1.18,y-.22,.07)
            if near:
                m.tri("Pearl",e.at(0,y-1.5),e.at(e.L,y-1.5),e.at(e.L/2,y-2.75,-.32))
    if near:
        for e in edges(circle(x,z,1.1,16)):
            m.panel("Teal",e,.08,e.L-.08,tip-.85,tip-.16,.08)
        m.lathe("Ivory",x,z,[(1.04,tip-.2),(1.2,tip-.14),(1.2,tip),(.92,tip)],16)
    finial(m,x,z,top-1.4,1.55)


def finial(m,x,z,y,h):
    m.lathe("Gold",x,z,[(r*h,y+k*h) for r,k in [(.14,0),(.06,.22),(.14,.36),(.05,.43),(.1,.53),(.04,.62),(.012,1)]],8)


def archway(m,e,t,r,spring,h,d,width,striped=False,glass=None,pointed=0):
    """Voussoirs on a vertical plane. Leave the opening clear for an arcade."""
    def arc(a,w):
        return e.at(t+(r+w)*cos(a),spring+(h+w)*sin(a)*(1-pointed*abs(cos(a))),d)
    n = 14 if striped else 4 if m.name=="LandmarksFar" else 7
    for j in range(n):
        a,b = pi*j/n,pi*(j+1)/n
        m.quad("Graphite" if striped and j%2 else "Ivory",arc(a,0),arc(b,0),arc(b,width),arc(a,width))
        if glass:
            m.tri(glass,e.at(t,spring,d),arc(b,0),arc(a,0))


def porch(m,e,y,n,width,reach,striped=False):
    a = e.L/n
    outer = e.shifted(reach)
    for j in range(n+1):
        t = a*j
        post = circle(*outer.plan(t),width,8)
        m.prism("Ivory",post,y,y+4.97)
        m.collider(post,y,y+4.97)
        m.rib("Sand",outer,t-width-.11,t+width+.11,y+3.05,y+3.32,-width-.11,width+.11,"flrtbk")
        if j==n: continue
        for side in (outer,outer.flip()):
            archway(m,side,t+a/2,a/2-width,3.23+y,1.44,width,.34,striped,pointed=.3)
    # Return arches and stone spandrels carry the soffit over the portico.
    for t in (0,e.L):
        side = Edge(e.plan(t,0),e.plan(t,reach))
        if t==0: side = side.flip()
        for edge in (side,side.flip()):
            archway(m,edge,reach/2,reach/2-width,y+3.23,1.46,width,.4,striped,pointed=.3)
    # Closed haunches, cut to the outside of the arcs at both reveals.
    for j in range(n):
        cx = a*(j+.5)
        for face in (outer,outer.flip()):
            profile = [(cx+(a/2-width+.34)*cos(k),y+3.23+1.78*sin(k)*(1-.3*abs(cos(k))))
                       for k in np.linspace(0,pi,15 if striped else 8)]
            for (r,h),(l,g) in zip(profile,profile[1:]):
                m.quad("Ivory",face.at(l,g,width),face.at(l,y+5.12,width),
                       face.at(r,y+5.12,width),face.at(r,h,width))
    m.rib("Lead",e,-.58,e.L+.58,y+4.93,y+5.33,-.12,reach+.87)
    m.rib("Ivory",e,-.43,e.L+.43,y+5.33,y+5.83,-.15,reach+.14)
    if not striped: return
    for j in range(n):
        x,z = e.plan((j+.5)*a,reach*.51)
        dome(m,x,z,min(reach*.5,a*.485),y+5.83,1.55,12)
        finial(m,x,z,y+7.31,.84)


def near_mosque(m):
    x,z = -172.6,-204.4
    y = -5.45
    r = fillet(obb(x,z,20,21,18.5),3,1)
    plinth = obb(-176.1,-205.6,29,25,18.5)
    solid(m,plinth,y,"Pearl","Ivory",-11)
    solid(m,r,4.2,"Ivory","Lead",-11)
    m.moulding("Lead",r,[(0,3.86),(.41,4),(.41,4.36),(-.13,4.36),(-.13,4.2)])
    for e in edges(r,6):
        for j in (1,2,3):
            t = j*e.L/4
            door = e.n[0]<-.7 and j==2
            m.rib("Sand",e,t-.91,t+.91,y+.1 if door else y+1,y+3.91,0,.13)
            m.panel("Walnut" if door else "Smoke",e,t-.73,t+.73,y+.14 if door else y+1.2,y+3.68,.21)
            archway(m,e,t,.74,y+3.68,.61,.26,.18,True,"Smoke",.16)
            if door:
                for i in range(4):
                    for k in (-1,1):
                        u = t+k*.37
                        m.panel("Gold",e,u-.23,u+.23,y+.29+i*.8,y+.89+i*.8,.3)
            m.panel("Lead",e,t-.54,t+.54,.36,2.46,.14)
            archway(m,e,t,.54,2.46,.61,.14,.19,False,"Lead")
    porch(m,nearest(edges(r),-183,-208),y,3,.26,5.3,True)
    street = nearest(edges(plinth),-181,-193)
    for j in range(6):
        m.rib("Pearl",street,9,14,y-1.47,y-.23*j,0,.38*(j+1))
    # The eave shelters the gilded door and returns to the minaret base.
    front = nearest(edges(r),-175,-194)
    m.rib("Lead",front,7.7,13.96,-.5,-.22,0,2.29)
    m.rib("Ivory",front,8,13.91,-.86,-.5,0,1.89)
    for k in (9.1,12.9):
        m.beam("Graphite",front.at(k,-2.1,.1),front.at(k,-.49,1.95),.095)
    for a,b in [(-182.8,-196.2),(-178.5,-217.5)]:
        minaret(m,a,b,min(-9,foot(circle(a,b,2.1))),33.2,True)
    for a,b in obb(x,z,15.3,15.3,18.5):
        m.prism("Ivory",circle(a,b,1.15,10),4.2,6.48)
        dome(m,a,b,1.16,6.48,.86,10)
        finial(m,a,b,7.31,.65)
    drum = circle(x,z,8.84,24)
    m.prism("Graphite",drum,4.2,8.23)
    for e in edges(drum):
        m.panel("Pearl",e,.56,e.L-.56,5.56,7.22,.09)
        archway(m,e,e.L/2,e.L/2-.56,7.22,.57,.09,.13,False,"Pearl")
        slats(m,e,5.56,7.22,.38,"Lead",.062,.18)
    for h in [5.19,7.96]:
        m.moulding("Ivory",drum,[(0,h),(.21,h+.07),(.21,h+.22),(0,h+.22)])
    dome(m,x,z,8.65,8.23,4.6,32)
    for a in np.arange(16)*tau/16:
        outlined(m,"Graphite",[(x+8.69*cos(a)*cos(k),8.26+4.65*sin(k),z+8.69*sin(a)*cos(k)) for k in np.linspace(0,1.52,7)],.074)
    finial(m,x,z,12.74,2.05)


def iron(m,e,a,b,y,d):
    for h in (0,.93):
        m.panel("Graphite",e,a,b,y+h,y+h+.1,d)
    for t in bays(b-a,.27):
        m.panel("Graphite",e,a+t-.036,a+t+.036,y,y+1,d+.04)


def pavilion(m,r,i):
    y = 4.46-.13*i
    back = i==2
    solid(m,r,y,"Ivory","Clay",-14)
    roof = [obb(-244.8,-209,20.8,33,1),obb(-214,-205,20,26,1),r][i]
    m.prism("Ivory",offset(roof,1.33),y-.37,y+.31,bottom=True)
    hip(m,"Red",roof,y+.31,2.85,1.16)
    E = edges(r,4)
    front = nearest(E,-214 if i else -245,-191)
    for e in E:
        n = max(1,round(e.L/2.36))
        step = e.L/n
        m.panel("Sand",e,0,e.L,-9.7,-3.75,.06)
        m.rib("Pearl",e,0,e.L,-3.87,-3.63,0,.33,"ftb")
        for j in range(n):
            t = (j+.5)*step
            m.panel("Walnut",e,t-.63,t+.63,-6.85,-5.23,.16)
            archway(m,e,t,.63,-5.23,.91,.16,.13,False,"Smoke",.28)
            m.panel("Smoke",e,t-.48,t+.48,-6.75,-5.23,.24)
            m.panel("Walnut",e,t-.055,t+.055,-6.85,-5.08,.31)
            m.rib("Sand",e,t-.8,t+.8,-2.65,-.99,0,.12,"flrtb")
            m.panel("Walnut",e,t-.72,t+.72,-2.53,-1.09,.2)
            m.panel("Smoke",e,t-.62,t+.62,-2.43,-1.19,.28)
            m.panel("Walnut",e,t-.049,t+.049,-2.49,-1.11,.42)
            m.panel("Walnut",e,t-.7,t+.7,-1.78,-1.68,.35)
            if e is front and not back: continue
            m.panel("Smoke",e,t-.67,t+.67,.76,2.23,.1)
            archway(m,e,t,.67,2.23,.76,.1,.18,False,"Smoke")
        if e is front and not back:
            m.panel("Smoke",e,.3,e.L-.3,.28,y-.43,.1)
            for k in range(9):
                t = k*e.L/8
                m.fin("Ivory",e,t,.38,.2,y-.4,.06,.59)
                m.rib("Pearl",e,t-.28,t+.28,y-1.04,y-.38,.1,.86)
            iron(m,e,.2,e.L-.2,.29,.69)
            # Paired dark projecting timber oriels with pitched caps.
            for f in (.66,.83):
                t = e.L*f
                m.rib("Walnut",e,t-1.44,t+1.44,-3.41,.94,0,1.55)
                m.panel("Glass",e,t-.88,t+.88,-2.72,-.36,1.62)
                m.panel("Walnut",e,t-.08,t+.08,-2.72,-.36,1.7)
                iron(m,e,t-1.16,t+1.16,-3.08,1.91)
                m.rib("Pearl",e,t-1.5,t+1.5,-3.32,-3.08,0,2.08)
                hip(m,"Red",obb(*e.plan(t,.81),3,1.78),.94,.73,.18)
    if back:
        e = nearest(edges(r),-168,-250)
        # The arcaded gallery continues south along Altınordu over the high base.
        e = Edge(e.plan(-4,3.5),e.plan(e.L+13,3.5))
        q = [e.plan(t,d) for t,d in ((0,0),(e.L,0),(e.L,-5),(0,-5))]
        solid(m,q,-4.4,"Ivory",low=-20)
        porch(m,e.shifted(-4.5),-4.4,10,.27,4.45)
        for t in bays(e.L,3.8)[1:-1]:
            m.panel("Walnut",e,t-.7,t+.7,-10.6,-8.86,.1)
            m.panel("Smoke",e,t-.62,t+.62,-10.5,-8.97,.18)
            iron(m,e,t-1.4,t+1.4,-4.36,.21)


def hospital(m):
    r = poly_of(SURVEY[47])
    solid(m,r,1.8,"Ivory","Clay",-11)
    for e in edges(r,4):
        for a,b in cells(bays(e.L,2.72),1.16):
            for y in (-10.46,-6.75,-2.94):
                m.panel("Walnut",e,a,b,y,y+1.85,.08)
                m.panel("Smoke",e,a+.13,b-.13,y+.12,y+1.76,.16)
                m.panel("Pearl",e,a-.13,b+.13,y-.18,y,.22)
    for i in range(6):
        x = -310.4+7*i
        m.prism("Ivory",circle(x,-202,3.38,12),1.8,2.41)
        dome(m,x,-202,3.42,2.41,2.35,12)
        finial(m,x,-202,4.65,.78)
    for a,b,w in [((-309,-253),(-309,-207),4.7),((-304,-252),(-233,-252),8.78)]:
        barrel(m,Edge(a,b),w,1.8,3.6,"Lead")
    for i,r in enumerate(PAVILIONS): pavilion(m,r,i)
    court = [(-319,-264),(-166,-263),(-166,-229),(-194,-227),(-194,-187),(-319,-187)]
    solid(m,court,-7.57,"Clay",low=-17)
    for x in (-296,-273,-248,-220,-208):
        m.prism("Sand",obb(x,-190,8,1.27),-10,-5.13)
        m.prism("Green",obb(x,-190,7.64,1.11),-5.13,-4.53)
    for x,z in [(-256,-232),(-228,-206),(-197,-234),(-267,-231)]:
        m.prism("Ivory",obb(x,z,5,5),-7.57,-6.52)
        m.prism("Green",obb(x,z,4.66,4.66),-6.52,-5.91)
    for x,z in [(-285,-231),(-234,-233)]:
        solid(m,circle(x,z,4,8),-4.1,"Sand")
        dome(m,x,z,4.3,-4.1,2.57,8)
    wall = Edge((-193,-187),(-259,-187))
    for a,b in cells(bays(wall.L,3.8),.18):
        m.rib("Ivory",wall,a-.09,b+.09,-11,-5.47,-.55,0,"flrtk")
        m.panel("Lead",wall,a,b,-6.85,-5.78,.08)
        for j in range(5): m.panel("Pearl",wall,a,b,-6.78+j*.2,-6.67+j*.2,.14)
    m.collider(obb(-226,-187.27,66,.55),-11,-5.47)
    near_mosque(m)
    # Registration centre: the surveyed -15 is below grade at the uphill
    # corner. Put the lower floor under the hill and raise the central halls.
    solid(m,TRAFIK,-11.75,"Clay","Lead",-25)
    for e in edges(TRAFIK):
        for a,b in cells(bays(e.L,4.25),.78):
            for y in (-19.4,-15.76):
                m.panel("Smoke",e,a,b,y,y+2.46,.1)
                m.panel("Sand",e,a,b,y-.17,y,.17)
    for x,z,w,l in [(-88,-275,34,41),(-68,-236,24,34)]:
        q = obb(x,z,w,l,71)
        m.prism("Clay",q,-11.75,-9.31)
        m.moulding("Pearl",q,[(0,-9.81),(.27,-9.81),(.27,-8.96),(-.22,-8.96),(-.22,-9.31)])
        for e in edges(q):
            m.panel("Smoke",e,.25,e.L-.25,-11.57,-10.35,.1)
            slats(m,e,-11.57,-10.35,2.2)
    for j in range(3): m.prism("Graphite",obb(-48-j*3.3,-244-j*9,3,10,71),-11.75,-10.54)


def school(m):
    # The current model puts the centre of the viaduct at -515 (survey -497).
    # Keep the wings together on the outer pavement, clear of its guardrail.
    for i,raw in enumerate(SCHOOLS):
        r = [(x-12,z) for x,z in raw]
        y = (4,5.2,5.68)[i]
        low = foot(r)
        solid(m,r,y,"Pearl" if i!=2 else "Ivory","Clay",-21)
        m.moulding("Graphite",r,[(0,y-.68),(1.44,y-.68),(1.44,y+.22),(-.31,y+.22),(-.31,y)])
        c = Polygon(r).centroid
        m.prism("Lead",obb(c.x,c.y,6,7),y,y+1.3)
        if i!=2:
            m.flat("Green",obb(c.x,c.y+9.6,12,7.4),y+.08)
        for j in range(3):
            m.prism("Pearl",obb(c.x-2+2*j,c.y,1.55,3),y+1.3,y+1.94)
        E = edges(r)
        for e in E:
            if i and abs(e.p[1]+15.2)<.1 and abs(e.q[1]+15.2)<.1: continue
            if i==1 and e.n[1]>.9:
                m.panel("Gold",e,0,e.L,-15,y-.68,.1)
            a = y-11.44
            m.rib("Graphite",e,.66,e.L-.66,a,y-.72,0,.29)
            for j,(u,v) in enumerate(cells(bays(e.L,1.54,1.03,e.L-1.03),.12)):
                for k in range(3):
                    h = a+.22+3.38*k
                    m.panel("Gold" if i and (j*7+k)%23==2 else "Glass",e,u,v,h,h+3.18,.37)
                    m.panel("Graphite",e,u,v,h+2.22,h+2.33,.46)
            if i:
                for j,(u,v) in enumerate(cells(bays(e.L,2.7,.57,e.L-.57),.47)):
                    m.panel("Smoke",e,u,v,a-7.4,a,.11)
                    m.fin("Gold" if j%3!=1 else "Graphite",e,u-.2,.38,a-7.4,a,0,.62,"b")
                    m.panel("Lead",e,u,v,a-3.82,a-3.56,.19)
            else:
                m.rib("Graphite",e,.38,e.L-.38,a+3.21,a+3.77,0,.81)
        e = nearest(E,-524,c.y)
        m.rib("Graphite",e,.24,e.L-.24,y-1.42,y-.67,0,2.53)
        m.sign(e,e.L/2,y-1.02,2.63,min(28,e.L-1),.7,"İSTANBUL FİNANS MERKEZİ " + ("ANAOKULU" if not i else "İLKOKULU - ORTAOKULU"),WHITE)
        for t in bays(e.L,5.4)[1:-1]:
            m.beam("Ivory",e.at(t-1.1,min(low,-17),1.9),e.at(t,y-1.42,1.9),.54)
    # Split-stone nursery base, car gate and recessed yard.
    solid(m,[(-568,22),(-550,22),(-550,67),(-573,66)],-11.8,"Silver","Clay",-29)
    ramp = Edge((-573,64),(-568,24))
    m.rib("Graphite",ramp,3,17,-23,-14,0,.24)
    slats(m,ramp,-23,-14,2.95,"Lead",.18,.34)
    for j in range(6):
        m.panel("Lead",ramp,3,17,-22.25+j*1.35,-22.08+j*1.35,.42)
    gate = Edge((-593,18),(-589,0))
    g = max(terrain(*gate.plan(t,d)) for t in (0,gate.L) for d in (0,-7))+6.2
    m.rib("Walnut",gate,0,gate.L,g,g+1.5,-7,.25,"flrtbk")
    for t in [1,gate.L-1]:
        q = [gate.plan(t+d,u) for d,u in [(-.86,0),(.86,0),(.86,-7),(-.86,-7)]]
        solid(m,q,g,"Clay")
    m.collider([gate.plan(t,d) for t,d in [(0,0),(gate.L,0),(gate.L,-7),(0,-7)]],g,g+1.5)
    m.sign(gate,gate.L/2,g+.74,.36,17.6,1,"İFM İLKOKULU - ORTAOKULU",WHITE)


# The surveyed S is split at the vertical bridge slot. Each half tapers
# independently. Keep the inner jambs fixed as the outer edges sweep in.
PLAN = SURVEY[42]["poly"]
FRONT = [[(-462.8,-193.85),PLAN[2],PLAN[1],PLAN[0]],
         [(-459,-197.5),PLAN[4],PLAN[5],PLAN[6],PLAN[7]]]
BACK = [[(-465.5,-210.3),PLAN[13],PLAN[14]],
        [(-462.4,-214),PLAN[11],PLAN[10],PLAN[9],PLAN[8]]]


def along(path,t):
    k = min(len(path)-2,int(t*(len(path)-1)))
    return mix(path[k],path[k+1],t*(len(path)-1)-k)


def wing(i,f):
    w = 1-(.31 if not i else .56)*(1-(1-f)**2.35)
    return [along(FRONT[i],w*t/6) for t in range(7)] + [along(BACK[i],w*t/6) for t in range(6,-1,-1)]


def slats(m,e,y0,y1,pitch,key="Pearl",width=.095,d=.09):
    for t in bays(e.L,pitch)[1:-1]:
        m.panel(key,e,t-width/2,t+width/2,y0,y1,d)


def outlined(m,key,points,w):
    for p,q in zip(points,points[1:]):
        m.beam(key,p,q,w,caps=False)


def ladder(m,at,lo,hi):
    # Pierced ring ladders. Triangular interstices between tangent circles.
    n = round((hi-lo)/2.55)
    step = (hi-lo)/n
    for i in range(n):
        y = lo+i*step
        for sign in (-1,1):
            # Four-way junctions between the circular openings.
            a = at(sign*.05,y)
            b = at(sign*.57,y+.29)
            c = at(sign*1.15,y+.14)
            d = at(sign*.94,y-.17)
            q = [a,b,c,d]
            m.quad("Ivory",*(q if sign==1 else q[::-1]))
        for j in range(10):
            def arc(k,r):
                a = tau*k/10
                return at(1.16*r*cos(a),y+step*(.5+.5*r*sin(a)))
            m.quad("Ivory",arc(j,1),arc(j,.85),arc(j+1,.85),arc(j+1,1))
    for x in (-1.21,1.21):
        outlined(m,"Ivory",[at(x,y) for y in np.linspace(lo,hi,15)],.28)


def shell(m,i,top,count):
    def ring(y):
        return wing(i,min(1,(y-10)/(top-10)))
    def face(y,k):
        r = ring(y)
        e = Edge(r[k],r[(k+1)%14])
        return e.flip() if i else e
    def point(k,t,y,d):
        e = face(y,k)
        return e.at((1-t if i else t)*e.L,y,d)
    def patch(key,k,t0,t1,y0,y1,d):
        p = [point(k,t,y,d) for t,y in ((t0,y0),(t0,y1),(t1,y1),(t1,y0))]
        m.quad(key,*(p[::-1] if i else p))
    h = (top-10)/count
    m.collider(wing(i,0),10,top)
    for j in range(count):
        y = 10+j*h
        for k in range(14):
            back = 7<=k<=12
            patch("Silver" if back else "Smoke" if k<5 else "Glass",k,0,1,y,y+h,0)
            if back:
                patch("Pearl",k,.12,.145,y,y+h,.095)
                if (3*j+k)%13==0:
                    key = ("Pink","Teal","Gold","Green","Orange")[(j+2*k)%5]
                    horiz = (k+j)%3==1
                    patch(key,k,.08 if horiz else .43,.93 if horiz else .56,y+.36,y+(.99 if horiz else h-.12),.185)
            elif k<5:
                e = face(y,k)
                m.rib("Balcony",e,-.05,e.L+.05,y,y+1.27,-.48,.84,"ftb")
                m.panel("Balcony",e,.16,e.L*.74,y+1.27,y+h-.56,.21)
                m.panel("Lead",e,.06,e.L-.06,y+h-.43,y+h-.24,.19)
                m.panel("Lead",e,.15,e.L-.15,y+1.56,y+1.7,.31)
                m.panel("Pearl",e,0,e.L,y+.87,y+1.02,.93)
                for u in (.23,.76): patch("Lead",k,u,u+.025,y+1.28,y+h,.12)
            elif k<13:
                e = face(y,k)
                m.rib("Ivory",e,-.13,e.L+.15,y,y+.28,-.5,1.2,"ftb")
                for t in np.linspace(0,1,10 if k==6 else 5,endpoint=False):
                    patch("Graphite",k,t,t+.008,y+.28,y+h,.1)
    def pier(outer):
        def at(t,y):
            e = face(y,4 if outer else 0)
            u = e.L-1.4 if outer else 1.4
            return e.at((e.L-u if i else u)+t,y,1.56)
        return at
    ceiling = top+(11 if i else 14)
    for outer in (False,True): ladder(m,pier(outer),10,top)
    cap = ring(top)
    m.flat("Lead",cap,top)
    # Open net crowns with slender vertical stanchions and a raking top chord.
    a,b = pier(False)(0,top),pier(True)(0,top)
    e = Edge((a[0],a[2]),(b[0],b[2]))
    if i: e = e.flip()
    for t in bays(e.L,2.45):
        m.beam("Ivory",e.at(t,top-.3),e.at(t,ceiling),.22)
    for y in [top,ceiling-4.6,ceiling]:
        m.beam("Ivory",e.at(0,y),e.at(e.L,y),.26)
    for a,b in zip(bays(e.L,2.45),bays(e.L,2.45)[1:]):
        for y in np.linspace(ceiling-4.5,ceiling-1.5,3):
            for u,v in [(a,b),(b,a)]:
                m.beam("Ivory",e.at(u,y),e.at(v,y+1.5),.11,caps=False)
    if not i:
        m.sign(e,e.L/2,ceiling-2.4,.35,e.L*.94,4.45,"SARPHAN\nFİNANSPARK",WHITE)
    end = face(top,6)
    m.rib("Silver",end,.2,5.8,top,ceiling-2,-3,.03,"flrtk")
    # Service cabins behind the net, hoist rails, secondary chord.
    m.prism("Graphite",obb(*end.plan(8,-7),5,4,-30),top,top+3)
    m.prism("Silver",obb(*end.plan(5,-10),7,7,-30),top,top+6.38)
    m.beam("Ivory",e.at(0,ceiling-1),e.at(e.L,ceiling+1.28),.35)
    for u in (.06,.94):
        m.beam("Ivory",e.at(e.L*u,top-1),e.at(e.L*u,ceiling,-2.4),.36)
        m.beam("Ivory",e.at(e.L*u,ceiling,-2.4),e.at(e.L*u,ceiling),.35)
    m.beam("Lead",end.at(8,top+1,-7),end.at(8,top+11,-7),.46)
    m.beam("Pearl",end.at(8,top+11,-10),end.at(8,top+11,2),.42)


def finans(m):
    # The visible crown screen is at 172. The narrower machinery shaft rises above it.
    core = [(-463.8,-197),(-460.5,-200.3),(-464.4,-216.7),(-470.8,-211.5)]
    solid(m,core,181,"Graphite")
    m.prism("Lead",offset(core,-.37),181,183)
    for e in edges(core):
        for t in bays(e.L,1.1)[1:-1]:
            m.fin("Lead",e,t,.34,10,181,0,.53,"t")
    rear = nearest(edges(core),-468,-214)
    m.sign(rear,rear.L/2,142,.72,3,63,"\n".join("SARPHAN FİNANSPARK"),WHITE)
    slot = Edge(FRONT[1][0],FRONT[0][0])
    for j in range(16):
        y = 11+8.5*j
        m.rib("Balcony",slot,-.35,slot.L+.35,y,y+.46,-4,.72,"ftb")
        if j%3:
            m.panel("Glass",slot,-.14,slot.L+.14,y+.46,y+8.5,.29)
            slats(m,slot,y+.46,y+8.5,1.35,"Lead",.13,.37)
    shell(m,0,158,43)
    shell(m,1,145,39)


def face(m,key,pts,n):
    """Flat convex polygon turned toward n."""
    a,b,c = (np.array(q) for q in pts[:3])
    if np.dot(np.cross(b-a,c-a),n)<0: pts = pts[::-1]
    for b,c in zip(pts[1:],pts[2:]): m.tri(key,pts[0],b,c)


def bar(m,key,a,b,w,n):
    a,b = np.array(a),np.array(b)
    k = np.cross(b-a,n)
    k = k*w/2/np.linalg.norm(k)
    face(m,key,[tuple(q) for q in (a-k,b-k,b+k,a+k)],n)


def sail_shell(m,west,top):
    # Longitudinal section through the valley frame, curved trellis and
    # perforated foot. A second, narrower rib bounds the open side.
    x,z,yaw = (-548,-140,34) if west else (-334,-228,186)
    u,v = cos(radians(yaw)),sin(radians(yaw))
    span = 19 if west else 24
    def p(s,t,y):
        return (x+s*u-t*v,y,z+s*v+t*u)
    h = top+(6.6 if west else 7)
    rear = -5.9 if west else -1.55
    # Roof surface has a shallow transverse camber.
    def roof(s,t):
        return p(s,t,h-1.8*(t/span)**2-.0016*(s-20)**2)
    for a,b in zip(range(0,40,4),range(4,44,4)):
        for j in range(8):
            t,w = span*(j/4-1),span*((j+1)/4-1)
            q = [roof(s,d) for s,d in ((a,t),(b,t),(b,w),(a,w))]
            for k in (0,1): m.beam("Ivory",q[k],q[k+2],.17,caps=False)
    for t in (-span,span):
        outlined(m,"Ivory",[roof(s,t) for s in np.linspace(rear,40,10)],.4)
    for j in range(9):
        t = span*(j/4-1)
        outlined(m,"Ivory",[p(rear,t,top-2),roof(rear,t),roof(0,t)],.23)
    for s in (rear,0,40):
        outlined(m,"Ivory",[roof(s,t) for t in np.linspace(-span,span,9)],.38)
    if west:
        cx,_,cz = p(11,0,h)
        m.prism("Clay",circle(cx,cz,9.6),h-.82,h+.15,bottom=True)
    # Solid diamond screen and oval openings on the two curved legs.
    for side in (1,-1):
        broad = side==(1 if west else -1)
        w = 5.2 if broad else 2
        def arch(t,f):
            a = f*pi/2
            s = 40+(19 if west else 22)*sin(a)
            d = side*(span-w)*(1-.54*f)+t
            return p(s,d,10+(roof(40,side*(span-w)+t)[1]-10)*cos(a))
        for t in (-w,w):
            outlined(m,"Ivory",[arch(t,f) for f in np.linspace(0,1,17)],.46)
        for j in range(5):
            def pt(a,r):
                return arch(w*r*cos(a),(j+.5+.5*r*sin(a))/5)
            for k in range(16):
                a,b = k*tau/16,(k+1)*tau/16
                def frame(a):
                    return pt(a,1/max(abs(cos(a)),abs(sin(a))))
                q = [frame(a),frame(b),pt(b,.78),pt(a,.78)]
                m.quad("Screen",*q)
                m.quad("Screen",*q[::-1])
                m.beam("Ivory",q[2],q[3],.21,caps=False)
            for k in (-1,1):
                outlined(m,"Ivory",[arch(w*k,(j+f)/5) for f in np.linspace(0,1,4)],.13)
    # The sheer valley bay continues to the crown, hiding the terrace bands
    # on this side only. Close both cheeks back to the horizontal floors.
    front = Edge(p(rear,-span,10)[::2],p(rear,span,10)[::2]).flip()
    bay = [front.p,front.q,front.plan(front.L,-10),front.plan(0,-10)]
    m.prism("Blue",bay,10,top+.3,top_key="Lead")
    for e in edges(bay):
        slats(m,e,10,top+.3,1.45,"Graphite",.072)
        for y in np.arange(10.2,top,1.65):
            m.panel("Graphite",e,0,e.L,y,y+.08,.16)
    # The valley window: a broad flat frame with a close diagonal net.
    out = (-u,0,-v)
    lo,hi,wide = 10,h-7.2,7.4
    def net(at,nx,ny):
        for a in range(nx):
            for b in range(ny):
                q = [at((a+k)/nx,(b+l)/ny) for k,l in ((0,0),(1,0),(1,1),(0,1))]
                bar(m,"Ivory",q[0],q[2],.24,out)
                bar(m,"Ivory",q[1],q[3],.24,out)
    for side in (-1,1):
        def pier(f,g,d=.12):
            y = lo+(hi-lo)*g
            return p(rear-d,side*(span-(wide+1.5*(1-g))*f),y)
        q = [pier(f,g,0) for f,g in ((0,0),(1,0),(1,1),(0,1))]
        face(m,"Screen",q,out)
        face(m,"Screen",q,(u,0,v))
        net(pier,2,round((hi-lo)/4.4))
        for f in (0,1): bar(m,"Ivory",pier(f,0,.2),pier(f,1,.2),.5,out)
        # Pointed door at the foot; three portholes on the southern pier.
        def hole(cx,cy,pts): face(m,"Smoke",[pier(cx+a/wide,(cy+b-lo)/(hi-lo),.26) for a,b in pts],out)
        hole(.5,lo,[(-1.6,0),(1.6,0),(1.6,3.4),(.9,5.3),(0,6.2),(-.9,5.3),(-1.6,3.4)])
        if side>0:
            for k in range(3): hole(.5,lo+9+4.2*k,[(1.35*cos(a),1.35*sin(a)) for a in np.arange(10)*tau/10])
    def crest(f,g,d=.12):
        t = span*(2*f-1)
        return p(rear-d,t,hi+(roof(rear,t)[1]-hi)*g)
    for k in range(10):
        q = [crest(a,b,0) for a,b in ((k/10,0),((k+1)/10,0),((k+1)/10,1),(k/10,1))]
        face(m,"Screen",q,out)
        face(m,"Screen",q,(u,0,v))
    net(crest,10,2)
    bar(m,"Ivory",crest(0,0,.2),crest(1,0,.2),.5,out)


def sail(m,r,west):
    c = (-531,-131) if west else (-355,-236)
    top,n = (54,10) if west else (36,7)
    r = fillet(r,4,2)
    m.collider(r,10,top)
    h = (top-10)/n
    for j in range(n):
        y = 10+j*h
        q = scale(r,c,1-.15*j/n)
        m.prism("Glass",q,y,y+h,top_key="Lead")
        for e in edges(q,1.8):
            slats(m,e,y,y+h,1.54,"Graphite",.1)
        m.moulding("Ivory",q,[(-.5,y),(1.44,y),(1.44,y+.46),(-.16,y+.46)])
        m.wall("Rail",offset(q,1.22),y+.46,y+1.52)
    roof = scale(r,c,.84)
    m.moulding("Ivory",roof,[(-.5,top-.55),(.95,top-.55),(.95,top+.32),(-.4,top+.32),(-.4,top)])
    m.prism("Pearl",obb(*c,14,9,34 if west else 7),top,top+3)
    sail_shell(m,west,top)


# Long return down the valley, and the sinuous shopfront behind the ring road.
VALLEY = spline([(-563,-91),(-567,-124),(-547,-156),(-507,-198),(-456,-247),(-423,-268),(-384,-268),(-324,-259)],4)
SHOPS = spline([(-324,-194),(-348,-190),(-384,-188),(-412,-184),(-439,-165),(-480,-129),(-501,-101),(-508,-88)],4)
DECK = ccw(VALLEY+SHOPS)


def retaining(m):
    # Two battered terraces. Lay flat-topped hexagons in a staggered bond.
    for d,a,b in [(5.4,-46,-34),(3.5,-34,-26)]:
        q = offset(DECK,d)[:20]
        r = q + offset(DECK,-.8)[:20][::-1]
        solid(m,r,b,"Clay",low=a)
        m.moulding("Pearl",q,[(0,b-.52),(.21,b-.52),(.21,b+.16),(-.35,b+.16),(-.35,b)],closed=False)
        for x,z in zip(q,q[1:]):
            e = Edge(x,z)
            if min(terrain(*x),terrain(*z))>b: continue
            rows = round((b-a)/1.85)
            h = (b-a)/rows
            n = max(1,round(e.L/(.866*h)))
            w = e.L/n
            for j in range(n):
                t = (j+.5)*w
                for k in range(rows-j%2):
                    y = a+(k+.5+.5*(j%2))*h
                    pts = [(t+.635*w*cos(l*pi/3),y+.546*h*sin(l*pi/3)) for l in range(6)]
                    for l in (0,1,2):
                        strap(m,"Lead",e,pts[l],pts[l+1],.065,.08)


def barrel(m,e,w,y,rise,key,n=12):
    # A half ellipse extruded along the hall. Close the gables.
    rows = [[e.at(t,y+rise*sin(a),w*cos(a)) for a in np.linspace(0,pi,n+1)] for t in (0,e.L)]
    m.surface(key,rows)
    for j,row in enumerate(rows):
        for a,b in zip(row,row[1:]):
            m.tri(key,e.at(j*e.L,y),*( (a,b) if j else (b,a) ))
    for t in bays(e.L,4.5):
        outlined(m,"Graphite",[e.at(t,y+rise*sin(a)+.075,w*cos(a)) for a in np.linspace(0,pi,n+1)],.14)


def podium(m):
    retaining(m)
    low = foot(DECK)
    # A deep undercroft at the road with an unbroken soffit across the shops.
    inner = offset(DECK,-2.5)
    r = DECK[:len(VALLEY)]+inner[len(VALLEY):]
    m.collider(r,low,10)
    m.wall("Clay",r,low,-25.8)
    m.prism("Ivory",DECK,8.6,10,bottom=True,top_key="Clay")
    m.moulding("Balcony",DECK,[(0,8.75),(1.25,8.85),(1.25,9.72),(0,9.72)])
    m.wall("Rail",offset(DECK,-.28),10,11.25)
    m.moulding("Lead",DECK,[(-.32,11.17),(-.2,11.18),(-.2,11.29),(-.32,11.29)])
    for e in edges(r):
        x,z = e.plan(e.L/2)
        shop = (x>-510 and z>-184) or (x>-414 and z>-203)
        if not shop:
            sill = -5.2 if -537<x<-505 and z<-165 else -7.2 if x<-417 and x>-537 and z<-165 else -25.8
            west = x<-540 and z>-150
            if west: sill = -13 if z<-118 else -15.5
            if sill>-25.8:
                m.panel("Silver",e,0,e.L,-25.8,sill)
                slats(m,e,-25.8,sill,3.5,"Lead",.12)
                m.panel("Graphite",e,.4,e.L-.4,sill-2.1,sill-.35,.18)
            if west and z<-118:
                # Closed louvre field between the two glazed bays.
                m.panel("Lead",e,0,e.L,sill,8.6)
                for y in np.arange(sill+.2,8.4,.95): m.panel("Graphite",e,0,e.L,y,y+.4,.12)
                continue
            m.panel("Glass",e,0,e.L,sill,8.6)
            slats(m,e,sill,8.6,1.32,"Graphite",.075)
            for y in np.arange(8.23,sill,-1.4):
                m.panel("Graphite",e,0,e.L,y,y+.08,.17)
            continue
        floor_y = base(x,z)+.9
        m.panel("Pearl",e,0,e.L,-25.8,floor_y)
        m.panel("Smoke",e,0,e.L,floor_y,8.6)
        step = [e.plan(t,d) for t,d in [(0,0),(e.L,0),(e.L,3.65),(0,3.65)]]
        solid(m,step,floor_y,"Clay",low=floor_y-4)
        slats(m,e,floor_y,8.6,1.38,"Pearl",.095)
        for y in (3.1,4.5,4.86,5.18,7.86):
            m.rib("Lead",e,0,e.L,y,y+.12,0,.24,"ftb")
        for a,b in cells(bays(e.L,8),.2):
            t = (a+b)/2
            if b-a>3:
                m.rib("Graphite",e,t-1.15,t+1.15,floor_y,floor_y+3.2,0,.26)
                for k in (-1,0):
                    m.panel("Glass",e,t+k+.05,t+k+.95,floor_y+.1,floor_y+3,.34)
                    u = t+.14*(2*k+1)
                    m.fin("Pearl",e,u,.06,floor_y+1,floor_y+1.62,.35,.49,"tb")
                post = circle(*e.plan(a,1.48),.37,10)
                m.wall("Silver",post,low,8.6)
                m.collider(post,low,8.6)
    # The set-back valley terrace has a fenced court and planted pockets.
    m.flat("Green",[(-461,-239),(-427,-262),(-393,-262),(-393,-240),(-413,-237),(-444,-232)],10.081)
    court = obb(-425,-249,27,13,-12)
    m.flat("Red",court,10.16)
    m.flat("Lead",offset(court,-1.23),10.22)
    for e in edges(court):
        for t in bays(e.L,3.2):
            m.beam("Graphite",e.at(t,10),e.at(t,12.42),.09,caps=False)
        m.beam("Graphite",e.at(0,12.42),e.at(e.L,12.42),.11,caps=False)
        m.beam("Ivory",e.at(1.64,10.28,-1.64),e.at(e.L-1.64,10.28,-1.64),.092,caps=False)
    b = nearest(edges(court),-411,-252)
    m.rib("Pearl",b,1.72,b.L-1.72,10.24,11.03,-13.6,-13.52,"fkt")
    for x,z in [(-453,-232),(-412,-225),(-541,-104)]:
        m.prism("Green",circle(x,z,4.6,14),10,10.19)
    # Roof garden, pool, glass-roofed barrel hall.
    m.flat("Green",[(-507,-164),(-499,-175),(-473,-178),(-465,-159),(-494,-129),(-509,-132)],10.08)
    m.prism("Ivory",circle(-488,-151,10.3,32),10,10.48)
    m.flat("Teal",circle(-488,-151,9.6,32),10.54)
    hall = Edge((-471,-165),(-429,-191))
    hall_plan = [hall.plan(t,d) for t,d in ((0,6),(hall.L,6),(hall.L,-6),(0,-6))]
    m.prism("Smoke",hall_plan,10,14.6)
    m.collider(hall_plan,10,14.6)
    for e in edges(hall_plan):
        slats(m,e,10,14.6,2.35,"Graphite",.15)
    barrel(m,hall,6,14.6,2.45,"Glass")
    for i,pt in enumerate(((-498,-144),(-474,-153),(-447,-171),(-420,-185))):
        m.prism("Ivory",obb(*pt,7,1.6,-39),10,10.68)
        m.prism("Green",obb(*pt,6.7,1.3,-39),10.68,11.32)


def dither(*k):
    """Repeatable noise in 0..1."""
    v = 2166136261
    for a in k:
        v = (v^(a+7))*16777619&0xffffffff
        v = (v^v>>13)*1274126177&0xffffffff
    return (v^v>>16)/2**32


def meridian(m,i):
    b = SURVEY[i]
    r = b["poly"][:]
    if i==1: del r[5]  # 30 cm survey kink on an otherwise straight end
    def level(f):
        a = (.42,.14,.39,.26)[i]*(1-(1-f)**2.6)
        q = r[:]
        pairs = [(0,1),(4,3),(5,6),(9,8)] if i==0 else [(0,9),(1,2),(5,4),(6,7)]
        for j,k in pairs:
            # B descends in broad steps towards its southern tip.
            t = .86*f**.74 if i==1 and j in (5,6) else a
            q[j] = mix(r[j],r[k],t)
        return ccw(q)
    y,top = b["base_y"],b["top_y"]
    n = [52,21,42,20][i]
    band = [6.9,3,5.7,3.4][i]
    h = (top-band-y)/n
    solid(m,r,y,"Graphite")
    m.collider(r,y,top)
    for j in range(n):
        t = j/n
        y0 = y+j*h
        a = level(t)
        colour_t = t if i in (0,2) else t*.53
        # Recessed apartment windows, projecting balcony soffit, coloured fascia.
        m.prism("Sky",a,y0,y0+h,top_key="Clay")
        # The colours dissolve into each other flat by flat, orange to grey.
        o = offset(a,.98)
        for k in range(len(a)):
            l = (k+1)%len(a)
            parts = 3 if hypot(a[l][0]-a[k][0],a[l][1]-a[k][1])>22 else 1
            for w in range(parts):
                pick,mixed = dither(i,j,k,w),dither(i+9,j,k,w)
                v = colour_t+(pick-.5)*.17
                tone = "Orange" if v<.23 else "Ochre" if v<.32 else "Slate" if v<.56 or mixed<.25 else "Haze"
                if v<.23 and mixed<.16: tone = "Haze"
                (ax,az),(bx,bz),(cx,cz),(dx,dz) = (mix(o[k],o[l],w/parts),mix(o[k],o[l],(w+1)/parts),mix(a[k],a[l],w/parts),mix(a[k],a[l],(w+1)/parts))
                lo,hi = y0+.03,y0+1.08
                m.quad(tone,(ax,lo,az),(ax,hi,az),(bx,hi,bz),(bx,lo,bz))
                m.quad(tone,(ax,hi,az),(cx,hi,cz),(dx,hi,dz),(bx,hi,bz))
                m.quad(tone,(cx,lo,cz),(ax,lo,az),(bx,lo,bz),(dx,lo,dz))
        for e in edges(a,3.5):
            # End walls recede every floor. On the long wings most mullions
            # continue vertically across storeys and can share a single quad.
            if e.L<20 and i in (0,2) and e.L>13: slats(m,e,y0+1.08,y0+h,4,"Graphite",.18)
            if e.L>22:
                for jx in (1,3):
                    tx = jx*e.L/4
                    m.panel("Slate" if t>.54 else "Sky",e,tx-.6,tx+.6,y0+1.11,y0+h-.24,.13)
            if e.L>16:
                u = .26*e.L if e.n[0]>0 else .68*e.L
                m.panel("Slate",e,u,u+1.6,y0,y0+h,.17)
                m.panel("Lead",e,u-.15,u+2.95,y0+.12,y0+.79,1.08)
    q = level(1)
    m.prism("Haze",q,top-band,top-1.1,top_key="Lead")
    m.moulding("Haze",q,[(0,top-1.42),(.64,top-1.36),(.64,top),(-.34,top),(-.34,top-1.1)])
    for e in edges(q,7):
        if i==0 and e.L>28 and e.p[1]+e.q[1]<856:
            m.sign(e,e.L*.5,top-3.26,.8,e.L*.91,5.05,"VARYAP\nMERIDIAN",(49,51,51))
        elif i or e.L>18:
            m.panel("Graphite",e,2,e.L*.59,top-band+.73,top-band+1.64,.11)
    if i==0:
        east = nearest(edges(q),-378,404)
        step = [east.plan(t,d) for t,d in [(0,0),(east.L,0),(east.L,-13),(0,-13)]]
        m.prism("Haze",step,top-.94,top+1.04,top_key="Lead")
    c = Polygon(q).representative_point()
    m.prism("Lead",obb(c.x,c.y,7,7,4),top-1.1,top+.64)


def far_mosque(m):
    # Rectified satellite-17: hall 39 x 56 with minarets on its four corners.
    # They project onto motorway-19 with one common heading error of 1.2 deg.
    yaw = 16
    deck = obb(549,283.5,102,68,yaw)
    solid(m,deck,21,"Sand")
    # Planted bank up to the terrace.
    m.loft("Verge",[(foot(offset(deck,15)),offset(deck,15)),(19.8,offset(deck,.1))],top=False)
    x,z = 571,289
    hall = obb(570,290,39,56,yaw)
    solid(m,hall,39,"Ivory","Lead")
    for e in edges(hall):
        for t in bays(e.L,4.3)[1:-1]:
            for y in (29,34):
                m.panel("Smoke",e,t-.84,t+.84,y,y+2.12,.11)
                archway(m,e,t,.84,y+2.12,1.07,.11,.24,False,"Smoke")
        for y in (27.4,33.13,38.45):
            m.rib("Sand",e,0,e.L,y,y+.56,0,.92,"ftb")
        inset = 13 if e.L<45 else 4.6
        for t in (-7.7,7.7):
            a,b = e.plan(e.L/2+t,-inset)
            m.prism("Clay",circle(a,b,6.75,12),38.9,41.2,top=False)
            dome(m,a,b,6.95,41.2,5.1,12)
        for t in (-13.5,-4.5,4.5,13.5) if e.L<45 else ():
            a,b = e.plan(e.L/2+t,-3.4)
            dome(m,a,b,2.6,39,2.1,8)
    drum = circle(x,z,14.57,32)
    m.prism("Lead",drum,39,51.4)
    for e in edges(drum):
        m.panel("Sand",e,.24,e.L-.24,46,50.86,.14)
        m.panel("Smoke",e,.68,e.L-.68,46.27,49.83,.24)
        archway(m,e,e.L/2,e.L/2-.68,49.83,.77,.24,.17,False,"Smoke")
    m.moulding("Ivory",drum,[(0,50.9),(.65,51.04),(.65,51.62),(-.34,51.62)])
    dome(m,x,z,14.55,51.4,10.47,28)
    finial(m,x,z,61.71,4.29)
    for a,b in obb(x,z,29,29,yaw):
        m.prism("Sand",circle(a,b,1.56,8),39,45.91)
        dome(m,a,b,1.6,45.91,1.48,8)
        finial(m,a,b,47.32,1.84)
    court = obb(530,278.5,46,50,yaw)
    for e in edges(court):
        if e.n[0]>.7: continue
        k = round(e.L/9)
        m.rib("Ivory",e,0,e.L,21,29,-.8,-.4,"fk")
        for t in bays(e.L,9):
            m.prism("Sand",obb(*e.plan(t),1.35,2,yaw),21,29)
        for j in range(k):
            t = (j+.5)*e.L/k
            archway(m,e,t,e.L/k*.5-.6,26,2.56,.92,.78)
            for w in (-2,2): m.panel("Smoke",e,t+w-.7,t+w+.7,22.6,25.8,-.3)
            a,b = e.plan(t,-3.4)
            dome(m,a,b,3.7,30.36,2.9,10)
        m.rib("Ivory",e,0,e.L,28.64,30.36,-7.6,1.3,"flrtbk")
    # Arcade at the foot of the prayer hall and stone-framed tympana.
    for e in edges(hall):
        for j in range(10):
            t = (j+.5)*e.L/10
            m.panel("Smoke",e,t-1.33,t+1.33,21.32,23.86,.43)
            archway(m,e,t,1.33,23.86,1.61,.43,.38,False,"Smoke")
            m.fin("Sand",e,t-1.74,.62,21.14,27.51,.13,1.21,"t")
        for j in (1,3):
            t = e.L*j/4
            archway(m,e,t,7.81,28.08,4.87,.79,.72,False,"Clay",.21)
            for k in range(-2,3):
                a = t+2.4*k
                m.panel("Smoke",e,a-.55,a+.55,28.44,31.2-abs(k)*.59,.87)
    for a,b in obb(570,290,40.5,57.5,yaw):
        minaret(m,a,b,foot(circle(a,b,3)),90,False)


def nidakule(m):
    solid(m,NIDA,-23,"Graphite")
    for r,top,n in [(NIDA[:3]+NIDA[10:],78,24),(NIDA[2:11],104,30)]:
        m.prism("Sky",r,-23,top-2,top_key="Lead")
        m.collider(r,-23,top)
        for e in edges(r):
            m.rib("Graphite",e,0,min(1.8,e.L),-23,top-.22,0,.31,"flrt")
            slats(m,e,-23,top-2,1.62,"Lead",.15)
            for y in np.linspace(-23,top-2,n,endpoint=False):
                m.panel("Lead",e,0,e.L,y,y+.56,.24)
        m.moulding("Graphite",r,[(0,top-2.5),(.24,top-2.5),(.24,top-.6),(-.38,top-.6),(-.38,top-2)])
        c = Polygon(r).representative_point()
        m.prism("Graphite",obb(c.x,c.y,7,9,18),top-2,top)


def uphill(m):
    # Outlines from the rectified satellite-17, moved 9 m back along its lean.
    for x,z in ((465,352),(476,388)):
        solid(m,obb(x,z,46,23,-19),13,"Taupe")
        for y,h,L,W in ((13,85,46,23),(85,107,38,21),(107,117,29,19),(117,124,19,16)):
            q = fillet(obb(x,z,L,W,-19),2.2,1)
            m.prism("Taupe",q,y,h,top_key="Lead")
            m.collider(q,y,h)
            for e in edges(q):
                for a,b in cells(bays(e.L,4.6),1.93):
                    m.panel("Smoke",e,a+.4,b-.4,y+.24,h-2.11,.13)
                    archway(m,e,(a+b)/2,(b-a)/2-.4,h-2.11,1.1,.13,.38,False,"Smoke")
                    m.panel("Sand",e,a-.51,a-.1,y,h,.42)
                    m.panel("Sand",e,b+.1,b+.51,y,h,.42)
                    for sy in np.arange(y+1.6,h-3,3.7):
                        m.panel("Taupe",e,a,b,sy,sy+1.7,.27)
            m.moulding("Ivory",q,[(0,h-.7),(.7,h-.4),(.7,h+.16),(-.27,h+.16),(-.27,h)])
        m.prism("Taupe",obb(x,z,11,9,-19),124,127)
    bridge = bezier((467,98,361),(464,107,367),(470,107,374),(474,98,379))
    for a,b in zip(bridge,bridge[1:]):
        m.beam("Ivory",a,b,4,1.76,caps=False)
    # White rounded entrance pavilion on the boulevard.
    for q in (circle(498,358,8.5,16),obb(486,363,18,7,-19)):
        solid(m,q,22,"Smoke","Ivory")
        m.moulding("Ivory",q,[(0,20.8),(.8,20.8),(.8,22.05),(0,22.05)])


def alize(m):
    # Motorway 18 shows the chamfer nearly square on, with the two side
    # walls foreshortened. The survey yaw is the diagonal of the plan.
    r = fillet(obb(550,-414,30,30,7),7.5,1)
    solid(m,r,63.5,"Smoke","Graphite")
    h = 64.5/23
    for e in edges(r):
        slats(m,e,-1,63.5,2.1,"Graphite",.107)
        for j in range(23):
            y = -1+h*j
            m.rib("Lead",e,0,e.L,y,y+.57,0,.46,"ftb")
            if e.L<12:
                if j in (0,4,5,10,11,16,17,22): continue
                # White folded plates on each chamfer, separated by dark belts.
                for side in (-1,1):
                    def p(t,v,d):
                        return e.at(e.L/2+side*t,y+v,d)
                    a,b,c,d = p(1,.34,1.1),p(1.63,2.23,1.95),p(6.8,1.7,1.61),p(7.65,.1,.16)
                    for tri in ((a,b,c),(a,c,d)):
                        m.tri("Ivory",*(tri if side>0 else tri[::-1]))
                        m.tri("Ivory",*(tri[::-1] if side>0 else tri))
            else:
                for t in (0,e.L-3.64):
                    m.rib("Ivory",e,t,t+3.64,y+.18,y+1.7,.21,1.05,"flrtb")
        if e.L>12:
            m.fin("Ivory",e,e.L*.68,.94,-1,63.5,0,1.24)
    m.loft("Ivory",[(63.04,r),(67.14,offset(r,2.15))])
    m.prism("Graphite",obb(550,-414,22,8,7),67.14,68.88)
    for e in edges(offset(r,2.15)):
        if e.L>14:
            m.panel("Slate",e,.6,e.L-.6,65.26,66.91,.1)
            slats(m,e,65.26,66.91,2.2,"Graphite",.13,.22)
        else:
            m.tri("Ivory",e.at(0,67.01),e.at(e.L,67.01),e.at(e.L/2,68.54,.62))
    for e in edges(r):
        m.panel("Graphite",e,0,e.L,-16,-1,.09)
        slats(m,e,-16,-1,3.46,"Pearl",.35,.16)


def sinpas(m):
    r = obb(385,-545,40,22,9)
    solid(m,r,14,"Taupe","Lead")
    for e in edges(r):
        for y in (2.91,6.41,9.91):
            m.panel("Smoke",e,.45,e.L-.45,y,y+2.85,.15)
        slats(m,e,2.91,14,3.17,"Sand",.38,.24)
    m.prism("Glass",r,14,118)
    m.collider(r,14,120)
    for e in edges(r):
        slats(m,e,14,118,2.2,"Lead")
        if e.L<28:
            for t in bays(e.L,e.L/5):
                m.fin("Sand",e,t,1.84,14,102,0,1.18)
        else:
            m.panel("Taupe",e,.1,e.L-.1,14,102,.17)
            for j in range(8):
                m.fin("Walnut",e,2.5+5*j,1.3,14,102,0,.7)
                for k in range(27):
                    y = 14+k*3.24
                    t = j*5 + ((k+j)%2)*.87
                    m.rib("Ivory",e,t,t+4.09,y,y+1.12,0,1.1,"ftb")
        for y in np.linspace(102,118,5,endpoint=False):
            m.rib("Pearl",e,0,e.L,y,y+.58,0,.54,"ftb")
    m.prism("Sand",offset(r,.43),118,121,top_key="Lead")
    cap = obb(393,-544,20,20,9)
    m.prism("Lead",cap,121,132)
    for e in edges(cap):
        m.sign(e,e.L/2,125,.24,e.L*.93,4.5,"SİNPAŞ",(185,39,40))
        for i in range(8):
            a = tau*i/8
            strap(m,"Carmine",e,(10,129),(10+1.56*cos(a),129+1.56*sin(a)),.38,.15+.065*i)
    fin = obb(405,-548,9,20,9)
    solid(m,fin,92,"Walnut","Graphite")
    for e in edges(fin): slats(m,e,7,92,1.5,"Taupe",.27)


def metropol(m):
    r = fillet(poly_of(SURVEY[67]),9,3)
    low = foot(r)
    def section(t):
        return scale(r,(1060,-129),.92+.13*sin(t*pi)-.08*t)
    m.loft("Sky",[(low+(248-low)*f,section(f)) for f in np.linspace(0,1,24)])
    m.collider(section(0),low,248)
    for i in range(60):
        t = i/60
        y = 4+244*t
        q = offset(section(t),.29)
        m.wall("Pearl",q,y,y+.46)
    for i in range(8):
        a,b = i/8,(i+1)/8
        for e,g in zip(edges(section(a)),edges(section(b))):
            if e.L<10: continue
            for u in np.arange(.1,1,.2):
                m.quad("Slate",e.at(u*e.L,low+(248-low)*a,.19),g.at(u*g.L,low+(248-low)*b,.19),
                       g.at(u*g.L+.21,low+(248-low)*b,.19),e.at(u*e.L+.21,low+(248-low)*a,.19))
    m.prism("Lead",offset(section(1),-3),248,251)
    e = max(edges(poly_of(SURVEY[68])),key=lambda q:q.L)
    path = [e.plan(t,6*sin(pi*t/e.L)) for t in np.linspace(0,e.L,11)]
    q = path + [e.plan(t,6*sin(pi*t/e.L)-25) for t in np.linspace(e.L,0,11)]
    low = foot(q)
    m.collider(q,low,138)
    upper = [(x,149+.17*(z+11),z) for x,z in q]
    m.surface("Sky",[[(x,low,z) for x,z in q],upper],closed_u=True,flip=True)
    m.poly("Lead",upper)
    m.surface("Pearl",[upper,[(x,y+1.31,z) for x,y,z in upper]],closed_u=True,both=True)
    for j in range(5):
        x,z = e.plan(13+17*j,-7)
        h = 149+.17*(z+11)
        m.prism("Graphite",obb(x,z,7,9,70),h-1.5,h+1.1)
    for a in edges(q):
        for y in np.arange(3,149+.17*(min(a.p[1],a.q[1])+11)-1,3.91):
            m.panel("Pearl",a,0,a.L,y,y+.48,.19)
        slats(m,a,3,149+.17*(min(a.p[1],a.q[1])+11),4.5,"Slate",.15)


def retail(m):
    q = poly_of(SURVEY[41])
    inner = offset(q,-19)
    low = foot(q)
    m.prism("Clay",q,low,30,holes=[inner],top_key="Lead")
    for e in edges(q):
        m.collider([e.p,e.q,e.plan(e.L,-19),e.plan(0,-19)],low,30)
        for y in (8,12.2,16.4,20.6,24.8):
            m.panel("Smoke",e,1,e.L-1,y,y+3.32,.1)
            m.rib("Sand",e,0,e.L,y+3.32,y+4.13,0,1.25,"ftb")
        for t in bays(e.L,5.8): m.fin("Pearl",e,t,.66,7.8,30,0,1.48,"t")
        for t in bays(e.L,18)[1:-1]:
            m.prism("Pearl",obb(*e.plan(t,-8),7,6,-20),30,32)
    drum = circle(302,943,57.5,48)
    solid(m,drum,30,"Clay","Lead")
    # Stepped substructure on the low side of the arena.
    for j in range(4):
        q = circle(302,943,76-j*4.5,48)
        solid(m,q,-15+j*6,"Clay","Lead")
        for e in edges(q):
            m.panel("Graphite",e,.48,e.L-.48,-19+j*6,-16+j*6,.12)
    for j in range(8):
        a = tau*(j+.5)/8
        q = obb(302+61*cos(a),943+61*sin(a),9,14,degrees(a))
        solid(m,q,10,"Lead")
        for e in edges(q):
            m.panel("Smoke",e,.45,e.L-.45,3.11,8.74,.18)
            slats(m,e,3.11,8.74,1.89,"Pearl",.16,.31)
    for e in edges(drum):
        m.panel("Smoke",e,.1,e.L-.1,7,25,.23)
        m.fin("Red",e,.5,.86,6,29,0,1.55,"t")
        for y in (12,18,24): m.panel("Lead",e,0,e.L,y,y+.81,.42)
    m.moulding("Pearl",drum,[(0,25),(4.3,27),(4.3,30.67),(0,30.67)])
    m.lathe("Clay",302,943,[(61.8,30.67),(55,33.8),(41,36.7),(21,37.69),(0,38)],48)


def skirts(m):
    """Join the two outlying sites to the last row of the sampled terrain.
    Use the same grid and extend its boundary levels below both footprints.
    """
    for axis,start,end,depth in [(0,-225,100,162.5),(1,187.5,425,237.5)]:
        bound = T["xz"[axis]+"0"]+T["grid"]*(T["n"+"xz"[axis]]-1)
        def point(t,d):
            x,z = (bound+d,t) if not axis else (t,bound+d)
            return (x,terrain(x,z)-.055,z)
        grid = [[point(t,d) for t in np.arange(start,end+.1,T["grid"])] for d in (0,depth)]
        m.surface("Verge",grid,flip=bool(axis))
        for row in [grid[-1],[grid[0][0],grid[-1][0]],[grid[-1][-1],grid[0][-1]]]:
            m.surface("Verge",[row,[(x,y-30,z) for x,y,z in row]],both=True)


def far(m):
    skirts(m)
    for i in range(4): meridian(m,i)
    nidakule(m)
    far_mosque(m)
    uphill(m)
    alize(m)
    sinpas(m)
    metropol(m)
    retail(m)


# One mesh per material and district. The kit halves any set wider than 500 m by
# triangle count, which cut the scattered towers into 247 objects.
SITES = [(-480,570),(530,390),(470,-480),(1075,-70),(250,930)]
halve = kit._split


def by_site(c,limit):
    site = np.argmin([np.hypot(c[:,0]-x,c[:,2]-z) for x,z in SITES],axis=0)
    return [part[ix] for part in (np.flatnonzero(site==i) for i in range(len(SITES))) if len(part)
            for ix in halve(c[part],limit)]


def main():
    for near in (True,False):
        m = Model("LandmarksNear" if near else "LandmarksFar")
        palette(m,near)
        if near:
            podium(m)
            finans(m)
            sail(m,WEST,True)
            sail(m,EAST,False)
            school(m)
            hospital(m)
        else: far(m)
        limit = 90000 if near else 60000
        assert m.count() <= limit, (m.name,m.count(),limit)
        kit._split = halve if near else by_site
        m.export()


if __name__ == "__main__": main()
