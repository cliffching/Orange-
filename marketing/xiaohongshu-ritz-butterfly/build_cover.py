import numpy as np, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

S = 2                      # render scale: 1 -> 1080x1440, 2 -> 2160x2880
def s(v): return int(round(v*S))

random.seed(11)
W,H = s(1080), s(1440)
UP='/root/.claude/uploads/81bb080e-32ce-5560-a3e3-1af3bd5d96dd/'
POSTER=UP+'1ec95013-image.jpg'

# ---------- background: gradient sampled from the poster's own bands ----------
p=Image.open(POSTER).convert('RGB')
med=np.median(np.asarray(p).astype(np.float32),axis=1); Hp=med.shape[0]
ys=np.clip((np.arange(H)/H*(Hp-120)+60).astype(int),0,Hp-1)
bg=Image.fromarray(np.repeat(med[ys][:,None,:],W,axis=1).astype(np.uint8),'RGB')
bg=bg.filter(ImageFilter.GaussianBlur(2*S))
bg=ImageEnhance.Color(bg).enhance(1.12)

streak=Image.new('L',(W,H),0); sd=ImageDraw.Draw(streak)
for i in range(4):
    x0=random.randint(-s(200),W); y0=random.randint(s(100),H)
    sd.line([(x0,y0),(x0+random.randint(s(600),s(1300)),y0-random.randint(s(250),s(600)))],
            fill=random.randint(20,42), width=random.randint(s(70),s(160)))
streak=streak.filter(ImageFilter.GaussianBlur(70*S))
bg=Image.composite(Image.new('RGB',(W,H),(255,255,255)),bg,streak)
base=bg.convert('RGBA')

st=Image.new('RGBA',(W,H),(0,0,0,0)); sdr=ImageDraw.Draw(st)
for _ in range(170*S):
    x=random.randint(0,W); y=random.randint(0,H); r=random.choice([1,1,1,2,2,3])*S
    sdr.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,random.randint(80,215)))
st=st.filter(ImageFilter.GaussianBlur(0.6*S))
base=Image.alpha_composite(base,st)

# ---------- photo tiles ----------
def smart(path,tw,th,fx=0.5,fy=0.5):
    im=Image.open(path).convert('RGB'); w,h=im.size; tr=tw/th
    if w/h>tr: nh=h; nw=int(h*tr)
    else: nw=w; nh=int(w/tr)
    x0=int(min(max(w*fx-nw/2,0),w-nw)); y0=int(min(max(h*fy-nh/2,0),h-nh))
    im=im.crop((x0,y0,x0+nw,y0+nh)).resize((tw,th),Image.LANCZOS)
    im=ImageEnhance.Color(im).enhance(1.07); im=ImageEnhance.Contrast(im).enhance(1.04)
    im=im.filter(ImageFilter.UnsharpMask(radius=1.6*S, percent=55, threshold=3))
    return im

def rounded(im,r=12,border=3):
    r=s(r); border=s(border); w,h=im.size
    m=Image.new('L',(w,h),0); ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],r,fill=255)
    out=Image.new('RGBA',(w,h),(0,0,0,0)); out.paste(im,(0,0)); out.putalpha(m)
    ImageDraw.Draw(out).rounded_rectangle([border//2,border//2,w-1-border//2,h-1-border//2],
                                          r,outline=(255,255,255,220),width=border)
    return out

def place(canvas,tile,x,y):
    pad=s(22)
    sh=Image.new('RGBA',(tile.width+pad*2,tile.height+pad*2),(0,0,0,0))
    black=Image.new('RGBA',tile.size,(0,0,0,255))
    black.putalpha(tile.split()[3].point(lambda v:int(v*0.5)))
    sh.paste(black,(pad,pad+s(6))); sh=sh.filter(ImageFilter.GaussianBlur(12*S))
    canvas.alpha_composite(sh,(x-pad,y-pad)); canvas.alpha_composite(tile,(x,y))

M=s(48); GW=W-2*M; g=s(10); col=(GW-2*g)//3
HERO_Y=s(500); HERO_H=s(330)
BY=HERO_Y+HERO_H+g; BH=s(296)
CY=BY+BH+g; CH=s(206)
imgs=[UP+n+'-image.jpg' for n in
      ['c2146c52','07a0b77f','4118bd21','e406b22c','4c3db4fe','5ebb578d','02d1baa2']]
place(base,rounded(smart(imgs[0],GW,HERO_H,0.50,0.50),14),M,HERO_Y)
for i,(f,fx,fy) in enumerate([(imgs[1],0.42,0.62),(imgs[2],0.50,0.66),(imgs[3],0.52,0.66)]):
    place(base,rounded(smart(f,col,BH,fx,fy),12),M+i*(col+g),BY)
for i,(f,fx,fy) in enumerate([(imgs[4],0.50,0.50),(imgs[5],0.50,0.54),(imgs[6],0.42,0.46)]):
    place(base,rounded(smart(f,col,CH,fx,fy),12),M+i*(col+g),CY)

# ---------- logo lockup ----------
logo=Image.open('logo_lockup.png'); lw=s(548)
logo=logo.resize((lw,int(logo.height*lw/logo.width)),Image.LANCZOS)
base.alpha_composite(logo,((W-lw)//2,s(44)))

# ---------- type ----------
SER='/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc'
SERR='/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
ITA='/mnt/skills/examples/canvas-design/canvas-fonts/CrimsonPro-Italic.ttf'
def F(p,size): return ImageFont.truetype(p,s(size))

def draw_text(canvas,xy,text,font,fill,glow=None,track=0):
    layer=Image.new('RGBA',canvas.size,(0,0,0,0)); d=ImageDraw.Draw(layer)
    if track==0: d.text(xy,text,font=font,fill=fill,anchor='mm')
    else:
        ws=[d.textlength(c,font=font) for c in text]
        total=sum(ws)+track*(len(text)-1); x=xy[0]-total/2
        for c,wd in zip(text,ws):
            d.text((x,xy[1]),c,font=font,fill=fill,anchor='lm'); x+=wd+track
    if glow:
        gl=layer.filter(ImageFilter.GaussianBlur(glow[1]*S))
        ga=np.asarray(gl).copy(); ga[...,0:3]=glow[0][:3]
        ga[...,3]=(ga[...,3]*glow[0][3]/255).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(ga,'RGBA'))
    canvas.alpha_composite(layer)

CYT=(205,242,255,255); GLOW=((110,215,255,200),18)
ft=F(SER,94)
draw_text(base,(W/2,s(258)),'「庄生晓梦',ft,CYT,glow=GLOW,track=s(9))
draw_text(base,(W/2,s(362)),'迷蝴蝶」',ft,CYT,glow=GLOW,track=s(9))
draw_text(base,(W/2,s(428)),'陆 离 艺 术 展',F(SERR,34),(235,248,255,242),glow=((80,175,255,130),11))
draw_text(base,(W/2,s(468)),'Lost in the Butterfly Dream',F(ITA,31),(226,240,252,230),glow=((40,90,150,110),9))
draw_text(base,(W/2,CY+CH+s(36)),'2026.08.29 — 11.30   北京丽思卡尔顿酒店 · L层艺术空间',
          F(SERR,25),(244,248,255,240),glow=((30,40,90,120),8))
ImageDraw.Draw(base).rectangle([s(24),s(24),W-s(25),H-s(25)],outline=(255,255,255,110),width=s(2))

# ---------- butterflies lifted from the poster ----------
def hue(im,shift,sat=1.0,scale=1.0,rot=0,flip=False):
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    r,gg,b,a=im.split()
    hh,ss,vv=Image.merge('RGB',(r,gg,b)).convert('HSV').split()
    hn=Image.fromarray(((np.asarray(hh).astype(int)+shift)%256).astype('uint8'))
    if sat!=1.0: ss=ss.point(lambda v:min(255,int(v*sat)))
    out=Image.merge('HSV',(hn,ss,vv)).convert('RGBA'); out.putalpha(a)
    sc=scale*S
    if sc!=1.0: out=out.resize((max(1,int(out.width*sc)),max(1,int(out.height*sc))),Image.LANCZOS)
    if rot: out=out.rotate(rot,expand=True,resample=Image.BICUBIC)
    return out

BYE=Image.open('f_yellow.png'); BGR=Image.open('f_green.png')
def bpaste(canvas,bf,x,y,op=1.0):
    if op<1.0:
        a=bf.split()[3].point(lambda v:int(v*op)); bf=bf.copy(); bf.putalpha(a)
    gl=bf.filter(ImageFilter.GaussianBlur(16*S))
    ga=np.asarray(gl).copy(); ga[...,3]=(ga[...,3]*0.42).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(ga,'RGBA'),(x,y)); canvas.alpha_composite(bf,(x,y))

for src,sh,sat,sc,rot,flip,(x,y),op in [
 (BYE,   0,1.00,0.44,-14,False,(792,  74),1.00),
 (BGR, 118,1.00,0.36, 16,True ,( 26, 282),1.00),
 (BGR,  58,1.00,0.26,-22,False,(892, 398),0.96),
 (BYE, 150,1.05,0.22, 26,True ,( 54, 752),0.95),
 (BGR, 205,1.00,0.25, -6,False,(930,1146),1.00),
 (BYE,  96,1.00,0.15, 40,False,(178, 150),0.85),
 (BGR,   0,1.00,0.13,-30,True ,(742, 470),0.80),
 (BYE, 186,1.00,0.15, 14,False,( 18,1156),0.88),
]:
    bpaste(base,hue(src,sh,sat,sc,rot,flip),s(x),s(y),op)

out=base.convert('RGB')
out.save('封面_庄生晓梦迷蝴蝶.jpg',quality=96,subsampling=0,optimize=True)
out.resize((600,800),Image.LANCZOS).save('cover_prev.png')
print('rendered',out.size)
