# Carrusel personal v2 (historia). Solo frases dichas por Martín en el reel 2026-11-28_02 y datos ya publicados por él.
# Fuente de fotos: cuadros del propio reel (t=7s y t=27s), recortados arriba para no tapar con los subtítulos.
from PIL import Image, ImageDraw, ImageFont
import sys, os
W,H=1080,1350
HERE=os.path.dirname(os.path.abspath(__file__))
FR=sys.argv[1] if len(sys.argv)>1 else HERE   # carpeta con a.jpg (t=7s) y b.jpg (t=27s)
FP='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def font(sz,w='Bold'):
    f=ImageFont.truetype(FP,sz); f.set_variation_by_name(w); return f
DARK=(20,18,16); CREAM=(242,239,233); ACC=(214,106,60); N=8
def wrap(d,t,f,mw):
    L=[];c=''
    for w in t.split():
        x=(c+' '+w).strip()
        if d.textlength(x,font=f)<=mw:c=x
        else:L.append(c);c=w
    L.append(c);return L
def chrome(d,i,col):
    d.text((72,64),'@tinchomiguel_',font=font(30,'Medium'),fill=col)
    t=f'{i}/{N}';f=font(30,'Medium');d.text((W-72-d.textlength(t,font=f),64),t,font=f,fill=col)
def block(d,text,size,y0,col,small=None,scol=(190,190,190),bar=ACC):
    f=font(size);L=wrap(d,text,f,W-144);lh=int(size*1.18)
    d.rectangle([72,y0-40,182,y0-30],fill=bar)
    for k,l in enumerate(L):d.text((72,y0+k*lh),l,font=f,fill=col)
    end=y0+lh*len(L)
    if small:
        fs=font(42,'Medium')
        for k,l in enumerate(wrap(d,small,fs,W-144)):d.text((72,end+44+k*58),l,font=fs,fill=scol)
    return end
def dark(i,text,size=88,small=None,y=None):
    im=Image.new('RGB',(W,H),DARK);d=ImageDraw.Draw(im);chrome(d,i,(150,150,150))
    th=int(size*1.18)*len(wrap(d,text,font(size),W-144))
    block(d,text,size,y if y else (H-th)//2-50,(255,255,255),small);return im
def cream(i,text,size=84,small=None):
    im=Image.new('RGB',(W,H),CREAM);d=ImageDraw.Draw(im);chrome(d,i,(90,90,90))
    th=int(size*1.18)*len(wrap(d,text,font(size),W-144))
    block(d,text,size,(H-th)//2-50,(17,17,17),small,(70,70,70));return im
def photo(i,fn,text,size=60,small=None):
    im=Image.new('RGB',(W,H),DARK);d=ImageDraw.Draw(im)
    src=Image.open(os.path.join(FR,fn)).convert('RGB').crop((0,150,1080,1050))
    im.paste(src,(0,0));d=ImageDraw.Draw(im);chrome(d,i,(255,255,255))
    block(d,text,size,970,(255,255,255),small);return im
S=[
 dark(1,'El fondo de mi casa era una fábrica de zapatos.',size=90,small='Esta es mi historia.'),
 cream(2,'Nací ahí. Adentro de una fábrica, en el fondo de mi casa.',size=78),
 cream(3,'Mis viejos hacían alpargatas y ojotas.',size=84,small='Las salíamos a vender en una combi.'),
 photo(4,'a.jpg','Amo los zapatos porque nací ahí. Me apasionaron toda la vida.'),
 cream(5,'Terminé laburando en el comercio, la otra rama de la fábrica.',size=76),
 dark(6,'Hoy llevo casi 40 años entre la fábrica, los negocios y viajando.',size=78),
 photo(7,'b.jpg','Cuando me ven viajando, ando vendiendo nuestra marca.',size=58,small='Vía Lola, por todo el país.'),
 dark(8,'¿Qué negocio arrancó en el fondo de tu casa? Contame abajo.',size=76,small='Mandáselo a alguien que empezó de cero.'),
]
out=os.path.join(HERE,'out') if False else HERE
for i,s in enumerate(S,1):s.save(os.path.join(out,f'slide_{i:02d}.jpg'),quality=86,optimize=True)
sh=Image.new('RGB',(4*360,2*450),'white')
for i,s in enumerate(S):sh.paste(s.resize((360,450)),((i%4)*360,(i//4)*450))
sh.save('/tmp/claude-0/w/c_v2.jpg')
