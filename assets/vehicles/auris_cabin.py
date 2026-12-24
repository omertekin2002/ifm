"""Mesh writer, small solids and the cabin of the Auris. The active model is `m` (kit.Model); set it with use()."""
from pathlib import Path
import sys, json, struct
from math import pi, sin, cos, tau, sqrt, radians
from functools import lru_cache
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'models'))
from kit import Model, fillet, spline, rect

OUT = Path(__file__).resolve().parents[2] / 'studio/uploads/vehicles'
HUBS = {ax + side: [x, .316, s * (.7675 if x>0 else .7625)]
        for ax,x in [('F',1.3), ('R',-1.3)] for side,s in [('L',-1),('R',1)]}
META = dict(wheels=HUBS, radius=.316, width=.205,
    seats=[[x,.50,z] for x in (.005,-.79) for z in (-.367,.367)],
    steering=dict(pos=[.376,.846,-.367],tilt=23), exterior_camera_height=1.475)
m = None
def use(model):
    global m
    m = model

def unit(v):
    return v / np.maximum(1e-15,np.linalg.norm(v,axis=-1,keepdims=True))

def normals(t,angle):
    """Corner-angle weighting prevents skinny triangles biasing the highlight."""
    n = unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    if not angle:
        return np.repeat(n,3,0)
    ab,ac = unit(np.roll(t,1,1)-t),unit(np.roll(t,-1,1)-t)
    w = np.arccos(np.clip((ab*ac).sum(2),-1,1)).ravel()
    v = np.repeat(n,3,0)
    _,inv = np.unique(t.reshape(-1,3).round(7),axis=0,return_inverse=True)
    order = inv.ravel().argsort()
    out = v.copy()
    limit = cos(radians(angle))
    for ids in np.split(order,np.flatnonzero(np.diff(inv.ravel()[order]))+1):
        u = v[ids]
        out[ids] = (u @ u.T > limit) @ (u*w[ids,None])
    return unit(out)

def write(model,**extra):
    """kit-compatible, retaining submillimetre trim and full precision normals."""
    nodes,meshes,accessors,views,buf,objects,materials = [],[],[],[],bytearray(),[],[]
    def put(a,**kwargs):
        idx = a.ndim==1
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=34963 if idx else 34962))
        buf.extend(a.tobytes())
        accessors.append(dict(bufferView=len(views)-1,componentType=5125 if idx else 5126,
                              count=len(a),type='SCALAR' if idx else 'VEC3',**kwargs))
        return len(accessors)-1
    for k,mat in model.mats.items():
        T,N = [],[]
        if model.tris[k]:
            t = np.array(model.tris[k],float)
            t = t[np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-10]
            T.append(t); N.append(normals(t,model.smooth[k]).reshape(-1,3,3))
        for t,n in getattr(model,'skin',{}).get(k,[]):
            ok = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>2e-9
            t,n = t[ok].copy(),n[ok].copy()
            back = ((np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,None]*n).sum(2)<0).all(1)
            t[back],n[back] = t[back][:,::-1],n[back][:,::-1]   # folded slivers along cuts
            T.append(t); N.append(n)
        if not T: continue
        t,n = np.concatenate(T),np.concatenate(N)
        color = [((a/255+.055)/1.055)**2.4 if a>10 else a/3294.6 for a in mat['color']]
        materials.append(dict(name=k,alphaMode='BLEND' if mat['transparency'] else 'OPAQUE',
            pbrMetallicRoughness=dict(baseColorFactor=color+[1-mat['transparency']],
            roughnessFactor=.24 if mat['reflectance'] else .68,metallicFactor=.66 if mat['material']=='Metal' else .04)))
        for i,start in enumerate(range(0,len(t),18000),1):
            p,q = [a[start:start+18000].reshape(-1,3) for a in (t,n)]
            lo,hi=p.min(0),p.max(0)
            c=(lo+hi)/2
            _,first,inv=np.unique(np.hstack([p,q]).round(7),axis=0,return_inverse=True,return_index=True)
            v=(p[first]-c).astype('<f4')
            label=f'{model.name}_{k}_{i}'
            pos=put(v,min=v.min(0).tolist(),max=v.max(0).tolist())
            nor=put(q[first].astype('<f4'))
            index=put(inv.ravel().astype('<u4'))
            nodes.append(dict(name=label,translation=c.tolist(),mesh=len(meshes)))
            meshes.append(dict(name=label,primitives=[dict(attributes=dict(POSITION=pos,NORMAL=nor),
                                indices=index,material=len(materials)-1)]))
            objects.append(dict(name=label,key=k,min=lo.round(6).tolist(),max=hi.round(6).tolist(),triangles=len(p)//3))
    doc=dict(asset=dict(version='2.0',generator='IFM Auris'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],
        nodes=nodes,meshes=meshes,materials=materials,accessors=accessors,bufferViews=views,buffers=[dict(byteLength=len(buf))])
    j=json.dumps(doc,separators=(',',':')).encode()
    j+=b' '*(-len(j)%4)
    OUT.mkdir(parents=True,exist_ok=True)
    for ext,data in [('glb',struct.pack('<4sII',b'glTF',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+
                      j+struct.pack('<I4s',len(buf),b'BIN\0')+buf),
                     ('json',json.dumps(dict(name=model.name,materials=model.mats,objects=objects,**extra),indent=2).encode())]:
        path=OUT/(model.name+'.'+ext)
        tmp=path.with_suffix('.'+ext+'.tmp')
        tmp.write_bytes(data)
        tmp.replace(path)
    print(model.name,sum(o['triangles'] for o in objects),{o['name']:o['triangles'] for o in objects},flush=True)

def lin(a,b,n): return np.linspace(a,b,n+1).tolist()
def mix(a,b,t): return a+(b-a)*t
def clamp(t): return min(1,max(0,t))
def curve(data,monotone=False):
    x,y=zip(*data)
    f=(PchipInterpolator if monotone else CubicSpline)(x,y)
    return lru_cache(None)(lambda x:float(f(x)))
def grid(k,rows,flip=False,closed=False): m.surface(k,rows,flip=flip,closed_u=closed)
def rounded(k,c,d,r,seg=3,lean=0):
    """Radiused box loft with a raked centreline."""
    seg = 1 if max(d) < .075 else 2 if k in ('Interior', 'Trim', 'InteriorLight') else seg          # switches and buttons; cushions
    x,y,z=c
    a,b,h=np.array(d)/2
    r=min(r,a*.98,b*.98,h*.98)
    rows=[]
    for sign,angles in [(-1,[90,45,0]),(1,[0,45,90])]:
        for angle in angles:
            dy=sign*(b-r+r*sin(radians(angle)))
            rad=max(.0001,r*cos(radians(angle)))
            ring=fillet(rect(-a+r-rad,a-r+rad,-h+r-rad,h-r+rad),rad,seg)
            rows.append([(x+xx+dy*lean,y+dy,z+zz) for xx,zz in ring])
    grid(k,rows,True,True)
    m.poly(k,rows[0],False)
    m.poly(k,rows[-1])
def lathe(k,profile,n=40,c=(0,0,0),s=1):
    x,y,z=c
    grid(k,[[(x+r*cos(a),y+r*sin(a),z+s*d) for a in lin(0,tau,n)[:-1]] for r,d in profile],s<0,True)

def ellipse(k,c,axes,n=20):
    a,b,h=axes
    x,y,z=c
    grid(k,[[(x+a*cos(t)*cos(u),y+b*sin(t),z+h*cos(t)*sin(u)) for u in lin(0,tau,n)[:-1]] for t in lin(-pi/2,pi/2,8)],True,True)
def jewel(k,c,r,f,depth=.009,n=24,ratio=1):
    x,y,z=c
    rows=[]
    for dx,rr in [(-depth,1),(0,1),(.003,.95),(.006,.71),(.007,0)]:
        rows.append([(x+f*dx,y+r*rr*sin(t)*ratio,z+r*rr*cos(t)) for t in lin(0,tau,n)[:-1]])
    grid(k,rows,f>0,True)
TICK = 1
def cabin_details():
    # Central tunnel, shift boot and console.
    rounded('Interior',(-.16,.522,0),(.316,.174,.207),.04,2)
    rounded('Metal',(.25,.551,0),(.235,.019,.18),.009,2)
    rounded('PaintDark',(.25,.564,0),(.214,.018,.155),.008,2)
    m.tube('Interior',[(.241,.56,0),(.237,.633,0),(.229,.68,0)],[.074,.025,.012],12)
    ellipse('Metal',(.229,.686,0),(.036,.039,.033),14)
    ellipse('PaintDark',(.229,.691,0),(.035,.035,.032),14)
    for x in [.027,.116]:
        m.lathe('PaintDark',x,0,[(.034,.55),(.035,.557),(0,.557)],16)
    # Three-spoke wheel. X increases towards the windscreen, so the top tips forward.
    x,y,z=META['steering']['pos']
    def steer(v,u,d=0):return (x+.425*u+d,y+u,z+v)
    m.tube('Interior',[(.54,.789,z),(.427,.823,z),(.397,.832,z)],[.082,.059,.058],14)
    for s in [-1,1]:
        m.beam('Interior',steer(.045*s,.004),steer(.158*s,.026),.036,.059)
        m.tube('Metal',[steer(.154*s,.005,-.016),steer(.084*s,-.014,-.02),steer(.029*s,-.106,-.015),steer(.02*s,-.145,-.008)],.005,6)
        rounded('PaintDark',steer(.092*s,.019,-.021),(.016,.043,.054),.007,2,.42)
        for u in [0,.013,.026]:
            m.beam('Metal',steer(.083*s,u,-.031),steer(.102*s,u,-.031),.002,.002)
        m.tube('Interior',[(.48,.82,z),(.47,.841,z+.124*s),(.459,.853,z+.209*s)],[.014,.009,.016],8)
    rounded('Interior',steer(0,-.096),(.03,.099,.047),.012,2,.4)
    rounded('Interior',steer(0,0,-.025),(.042,.119,.15),.02,3,.42)
    jewel('Metal',steer(0,.007,-.05),.025,-1,.005,20,.7)
    jewel('PaintDark',steer(0,.007,-.055),.021,-1,.004,20,.7)
    # Instrument hood, gauge bezels, tell-tales and needles.
    rounded('Interior',(.614,.866,z),(.219,.216,.411),.068,4,.29)
    rounded('PaintDark',(.512,.856,z),(.042,.15,.378),.02,3,.29)
    for s in (-1,1):
        zz=z+.103*s
        jewel('Chrome',(.471,.857,zz),.074,-1,.053,32)
        jewel('PaintDark',(.464,.857,zz),.069,-1,.009,32)
        for i,a in enumerate(lin(-.77,pi+.77,28)):
            p,q=[(.454,.857+r*sin(a),zz+r*cos(a)) for r in [.051 if i%4==0 else .056,.061]]
            w=.0012*np.array([-sin(a),cos(a)])
            m.quad('Screen' if i%4 else 'InteriorLight',*[(u[0],u[1]+e*w[0],u[2]+e*w[1]) for u,e in ((p,1),(q,1),(q,-1),(p,-1))][::TICK])
        m.tube('Screen',[(.451,.857,zz),(.451,.825,zz-.039)],[.003,.0015],6)
        jewel('Metal',(.45,.857,zz),.007,-1,.004,10)
    rounded('Screen',(.48,.861,z),(.015,.069,.051),.003,1,.29)
    # Dash surround and twin central air vents.
    rounded('PaintDark',(.506,.721,0),(.081,.319,.328),.036,3,.18)
    rounded('Metal',(.458,.719,0),(.016,.143,.229),.007,2,.18)
    rounded('Screen',(.449,.719,0),(.008,.128,.213),.003,1,.18)
    for s in [-1,1]:
        for h in [.666,.696,.726,.756]:
            rounded('Metal',(.453+(h-.72)*.18,h,s*.133),(.005,.011,.022),.002,1)
        for h in [.846,.869]:
            m.beam('Interior',(.481,h,s*.026),(.481,h,s*.141),.009,.005)
        for a in [.042,.07,.097,.124]:
            m.beam('Interior',(.478,.831,s*a),(.478,.881,s*a),.005,.003)
        m.beam('Metal',(.473,.857,s*.07),(.473,.857,s*.103),.009,.004)
        jewel('Metal',(.437,.604,s*.111),.026,-1,.017,16)
        jewel('Interior',(.43,.604,s*.111),.021,-1,.005,16)
        jewel('Metal',(.512,.803,s*.647),.054,-1,.019,24)
        jewel('PaintDark',(.504,.803,s*.647),.049,-1,.009,24)
        for dy in [-.023,0,.023]:
            m.beam('Interior',(.495,.803+dy,s*.61),(.495,.803+dy,s*.684),.003,.006)
    for i in range(4):
        m.beam('Screen',(.427,.606,.045*i-.082),(.427,.606,.045*i-.05),.003,.008)
    m.tube('Metal',[(.516,.895,-.563),(.499,.929,-.505),(.492,.954,-.396),(.49,.94,-.26),(.483,.883,-.176),(.472,.818,-.152),(.472,.817,.166),(.497,.824,.378),(.515,.821,.583)],.006,6)
    m.beam('Trim',(.51,.676,.214),(.51,.676,.592),.004,.006)
    rounded('Metal',(.502,.641,.379),(.021,.024,.111),.008,2)
    for i in range(3):
        rounded('Interior',(.744,.332,z+.111*(i-1)),(.027,.088,.068),.008,2,.23)
    # Inside mirror, sun visors and roof console
    m.tube('PaintDark',[(.252,1.351,0),(.207,1.288,0)],.014,9)
    rounded('Interior',(.203,1.28,0),(.044,.079,.246),.018,3)
    rounded('Disc',(.179,1.28,0),(.008,.065,.227),.003,2)
    rounded('InteriorLight',(.018,1.391,0),(.196,.044,.18),.016,2)
    for s in [-1,1]:
        rounded('InteriorLight',(-.024,1.361,s*.328),(.135,.028,.316),.012,3)
        # Seat bolsters, head restraint posts, armrests and door pulls.
        for x in [0,-.79]:
            zz=.367*s
            for b in [-1,1]:
                rounded('Trim',(x-.203,.745,zz+.205*b),(.185,.525,.111),.05,2,-.21)
                rounded('Trim',(x+.065,.444,zz+.202*b),(.434,.148,.114),.053,2)
                m.tube('Metal',[(x-.264,.976,zz+.063*b),(x-.284,1.081,zz+.063*b)],.008,8)
            for h in [.635,.697,.759,.821,.883]:
                m.beam('Trim',(x-.137-(h-.735)*.21,h,zz-.132),(x-.137-(h-.735)*.21,h,zz+.132),.004,.004)
            rounded('Trim',(x+.055,.67,.661*s),(.555,.091,.093),.036,2)
            rounded('PaintDark',(x+.201,.806,.649*s),(.178,.081,.025),.012,2)
            m.tube('Metal',[(x+.143,.793,.635*s),(x+.208,.796,.624*s),(x+.249,.821,.633*s)],.009,8)
            m.tube('Metal',[(x+.064,.676,.633*s),(x+.292,.756,.647*s),(x+.304,.861,.653*s)],.007,6)
    rounded('Interior',(-.73,.427,0),(.47,.133,.43),.056,2)
    rounded('Interior',(-1.01,.733,0),(.156,.596,.415),.061,2,-.21)
    rounded('Interior',(-1.085,1.075,0),(.152,.148,.219),.047,2)

