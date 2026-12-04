from PIL import Image, ImageDraw, ImageFont
import sys
W,H=1080,1350
SRC='/home/claude/work/personal_src/china_thumbs/'
OUT='/home/claude/niko-videos/carruseles/personal/2026-12-04/'
FP='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def font(sz,w='Bold'):
    f=ImageFont.truetype(FP,sz); f.set_variation_by_name(w); return f
BG=(242,239,233); INK=(17,17,17); ACC=(181,83,46)
N=8
def wrap(d,text,f,maxw):
    words=text.split();lines=[];cur=''
    for w in words:
        t=(cur+' '+w).strip()
        if d.textlength(t,font=f)<=maxw: cur=t
        else: lines.append(cur);cur=w
    lines.append(cur);return lines
def chrome(d,i,light=False):
    c=(255,255,255) if light else (90,90,90)
    d.text((72,64),'@tinchomiguel_',font=font(30,'Medium'),fill=c)
    t=f'{i}/{N}';f=font(30,'Medium');d.text((W-72-d.textlength(t,font=f),64),t,font=f,fill=c)
def typo(i,text,size=84,small=None,accent_first=None,y=None):
    im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im);chrome(d,i)
    f=font(size);lines=wrap(d,text,f,W-144);lh=int(size*1.2)
    th=lh*len(lines);y0=y if y else (H-th)//2-40
    d.rectangle([72,y0-40,72+110,y0-30],fill=ACC)
    for k,l in enumerate(lines): d.text((72,y0+k*lh),l,font=f,fill=INK)
    if small:
        fs=font(42,'Medium');sl=wrap(d,small,fs,W-144)
        for k,l in enumerate(sl): d.text((72,y0+th+50+k*58),l,font=fs,fill=(70,70,70))
    return im
def photo(i,fn,text,cy=0.35,size=66):
    src=Image.open(SRC+fn).convert('RGB');sw,sh=src.size
    ch=int(sw*H/W);top=int(max(0,min(sh-ch,sh*cy-ch/2)))
    im=src.crop((0,top,sw,top+ch)).resize((W,H),Image.LANCZOS)
    ov=Image.new('RGBA',(W,H),(0,0,0,0));od=ImageDraw.Draw(ov)
    for y in range(H//2,H):
        a=int(215*((y-H//2)/(H/2))**1.4);od.line([(0,y),(W,y)],fill=(0,0,0,a))
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');d=ImageDraw.Draw(im)
    chrome(d,i,True);f=font(size);lines=wrap(d,text,f,W-144);lh=int(size*1.2)
    y0=H-90-lh*len(lines)
    d.rectangle([72,y0-34,72+110,y0-24],fill=(255,255,255))
    for k,l in enumerate(lines): d.text((72,y0+k*lh),l,font=f,fill=(255,255,255))
    return im
slides=[
 typo(1,'Mis viejos vendían alpargatas en una combi. Hoy viajo a China.',size=82),
 typo(2,'Nací en el fondo de una fábrica de zapatos, en San Juan.',size=80),
 typo(3,'Mis viejos hacían alpargatas y ojotas.',size=84,small='Las salíamos a vender en una combi.'),
 photo(4,'full_20.jpg','Hoy fabrico zapatos en San Juan y viajo a buscar materiales.',cy=0.60),
 photo(5,'full_26.jpg','Casi 40 años en el mundo del zapato.',cy=0.67),
 photo(6,'full_57.jpg','En China fui a buscar cuero, capellada, tera y hasta botines mineros.',cy=0.60,size=58),
 typo(7,'Y después se fabrica en San Juan.',size=88,small='El viaje es parte del oficio.'),
 typo(8,'¿Qué negocio de tu familia empezó chiquito? Contame abajo.',size=78),
]
for i,s in enumerate(slides,1):
    s.save(OUT+f'slide_{i:02d}.jpg',quality=88,optimize=True)
sh=Image.new('RGB',(4*360,2*450),'white')
for i,s in enumerate(slides):
    t=s.resize((360,450));sh.paste(t,((i%4)*360,(i//4)*450))
sh.save('/tmp/claude-0/-home-claude-niko-videos/4ab87b27-1bfd-51de-bbee-e3e101c72d89/scratchpad/c1204.jpg')
