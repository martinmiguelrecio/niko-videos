# Carrusel personal v3: viaje al norte (9-10/11/2026). Solo datos reales: texto de Martín en 'Documento de Martin',
# nombres de archivo (fechas), reel 2026-11-26_01_rueda-ruta y frase de Martín del reel 2026-11-28_02.
from PIL import Image, ImageDraw, ImageFont
import os
W,H=1080,1350
HERE=os.path.dirname(os.path.abspath(__file__));SRC=os.path.join(HERE,'src')
FP='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def font(sz,w='Bold'):
    f=ImageFont.truetype(FP,sz);f.set_variation_by_name(w);return f
DARK=(20,18,16);ACC=(214,106,60);N=8
def wrap(d,t,f,mw):
    L=[];c=''
    for w in t.split():
        x=(c+' '+w).strip()
        if d.textlength(x,font=f)<=mw:c=x
        else:L.append(c);c=w
    L.append(c);return L
def chrome(d,i):
    d.text((72,64),'@tinchomiguel_',font=font(30,'Medium'),fill=(255,255,255))
    t=f'{i}/{N}';f=font(30,'Medium');d.text((W-72-d.textlength(t,font=f),64),t,font=f,fill=(255,255,255))
def text(d,t,size,y_bottom,small=None):
    f=font(size);L=wrap(d,t,f,W-144);lh=int(size*1.18)
    sm=[]
    if small:
        fs=font(40,'Medium');sm=wrap(d,small,fs,W-144)
    tot=lh*len(L)+(50+58*len(sm) if sm else 0)
    y0=y_bottom-tot
    d.rectangle([72,y0-36,182,y0-26],fill=ACC)
    for k,l in enumerate(L):d.text((72,y0+k*lh),l,font=f,fill=(255,255,255))
    for k,l in enumerate(sm):d.text((72,y0+lh*len(L)+44+k*58),l,font=font(40,'Medium'),fill=(215,215,215))
def photo(i,fn,t,size=70,cy=0.5,small=None):
    src=Image.open(os.path.join(SRC,fn)).convert('RGB');sw,sh=src.size
    sc=max(W/sw,H/sh);src=src.resize((int(sw*sc)+1,int(sh*sc)+1),Image.LANCZOS);sw,sh=src.size
    top=int(max(0,min(sh-H,sh*cy-H/2)));left=(sw-W)//2
    im=src.crop((left,top,left+W,top+H))
    ov=Image.new('RGBA',(W,H),(0,0,0,0));od=ImageDraw.Draw(ov)
    for y in range(int(H*0.40),H):
        a=int(225*((y-H*0.40)/(H*0.60))**1.3);od.line([(0,y),(W,y)],fill=(0,0,0,a))
    for y in range(0,260):
        od.line([(0,y),(W,y)],fill=(0,0,0,int(110*(1-y/260))))
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');d=ImageDraw.Draw(im)
    chrome(d,i);text(d,t,size,H-95,small);return im
def dark(i,t,size=80,small=None):
    im=Image.new('RGB',(W,H),DARK);d=ImageDraw.Draw(im);chrome(d,i)
    f=font(size);L=wrap(d,t,f,W-144);th=int(size*1.18)*len(L)
    text(d,t,size,(H+th)//2,small);return im
S=[
 photo(1,'rueda_a.jpg','Camino a La Rioja, mirá cómo quedó la rueda.',size=84,cy=0.62),
 photo(2,'ruta_molinos.jpg','Viajo por el país vendiendo nuestra marca.',size=76,cy=0.55),
 photo(3,'ruta_camino.jpg','9 y 10 de noviembre. Viaje al norte.',size=76,cy=0.5),
 photo(4,'rueda_b.jpg','Paramos en la ruta a cambiar la rueda.',size=76,cy=0.6),
 dark(5,'Casualidad: quedamos vivos.',size=96),
 photo(6,'cerros.jpg','Y seguimos viaje.',size=88,cy=0.55),
 dark(7,'Casi 40 años entre la fábrica, los negocios y viajando.',size=80,small='Vía Lola, por todo el país.'),
 dark(8,'¿Cuál fue tu peor susto en la ruta? Contame abajo.',size=76,small='Mandáselo a alguien que viaja por laburo.'),
]
for i,s in enumerate(S,1):s.save(os.path.join(HERE,f'slide_{i:02d}.jpg'),quality=86,optimize=True)
sh=Image.new('RGB',(4*360,2*450),'white')
for i,s in enumerate(S):sh.paste(s.resize((360,450)),((i%4)*360,(i//4)*450))
sh.save('/tmp/claude-0/w/c_v3.jpg')
