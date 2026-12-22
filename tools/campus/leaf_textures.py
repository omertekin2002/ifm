"""Prepare the rendered leaf atlases for Roblox: thinner leaves and more contrast, so foliage survives low texture detail.

  uv run --with numpy --with scipy --with pillow python -I tools/campus/leaf_textures.py IN_DIR OUT_DIR
IN_DIR holds the atlases written by assets/blender/trees.py. Also writes rough.png, a flat matte roughness map.
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as N
src, out = sys.argv[1:3]
for n,er,gain in (('magnolia',2.2,(1.12,1.10,.92)),('clipped',1.6,(1.12,1.10,.95)),('olive',1.2,(1.03,1.04,.98)),('cloud',1.4,(1.10,1.06,.90)),('twig',0,(.80,.86,.86))):
    a=np.asarray(Image.open(os.path.join(src, n + '.png'))).astype(float); A=a[...,3]/255; rgb=a[...,:3]
    m=A>.5; print(n,'cover',round(m.mean(),3),'mean rgb',rgb[m].mean(0).round())
    # shrink leaves slightly so small mip levels keep gaps between them
    d=N.distance_transform_edt(m); A2=np.clip(d-er+.5,0,1) if er else A
    # local contrast separates overlapping leaves once the texture is scaled down
    L=rgb.mean(2); w=N.gaussian_filter(m.astype(float),9)+1e-6; lo=N.gaussian_filter(L*m,9)/w
    k=np.clip(1+ (L-lo)/np.maximum(lo,1)*.9,.55,1.7)[...,None] if er else 1
    c=np.clip(rgb*k*np.array(gain),0,255)
    avg=c[m].mean(0); 
    idx=N.distance_transform_edt(~m,return_indices=True,return_distances=False); near=c[idx[0],idx[1]]
    dist=N.distance_transform_edt(~m)[...,None]; t=np.clip(dist/12,0,1); bg=near*(1-t)+avg*t
    c=np.where(m[...,None],c,bg)
    print('  new mean',avg.round())
    Image.fromarray(np.dstack([c,A2*255]).round().astype(np.uint8),'RGBA').save(os.path.join(out, n + '.png'))
Image.new('RGB',(64,64),(225,225,225)).save(os.path.join(out, 'rough.png'))
