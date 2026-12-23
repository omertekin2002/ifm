"""Reads the mesh IDs of freshly uploaded models from a Studio log into assets/model-manifest.json.

  python3 -I tools/campus/read_mesh_ids.py STUDIO_LOG

In Studio, load each uploaded model with InsertService:LoadAsset and print one or more lines per model:
  IFMMESH|<Model>|<asset id>|<mesh name>=<mesh id>=<size x>=<size y>=<size z>|...|END
Names and sizes must match the export in studio/uploads/models, or the model is reported and left alone."""
import re,json,os,sys,glob
import hashlib
log=sys.argv[1]; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'; D=R+'studio/uploads/models/'; mp=R+'assets/model-manifest.json'
man=json.load(open(mp)) if os.path.exists(mp) else {}; got={}
for l in open(log,errors='ignore'):
    for m in re.finditer(r'IFMMESH\|(\w+)\|(\d+)\|(.*?)\|END',l):
        g=got.setdefault(m[1],{'asset_id':int(m[2]),'meshes':{}})
        if g['asset_id']!=int(m[2]): g=got[m[1]]={'asset_id':int(m[2]),'meshes':{}}      # newest upload only
        for q in m[3].split('|'): n,i,x,y,z=q.split('='); g['meshes'][n]=(int(i),float(x),float(y),float(z))
for n,g in sorted(got.items()):
    D=R+'studio/uploads/'+('models/' if os.path.exists(R+'studio/uploads/models/'+n+'.json') else 'vehicles/')
    j=json.load(open(D+n+'.json')); want={o['name']:[max(b-a,.001) for a,b in zip(o['min'],o['max'])] for o in j['objects']}
    miss=set(want)-set(g['meshes']); off=[k for k,w in want.items() if k in g['meshes'] and max(abs(a-b) for a,b in zip(w,g['meshes'][k][1:]))>.02]
    if miss or off: print(n,'missing',sorted(miss)[:4],'size off',off[:4]); continue
    man[n]={'sha1':hashlib.sha1(open(D+n+'.glb','rb').read()).hexdigest(),'asset_id':g['asset_id'],'meshes':{k:v[0] for k,v in g['meshes'].items()}}
json.dump(man,open(mp,'w'),indent=1,sort_keys=True); print(len(man),'models,',sum(len(m['meshes']) for m in man.values()),'meshes')
