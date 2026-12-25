"""Render models with the laptop's GPU (three.js in headless Chromium), from free cameras or from the Street View cameras.

  P=~/.cache/ifm-gmaps/venv/bin/python
  $P assets/models/view.py OUT.png --models BlockJ,BlockI --cam X,Y,Z,TX,TY,TZ,FOV [--cam ...]     free camera, metres, looks at T
  $P assets/models/view.py OUT.png --models all --shot sw-west-10                                   same camera as that photo, side by side
Options: --size 1280x800  --exclude A,B  --dir DIR (models folder)  --sun AZ,EL (compass azimuth, elevation; default 215,38)
         --adjust dx,dy,dz,dheading,dpitch  (correct a Street View camera)  --overlay (blend photo and model instead of side by side)
         --sheet (all cameras on one numbered picture, OUT.png, at most 1568 px a side: six cameras cost an agent about 40 % of the tokens;
         --sheet 2400 for another limit)  --keep (with --sheet: the full-size pictures too)
Several cameras give OUT-1.png, OUT-2.png ...  Give all cameras in one call: starting the browser and loading the models is most of the work.  Back faces are culled, as in Roblox: holes mean wrong winding.
"""
import argparse, fcntl, functools, glob, http.server, json, os, re, sys, threading
HOME = os.path.expanduser("~"); G = HOME + "/.cache/ifm-gmaps"; REF = HOME + "/Pictures/ifc-reference/gmaps-2026-12-22/shots"
sys.path.insert(0, G + "/scripts")
import numpy as np
from geo import ll2v, v2ll, C
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def forward(x, z, az, el):
    la, lo = v2ll(x, z); r = np.radians(az)
    p = ll2v(la + np.cos(r) * 1e-3, lo + np.sin(r) * 1e-3 * C["ky"] / C["kx"]) - np.array([x, z]); p /= np.hypot(*p); e = np.radians(el)
    return [p[0] * np.cos(e), np.sin(e), p[1] * np.cos(e)]

def height(s):
    """Camera level: solved value if there is one, else Google's altitude (ring road 76.7 = Y -6.9, lens 2.5 m up)."""
    r = s.get("render_camera", {}); m = re.search(r",([\d.]+)a,", s.get("url") or "")
    if m and (s["file"].startswith("motorway") or "y" not in r): return float(m[1]) - 81.2
    return r.get("y", s.get("y", -4.4))


def shot(name):
    for f in glob.glob(REF + "/*.json"):
        for s in json.load(open(f)) if isinstance(json.load(open(f)), list) else []:
            if s["file"].startswith(name): return s
    sys.exit("no shot " + name)

HTML = """<!doctype html><body style="margin:0;background:#000"><script type="importmap">{"imports":{"three":"/v/node_modules/three/build/three.module.js","three/addons/":"/v/node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as T from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'; import {Sky} from 'three/addons/objects/Sky.js';
const J=await (await fetch('/job.json')).json(); const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); R.setPixelRatio(1); R.setSize(J.w,J.h); document.body.append(R.domElement);
R.shadowMap.enabled=true; R.shadowMap.type=T.PCFSoftShadowMap; R.toneMapping=T.ACESFilmicToneMapping; R.toneMappingExposure=.62;
const S=new T.Scene(); const sun=new T.Vector3(...J.sun); const sky=new Sky(); sky.scale.setScalar(20000); const u=sky.material.uniforms; u.turbidity.value=3;u.rayleigh.value=1.1;u.mieCoefficient.value=.004;u.mieDirectionalG.value=.8;u.sunPosition.value.copy(sun);
const pm=new T.PMREMGenerator(R); const es=new T.Scene(); es.add(sky); S.environment=pm.fromScene(es,0,.1,30000).texture; S.environmentIntensity=.55; S.background=new T.Color(0x9fc3e6); S.fog=new T.Fog(0xb9cfe2,600,5200);
S.add(new T.HemisphereLight(0xcfe2ff,0x8a8474,.9)); const L=new T.DirectionalLight(0xfff1dc,3.4); S.add(L,L.target); L.castShadow=true; L.shadow.mapSize.set(8192,8192); L.shadow.bias=-.0004; L.shadow.normalBias=.25;
const M={Glass:[.08,.25],Metal:[.42,.35],Marble:[.35,0],Neon:[1,0]}; const load=new GLTFLoader();
for(const m of J.models){ const g=await load.loadAsync('/f?'+m.glb); g.scene.position.set(m.origin[0],0,m.origin[1]); g.scene.traverse(o=>{ if(!o.isMesh)return; const k=o.material.name.replace(/\\.\\d+$/,''); const s=m.materials[k]||m.materials[o.name.split('_')[1]]; if(!s)return; const p=M[s.material]||[.85,0];
  const c=new T.Color(`rgb(${s.color.map(Math.round).join(',')})`); o.material=new T.MeshStandardMaterial({color:c,roughness:p[0],metalness:Math.min(.75,p[1]+s.reflectance*1.2),transparent:s.transparency>0,opacity:1-s.transparency,emissive:s.material=='Neon'?c:0,emissiveIntensity:s.material=='Neon'?1:0,flatShading:false}); o.castShadow=s.transparency<.5; o.receiveShadow=true; }); S.add(g.scene); }
if(J.trees.length){ const g=(await load.loadAsync('/f?'+J.treeglb)).scene, tl=new T.TextureLoader(), at={}, by={}, V={Magnolia:['MagnoliaA','MagnoliaB','MagnoliaC'],Slim:['MagnoliaSlim'],Clipped:['ClippedA','ClippedB'],Olive:['OliveA','OliveB'],Cloud:['CloudA','CloudB'],BareRed:['BareRed'],BareTall:['BareTall']};
  J.trees.forEach((t,i)=>{ const v=V[t[0]], id=v[i%v.length], a=i*2.4; (by[id]=by[id]||[]).push(new T.Matrix4().compose(new T.Vector3(t[1],t[2],t[3]),new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),a),new T.Vector3().setScalar(t[4]))); });
  g.updateMatrixWorld(true); for(const o of [...g.children].flatMap(c=>{const r=[];c.traverse(q=>q.isMesh&&r.push(q));return r;})){ const [id,part]=o.name.split('_'), L=by[id]; if(!L)continue; let mat; if(part.startsWith('Leaves')){ const n=J.atlas[id]; at[n]=at[n]||await tl.loadAsync('/t/'+n+'.png'); at[n].flipY=false; at[n].colorSpace=T.SRGBColorSpace; mat=new T.MeshStandardMaterial({map:at[n],alphaTest:.5,roughness:.9}); } else mat=new T.MeshStandardMaterial({color:0x81715b,roughness:.95});
    const I=new T.InstancedMesh(o.geometry,mat,L.length); L.forEach((m,i)=>I.setMatrixAt(i,m.clone().multiply(o.matrixWorld))); I.castShadow=I.receiveShadow=true; I.frustumCulled=false; S.add(I); } }
if(J.ground){ const t=J.ground,g=new T.PlaneGeometry(1,1,t.nx-1,t.nz-1),p=g.attributes.position; for(let j=0;j<t.nz;j++)for(let i=0;i<t.nx;i++)p.setXYZ(j*t.nx+i,t.x0+i*t.grid,t.h[j][i],t.z0+j*t.grid); g.computeVertexNormals(); const q=new T.Mesh(g,new T.MeshStandardMaterial({color:0x7d8a5a,roughness:1})); q.receiveShadow=true; S.add(q); }
const cam=new T.PerspectiveCamera(60,J.w/J.h,.3,9000);
window.shoot=i=>{ const c=J.cams[i]; cam.fov=c.fov; cam.position.set(...c.pos); cam.up.set(0,1,0); cam.lookAt(c.pos[0]+c.dir[0],c.pos[1]+c.dir[1],c.pos[2]+c.dir[2]); cam.updateProjectionMatrix();
  const f=Math.min(330,Math.max(60,c.reach||330)),h=new T.Vector3(...c.dir); h.y=0; h.normalize(); const q=new T.Vector3(...c.pos).addScaledVector(h,f*.75); q.y=0; L.target.position.copy(q); L.position.copy(q).addScaledVector(sun,900); const k=L.shadow.camera; k.left=k.bottom=-f; k.right=k.top=f; k.near=100; k.far=1800; k.updateProjectionMatrix(); L.target.updateMatrixWorld(); R.render(S,cam); return R.info.render.triangles; };
window.ready=true;
</script>"""

def sheet(files, out, limit):
    """All pictures on one, numbered, in the grid that shows them largest."""
    from PIL import Image, ImageDraw, ImageFont
    P = [Image.open(f).convert("RGB") for f in files]; w, h = P[0].size; gap = 6
    fit = lambda n: min((limit - gap * (n - 1)) / (n * w), (limit - gap * (-(-len(P) // n) - 1)) / (-(-len(P) // n) * h), 1)
    n = max(range(1, len(P) + 1), key=fit); k = fit(n); tw, th = int(w * k), int(h * k); rows = -(-len(P) // n)
    S = Image.new("RGB", (n * tw + gap * (n - 1), rows * th + gap * (rows - 1)), "white"); d = ImageDraw.Draw(S); font = ImageFont.load_default(22)
    for i, p in enumerate(P):
        x, y = i % n * (tw + gap), i // n * (th + gap); S.paste(p.resize((tw, th), Image.LANCZOS), (x, y))
        if len(P) > 1: d.rectangle((x, y, x + 34, y + 30), fill="black"); d.text((x + 17, y + 15), str(i + 1), fill="white", font=font, anchor="mm")
    S.save(out); return S.size


def main():
    a = argparse.ArgumentParser(usage=__doc__); a.add_argument("out"); a.add_argument("--models", default="all"); a.add_argument("--exclude", default=""); a.add_argument("--dir", action="append")
    a.add_argument("--cam", action="append", default=[]); a.add_argument("--shot", action="append", default=[]); a.add_argument("--size", default="1280x800"); a.add_argument("--sun", default="215,38"); a.add_argument("--adjust", default="0,0,0,0,0"); a.add_argument("--overlay", action="store_true"); a.add_argument("--noground", action="store_true")
    a.add_argument("--sheet", type=int, nargs="?", const=1568); a.add_argument("--keep", action="store_true")
    argv = sys.argv[1:]                                                 # "--cam -640,2,8,..." starts with a minus, which argparse takes for an option
    for i in range(len(argv) - 1, 0, -1):
        if argv[i - 1] in ("--cam", "--adjust", "--sun") and re.match(r"-[\d.]", argv[i]): argv[i - 1:i + 1] = [argv[i - 1] + "=" + argv[i]]
    o = a.parse_args(argv); w, h = map(int, o.size.split("x")); dirs = o.dir or [ROOT + "/studio/uploads/models"]
    files = {}
    for d in dirs:
        for g in sorted(glob.glob(d + "/*.glb")): files[os.path.basename(g)[:-4]] = g
    for g in glob.glob(ROOT + "/studio/uploads/*-v2.glb"):      # towers from the previous round, unless rebuilt
        files.setdefault(os.path.basename(g)[:-7], g)
    names = [n for n in (list(files) if o.models == "all" else o.models.split(",")) if n not in o.exclude.split(",")]
    models = []
    for n in names:
        if n not in files: sys.exit(f"no model {n}; have {', '.join(files)}")
        j = json.load(open(files[n][:-4] + ".json")); models.append(dict(glb=files[n], origin=j.get("origin_m", [0, 0]), materials=j["materials"]))
    trees = [t for n in names for t in json.load(open(files[n][:-4] + ".json")).get("trees", [])]
    man = json.load(open(ROOT + "/assets/tree-manifest.json"))["trees"]; atlas = {k: next(o["atlas"] for o in t["objects"] if o["atlas"]) for k, t in man.items()}; treeglb = ROOT + "/studio/uploads/trees/v2/Trees.glb"
    cams, photos = [], []; adj = list(map(float, o.adjust.split(",")))
    for c in o.cam:
        v = list(map(float, c.split(","))); cams.append(dict(pos=v[:3], dir=[v[3] - v[0], v[4] - v[1], v[5] - v[2]], fov=v[6] if len(v) > 6 else 60)); photos.append(None)
    for s in o.shot:
        s = shot(s); r = s.get("render_camera", {}); x, z = r.get("x", s["x"]) + adj[0], r.get("z", s["z"]) + adj[2]; y = height(s) + adj[1]
        cams.append(dict(pos=[x, y, z], dir=forward(x, z, s["heading"] + r.get("heading_bias_deg", 0) + adj[3], s["pitch"] + adj[4]), fov=s["fov"])); photos.append(REF + "/" + s["file"])
    ground = None
    if not o.noground:
        t = json.load(open(HOME + "/.cache/ifm-dem/terrain.json")); ground = {k: t[k] for k in ("grid", "x0", "z0", "nx", "nz", "h")}
    job = dict(w=w, h=h, models=models, cams=cams, ground=ground, trees=trees, atlas=atlas, treeglb=treeglb, sun=forward(0, 0, *map(float, o.sun.split(","))))
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def do_GET(self):
            if self.path == "/": b, t = HTML.encode(), "text/html"
            elif self.path == "/job.json": b, t = json.dumps(job).encode(), "application/json"
            elif self.path.startswith("/f?") and self.path[3:] in [m["glb"] for m in models] + [treeglb]: b, t = open(self.path[3:], "rb").read(), "model/gltf-binary"
            elif self.path.startswith("/t/") and "/" not in self.path[3:]: b, t = open(ROOT + "/studio/uploads/trees/v2/" + self.path[3:], "rb").read(), "image/png"
            elif self.path.startswith("/v/") and ".." not in self.path: b, t = open(G + "/viewer/" + self.path[3:], "rb").read(), "text/javascript"
            else: self.send_error(404); return
            self.send_response(200); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    from playwright.sync_api import sync_playwright; from PIL import Image
    lock = open('/tmp/ifm-view.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX)      # one browser at a time: memory is short
    exe = [os.path.join(d, f) for d, _, fs in os.walk(HOME + "/.cache/ms-playwright/chromium-1255/") for f in fs if f == "chrome"][0]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, headless=True, args=["--headless=new", "--use-gl=angle", "--use-angle=gl-egl", "--ignore-gpu-blocklist"]); g = b.new_page(viewport=dict(width=w, height=h))
        g.on("pageerror", lambda e: print("page error:", e)); g.on("console", lambda m: print("console:", m.text) if m.type == "error" and "404" not in m.text else None)
        g.goto(f"http://127.0.0.1:{srv.server_port}/"); g.wait_for_function("window.ready", timeout=90000)
        done = []
        for i, ph in enumerate(photos):
            n = g.evaluate(f"shoot({i})"); f = o.out if len(cams) == 1 else o.out.replace(".png", f"-{i + 1}.png"); g.screenshot(path=f)
            if ph:
                A, B = Image.open(ph).convert("RGB").resize((w, h)), Image.open(f).convert("RGB")
                if o.overlay: Image.blend(A, B, .5).save(f)
                else: S = Image.new("RGB", (2 * w, h)); S.paste(A, (0, 0)); S.paste(B, (w, 0)); S.save(f)
            done.append(f); print(f"{i + 1}:" if o.sheet and not o.keep else f, n, "triangles drawn")
        b.close()
    if o.sheet:
        print(o.out, "%d x %d, %d cameras" % (*sheet(done, o.out, o.sheet), len(done)))
        if not o.keep:
            for f in done:
                if f != o.out: os.remove(f)
if __name__ == "__main__": main()
