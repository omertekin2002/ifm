"""Height of every surface players can see and should be able to walk on, for the collision check (see README).

  ~/.cache/ifm-dem/venv/bin/python -I tools/campus/floor_surface.py OUT_DIR

Writes floor.npy (0.5 m cells) and FloorCheck.luau (3 m samples, two base-64 digits per height: put it next to
the builder for the check in Studio, then delete it again)."""
import json, os, struct, sys
import numpy as np
OUT = sys.argv[1]; DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../studio/uploads/models')
ST, X0, X1, Z0, Z1 = .5, -620, 640, -380, 380; W, H = int((X1 - X0) / ST), int((Z1 - Z0) / ST)
GROUND = ('Roads', 'GroundSW1', 'GroundSW2', 'GroundN', 'GroundE', 'GroundWest', 'PlazaDeck', 'ZiraatGate')
PAV=('Slab','Cream','Setts','PaleSetts','Asphalt','Pave','Drive','Burgundy','Grass','Paving','SlabA','SlabB','SlabC','Sett','Brown','BrownB','BurgA','BurgB','Sand','Brick','Lawn','Soil','Gravel','Timber','Deck','Wood','Diamond','Edge')
Y=np.full((H,W),-99.,np.float32); own=np.full((H,W),255,np.uint8)
def loadk(n):
    b=open(f'{DIR}/{n}.glb','rb').read();k=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+k]);B=b[28+k:]
    for o in g['nodes']:
        q=g['meshes'][o['mesh']]['primitives'][0];a=g['accessors'][q['attributes']['POSITION']];v=g['bufferViews'][a['bufferView']];P=np.frombuffer(B,np.float32,a['count']*3,v['byteOffset']).reshape(-1,3)
        a=g['accessors'][q['indices']];v=g['bufferViews'][a['bufferView']];I=np.frombuffer(B,{5123:np.uint16,5125:np.uint32}[a['componentType']],a['count'],v['byteOffset']).reshape(-1,3)
        yield g['materials'][q['material']]['name'],P[I]+np.array(o.get('translation',[0,0,0]))
G=GROUND+('BlocksMN','BlockA','Mosque')
for gi,n in enumerate(G):
    for k,T in loadk(n):
        if k not in PAV: continue
        c=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);L=np.linalg.norm(c,axis=1);T=T[(c[:,1]>.8*L)&(L>.3)&(T[:,:,1].max(1)<2)]
        for t in T:
            x,z=(t[:,0]-X0)/ST-.5,(t[:,2]-Z0)/ST-.5;i0,i1,j0,j1=max(0,int(np.ceil(x.min()))),min(W-1,int(np.floor(x.max()))),max(0,int(np.ceil(z.min()))),min(H-1,int(np.floor(z.max())))
            if i1<i0 or j1<j0: continue
            d=(z[1]-z[2])*(x[0]-x[2])+(x[2]-x[1])*(z[0]-z[2])
            if abs(d)<1e-9: continue
            I,J=np.meshgrid(np.arange(i0,i1+1),np.arange(j0,j1+1));a=((z[1]-z[2])*(I-x[2])+(x[2]-x[1])*(J-z[2]))/d;b=((z[2]-z[0])*(I-x[2])+(x[0]-x[2])*(J-z[2]))/d;ok=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1+1e-6)
            y=a*t[0,1]+b*t[1,1]+(1-a-b)*t[2,1];s=Y[j0:j1+1,i0:i1+1];w=own[j0:j1+1,i0:i1+1];m=ok&(y>s);s[m]=y[m];w[m]=gi
np.save(OUT + '/floor.npy',Y);
S=Y[4::6,4::6];AL='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-';q=np.where(S<-90,0,np.clip(np.round((S+60)/.02)+1,1,4095)).astype(int);print(S.shape)
open(OUT + '/FloorCheck.luau', 'w').write('return { rows = {\n'+'\n'.join('"'+''.join(AL[v>>6]+AL[v&63] for v in r)+'",' for r in q)+'\n} }\n')
