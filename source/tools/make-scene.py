# Makes the site background from the person's own painted village (Village_on_hillside_with_terraces) and the madal from their festival scene.
#   python3 source/tools/make-scene.py <village.jpg> <festival.jpg> <work folder> <media folder>
# 1. cut the picture into sky, village and near flowers; 2. paint in what each cut left behind; 3. relight a night version with lamps
# and stars; 4. save sharp layers (-sm for phones) and one hazy flat copy (v-soft) for pages with a lot of text.
# Needs numpy, opencv-python-headless, pillow, pymatting.
import sys
VILLAGE,FESTIVAL,WORK,OUT=sys.argv[1:5]
import cv2,numpy as np
from pymatting import estimate_alpha_cf,estimate_foreground_ml
im=cv2.imread(VILLAGE)[:,:,::-1];H,W=im.shape[:2]
def poly(p):
    m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.array(p,np.int32)],255);return m
# sure ridge line of the near hill (inside) and a line safely outside
ins=[(0,300),(20,275),(60,275),(105,310),(122,345),(125,318),(165,318),(210,325),(245,322),(290,318),(290,345),(340,365),(362,330),(350,295),(395,265),(440,235),(500,228),(560,265),(600,300),(605,340),(560,365),(600,440),(620,455),(612,412),(650,392),(690,415),(690,448),(705,440),(708,400),(740,392),(765,410),(755,440),(740,455),(790,470),(850,482),(900,492),(960,503),(1010,515),(1045,520),(1070,522),(1080,510),(1120,502),(1165,528),(1175,555),(1200,560),(1210,490),(1240,462),(1290,470),(1320,500),(1340,490),(1376,480),(1376,768),(0,768)]
out=[(0,222),(40,215),(95,228),(130,268),(150,280),(205,282),(225,268),(262,266),(310,276),(320,318),(326,250),(360,232),(430,196),(520,200),(590,235),(640,290),(640,362),(600,398),(566,392),(588,415),(600,392),(645,372),(700,392),(712,372),(745,370),(785,408),(778,440),(822,460),(815,425),(850,422),(872,440),(868,462),(900,455),(930,475),(985,488),(1000,472),(1022,476),(1030,450),(1070,445),(1110,470),(1140,470),(1180,470),(1195,440),(1240,438),(1300,455),(1330,462),(1376,455),(1376,768),(0,768)]
A=poly(ins);B=poly(out)
tri=np.full((H,W),.5);tri[A>0]=1;tri[B==0]=0
A2=cv2.erode(A,np.ones((3,3)));tri[(A>0)&(A2==0)]=.5
def matte(tri,name):
    ys,xs=np.where(tri==.5);y0,y1=max(0,ys.min()-12),min(H,ys.max()+12);x0,x1=max(0,xs.min()-12),min(W,xs.max()+12)
    f=im[y0:y1,x0:x1]/255.;t=tri[y0:y1,x0:x1]
    a=tri.copy();al=estimate_alpha_cf(f,t);a[y0:y1,x0:x1]=al
    fg=im/255.;fg=fg.copy();fg[y0:y1,x0:x1]=estimate_foreground_ml(f,al)
    np.savez_compressed(f'{WORK}/{name}.npz',a=a.astype(np.float32),fg=(fg*255).astype(np.uint8))
matte(tri,'mid')
# rhododendron bush in the near right corner
ins2=[(1376,575),(1340,562),(1300,560),(1250,556),(1215,570),(1190,600),(1180,640),(1150,655),(1135,690),(1150,725),(1165,768),(1376,768)]
out2=[(1376,520),(1330,518),(1260,518),(1195,530),(1165,560),(1150,600),(1098,640),(1100,690),(1110,715),(1112,768),(1376,768)]
A=poly(ins2);B=poly(out2);tri=np.full((H,W),.5);tri[A>0]=1;tri[B==0]=0
matte(tri,'front')

# ---------- layers, day and night ----------
import cv2,numpy as np,random
from PIL import Image
S=1.5;im=cv2.imread(VILLAGE)[:,:,::-1].astype(np.float32)/255;H,W=im.shape[:2]
def load(n): d=np.load(f'{WORK}/{n}.npz');return d['a'].astype(np.float32),d['fg'].astype(np.float32)/255
am,fm=load('mid');af,ff=load('front')
am=np.clip((am-.04)/.92,0,1);af=np.clip((af-.12)/.8,0,1)
out=np.zeros((H,W),np.uint8)
P=[(0,226),(40,219),(90,232),(126,268),(148,284),(205,286),(225,274),(262,270),(308,276),(324,262),(342,244),(360,232),(430,196),(520,200),(596,235),(650,298),(650,372),(606,398),(566,392),(588,415),(600,392),(645,372),(1376,768),(0,768)]
cv2.fillPoly(out,[np.array(P,np.int32)],255);out=cv2.GaussianBlur(out.astype(np.float32)/255,(0,0),1.6)
reg=np.zeros((H,W),np.float32);reg[:,:352]=1;reg[318:405,560:656]=1;reg=cv2.GaussianBlur(reg,(0,0),3)
b=out*reg;fm=fm*(1-b[...,None])+im*b[...,None];am=np.maximum(am,b)
def fill(img,known):   # smooth fill: weighted blurs from fine to coarse
    r=img*known[...,None];w=known.copy();o=img*known[...,None];ow=known.copy()
    for s in (3,6,12,25,50,100,200):
        br=cv2.GaussianBlur(r,(0,0),s);bw=cv2.GaussianBlur(w,(0,0),s);f=np.clip(bw*3,0,1)*(1-ow)*(bw>1e-3)
        o+=br/np.maximum(bw,1e-4)[...,None]*f[...,None];ow+=f
    return o/np.maximum(ow,1e-4)[...,None]
kb=(cv2.dilate(am,np.ones((9,9)))<.02).astype(np.float32);kb=np.where(reg>.5,(am<.6).astype(np.float32),kb);back=fill(im,kb)
kf=(cv2.dilate(af,np.ones((9,9)))<.02).astype(np.uint8)
u=(fm*255).astype(np.uint8);mid=cv2.inpaint(u,1-kf,5,cv2.INPAINT_TELEA).astype(np.float32)/255
# the bush hides the hill's own edge there: make the hill solid behind it
am=np.where(kf==0,np.maximum(am,(np.arange(H)[:,None]>565).astype(np.float32)),am)
def up(x): return np.clip(cv2.resize(x,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4),0,1)
def sharp(x): return np.clip(x+.55*(x-cv2.GaussianBlur(x,(0,0),1.3)),0,1)
L=dict(sky=(sharp(up(back)),None),village=(sharp(up(mid)),up(am)),front=(sharp(up(ff)),up(af)))
hh,ww=int(H*S),int(W*S);yy,xx=np.mgrid[0:hh,0:ww].astype(np.float32);X=xx/S;Y=yy/S
lum=lambda c:(c@np.array([.3,.59,.11],np.float32))[...,None]
def glow(spots):
    g=np.zeros((hh,ww),np.float32)
    for x,y,rx,ry,k in spots: g+=k*np.exp(-(((X-x)/rx)**2+((Y-y)/ry)**2))
    return g[...,None]
# lamp light: small bright openings and the wide pool each one throws
WIN=[(314,537,6,11,1.5),(345,628,26,26,1.0),(370,404,22,9,1.0),(306,346,8,5,.9),(176,336,14,5,.9),(163,310,18,4,.7),(664,428,5,5,1.4),(628,455,12,8,1.0),(1140,551,16,6,1.0),(1098,540,6,4,.8)]
POOL=[(345,650,95,60,.5),(200,560,130,50,.13),(372,412,70,32,.5),(640,455,60,34,.45),(1130,555,60,26,.45),(176,335,60,24,.3),(487,455,80,30,.22)]
gw,gp=glow(WIN),glow(POOL)
def night(c,k):
    l=lum(c);c=l+(c-l)*.55
    if k=='sky':
        t=np.clip(Y/470,0,1)[...,None];sky=np.array([.035,.075,.14])*(1-t)+np.array([.13,.21,.29])*t
        d=np.clip((l-.35)/.6,0,1);n=sky*(.55+.75*d)+np.array([.16,.13,.10])*np.exp(-(((X-1130)/330)**2+((Y-330)/110)**2))[...,None]*.9
        snow=(np.exp(-(((X-1120)/290)**2+((Y-305)/50)**2)))[...,None]*np.clip(c-cv2.GaussianBlur(c,(0,0),30),-.2,.4);n=n+snow*1.0
        hill=c*np.array([.20,.33,.36]);w=np.clip((.52-l)/.2,0,1);n=n*(1-w)+hill*w
        r=random.Random(5);st=np.zeros((hh,ww),np.float32)
        for _ in range(230):
            x,y=r.randrange(ww),int(r.random()**1.4*330*S);cv2.circle(st,(x,y),0 if r.random()<.75 else 1,r.uniform(.35,1),-1,cv2.LINE_AA)
        st=cv2.GaussianBlur(st,(0,0),.7)*1.5+cv2.GaussianBlur(st,(0,0),3)*1.2;st*=(l[...,0]>.55)*np.clip((330-Y)/120,0,1);n=n+st[...,None]*np.array([1,.96,.86])
        return np.clip(n,0,1)
    n=(c**1.25)*np.array([.23,.37,.46])+np.array([.004,.010,.016])
    if k=='village':
        warm=np.array([1.,.62,.26]);n=n+c*gp*warm*1.25+gw*np.array([1.,.66,.28])*(.35+c*1.1)*.75
    else: n=n+c*np.array([.16,.03,.05])
    return np.clip(n,0,1)
def day(c,k): return np.clip(c,0,1)
def soft(layers,f,t):  # everything flattened, out of focus and hazed, for pages with a lot of text
    o=None
    for k,(c,a) in layers.items():
        c=f(c,k);o=c if o is None else o*(1-a[...,None])+c*a[...,None]
    o=cv2.resize(o.astype(np.float32),(1032,576),interpolation=cv2.INTER_AREA);o=cv2.GaussianBlur(o,(0,0),3.4)
    h=np.array([.965,.965,.93]) if t=='light' else np.array([.045,.085,.09]);m=.62 if t=='light' else .45
    return o*(1-m)+h*m
O=OUT+'/'
def save(n,c,a=None,q=80):
    x=(np.clip(c,0,1)*255+.5).astype(np.uint8)
    if a is not None: x=np.dstack([x,(np.clip(a,0,1)*255+.5).astype(np.uint8)])
    Image.fromarray(x).save(O+n+'.webp',quality=q,method=6,alpha_quality=85);import os;print(n,x.shape,os.path.getsize(O+n+'.webp')//1024,'KB')
x0,x1=int(232*S),int(740*S)
for t,f in(('light',day),('dark',night)):
    for k,(c,a) in L.items():
        g=f(c,k);save(f'v-{k}-{t}',g,a,70 if k!='sky' else 82)
        if k!='front': save(f'v-{k}-{t}-sm',g[:,x0:x1],None if a is None else a[:,x0:x1],72)
    save(f'v-soft-{t}',soft(L,f,t),None,70)

# ---------- madal ----------
import cv2,numpy as np
from PIL import Image
from pymatting import estimate_alpha_cf,estimate_foreground_ml
f=cv2.imread(FESTIVAL)[:,:,::-1][490:740,130:380]
f=cv2.resize(f,None,fx=2.4,fy=2.4,interpolation=cv2.INTER_LANCZOS4)
P=np.array([(313,285),(328,248),(352,236),(392,226),(470,196),(560,174),(640,165),(672,182),(697,212),(707,262),(698,312),(672,340),(600,364),(500,390),(420,416),(372,423),(338,408),(312,370),(303,320)],np.float32);P=(P-[260,0])*1.2
m=np.zeros(f.shape[:2],np.uint8);cv2.fillPoly(m,[P.astype(np.int32)],255)
def sp(P,n=12):
    N=len(P);o=[]
    for i in range(N):
        a,b,c,d=P[i-1],P[i],P[(i+1)%N],P[(i+2)%N]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o)
sm=np.zeros(f.shape[:2],np.uint8);cv2.fillPoly(sm,[(sp(P)*16).astype(np.int32)],255,cv2.LINE_AA,4);sm=cv2.GaussianBlur(cv2.erode(sm,np.ones((3,3))),(0,0),1.3)/255.
k=np.ones((3,3));tri=np.full(m.shape,.5);tri[cv2.erode(m,k,iterations=5)>0]=1;tri[cv2.dilate(m,k,iterations=5)==0]=0
a=estimate_alpha_cf(f/255.,tri);g=estimate_foreground_ml(f/255.,a);a=sm*np.clip(a+.45,0,1)
g=np.clip(g+.5*(g-cv2.GaussianBlur(g,(0,0),1.6)),0,1);ys,xs=np.where(a>.1);s=np.s_[ys.min()-4:ys.max()+5,xs.min()-4:xs.max()+5]
o=(np.dstack([g,a])[s]*255).astype(np.uint8);Image.fromarray(o).save(OUT+'/madal.webp',quality=86,method=6);print(o.shape)
