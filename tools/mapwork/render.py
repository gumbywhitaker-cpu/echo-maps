import sys,pickle,numpy as np; sys.path.insert(0,'/home/claude/tools'); import rmap,terr
from PIL import Image, ImageDraw
def render(w,out,res=1600,crop=None,extra=None):
    H=terr.grid(w,'height'); S=w['size']; n=H.shape[0]
    img=np.zeros((n,n,3),np.float32); g=np.clip(H/80,0,1)
    gy,gx=np.gradient(H); shade=np.clip(0.8+(gx-gy)*0.12,0.4,1.15)
    img[...,0]=(90+110*g)*shade; img[...,1]=(125+80*g)*shade; img[...,2]=(70+60*g)*shade
    img[H<=0]=[40,70,120]
    im=Image.fromarray(np.clip(img,0,255).astype(np.uint8)[::-1])
    x0,z0,x1,z1 = crop if crop else (-S/2,-S/2,S/2,S/2)
    # crop in pixel space
    def gp(x,z): return ((x/S+0.5)*(n-1),(0.5-z/S)*(n-1))
    a=gp(x0,z1); b=gp(x1,z0); im=im.crop((int(a[0]),int(a[1]),int(b[0]),int(b[1]))).resize((res,res))
    sc=res/(x1-x0)
    def px(x,z): return ((x-x0)*sc,(z1-z)*sc)
    d=ImageDraw.Draw(im)
    for p in w['paths']:
        q=rmap.path(p); pts=[px(a[0],a[2]) for a in q['nodes']]
        nm=q['name']; col=(255,140,0) if nm.startswith('Road') else (10,10,10) if nm.startswith('Rail') else (60,160,255)
        d.line(pts,fill=col,width=4 if nm.startswith('Rail') else 3)
        d.text((pts[len(pts)//2][0]+4,pts[len(pts)//2][1]),nm,fill=(255,255,255))
        d.ellipse([pts[0][0]-3,pts[0][1]-3,pts[0][0]+3,pts[0][1]+3],fill=col)
        d.ellipse([pts[-1][0]-3,pts[-1][1]-3,pts[-1][0]+3,pts[-1][1]+3],fill=col)
    P=[rmap.prefab(p) for p in w['prefabs']]
    for p in P:
        if p['category']=='Monument':
            x,y=px(p['pos'][0],p['pos'][2]); d.ellipse([x-7,y-7,x+7,y+7],outline=(255,0,0),width=2)
    if extra: extra(d,px)
    im.save(out)
