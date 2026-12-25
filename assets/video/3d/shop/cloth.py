# AUTO1 uniforms from the CC0 clothes textures
from PIL import Image,ImageFilter,ImageDraw
import numpy as np
C='assets/clothes/'
def srgb(h): return np.array([int(h[i:i+2],16) for i in (0,2,4)],float)
def trousers(a,m,col=(30,34,46)):      # jeans -> dark work trousers: keep the cloth detail, drop the washed patches
    L=a.mean(2); lo=np.asarray(Image.fromarray(L.astype('uint8')).filter(ImageFilter.GaussianBlur(26)),float); d=np.clip(1+(L-lo)/90,.55,1.6)*(.8+.4*lo/255)
    return np.where(m[...,None],d[...,None]*np.array(col),a)
def badge(im,cx,cy,w,rot=0):
    b=Image.open('../shop3d/badge.png').convert('RGBA'); b=b.resize((w,int(w*b.height/b.width)),Image.LANCZOS)
    if rot: b=b.rotate(rot,expand=True)
    im.paste(b,(int(cx-b.width/2),int(cy-b.height/2)),b)
for n,o,ctr,rot,split in (('male_casualsuit04','polo',None,0,810),('female_casualsuit01','polof',None,90,850)):
    im=Image.open(C+f'{n}/{n}_diffuse.png').convert('RGB'); a=np.asarray(im,float); H,W=a.shape[:2]; yy,xx=np.mgrid[:H,:W]
    r,g,b=a[...,0],a[...,1],a[...,2]; top=yy<split; 
    if n[0]=='m': disc=(xx-1142)**2+(yy-337)**2<132**2; leg=(yy>835)
    else: disc=(xx-1614)**2+(yy-520)**2<200**2; leg=(yy>885)&(xx<1580)
    sm=np.array([41,88,160.]); L=(a@[.3,.6,.1]); 
    shirt=~leg; orange=(r>150)&(r>b*1.4)
    k=np.where(disc|orange,1,np.clip(L/84,.6,1.35))
    s=k[...,None]*srgb('1b4f9e')
    s=np.where((orange&~disc)[...,None],srgb('f2c40f'),s)
    dark=(b>g*1.9)&(b>90)&~disc; s=np.where(dark[...,None],srgb('123a78'),s)
    a=np.where(shirt[...,None],s,a); a=trousers(a,leg)
    im=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    if n[0]=='m': badge(im,1195,250,118); badge(im,2048*.294*0+590,300,300)
    else: badge(im,1640,440,110,90) if 0 else badge(im,1735,455,110,90)
    im.save(f'w/{o}.png')
im=Image.open(C+'male_worksuit01/male_worksuit01_diffuse.png').convert('RGB'); a=np.asarray(im,float); H,W=a.shape[:2]; yy,xx=np.mgrid[:H,:W]
white=(a.min(2)>200)&(yy<800)&(xx>600)&(xx<1450); L=a@[.3,.6,.1]; blue=(a[...,2]>a[...,0]*1.15)&(L>40)
s=(np.clip(L/125,.3,1.5))[...,None]*srgb('1c2f55'); a=np.where(blue[...,None],s,a); a=np.where(white[...,None],srgb('1b4f9e'),a)
im=Image.fromarray(np.clip(a,0,255).astype('uint8')); badge(im,395,660,150); badge(im,1440,640,210); im.save('w/over.png')
