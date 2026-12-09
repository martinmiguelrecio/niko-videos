from PIL import Image, ImageDraw, ImageFont, ImageFilter
import subprocess, os
SRC='/home/claude/work/personal_src/v09_65.mp4'; OUT='/home/claude/work/car'
FB='/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def font(sz,w=800):
    f=ImageFont.truetype(FB,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
K=4.467  # thumb(240) -> full(1072)
def frame(t,logo=None):
    p=f'{OUT}/f{t}.jpg'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',SRC,'-frames:v','1','-q:v','2',p],check=True)
    im=Image.open(p).convert('RGB')
    if logo:
        x0,y0,x1,y1=[int(v*K) for v in logo]
        r=im.crop((x0,y0,x1,y1)).filter(ImageFilter.GaussianBlur(28)); im.paste(r,(x0,y0))
    s=1080/im.width
    return im.resize((1080,int(im.height*s)))
def crop(im,y0,h=1350,w=1080,x0=0):
    return im.crop((x0,y0,x0+w,y0+h))
def wrap(d,txt,f,maxw):
    words=txt.split();lines=[];cur=''
    for w in words:
        t=(cur+' '+w).strip()
        if d.textlength(t,font=f)<=maxw: cur=t
        else: lines.append(cur);cur=w
    lines.append(cur);return lines
def text_block(d,txt,f,x,y,maxw,fill,lh=1.18,shadow=False):
    lines=wrap(d,txt,f,maxw)
    for l in lines:
        if shadow: d.text((x+3,y+3),l,font=f,fill=(0,0,0))
        d.text((x,y),l,font=f,fill=fill); y+=int(f.size*lh)
    return y
def grad(im,top=False,h=700,a=215):
    g=Image.new('L',(1080,h))
    for i in range(h):
        v=int(a*(i/h)**1.4) if not top else int(a*((h-i)/h)**1.4)
        for x in range(1): pass
        ImageDraw.Draw(g).line([(0,i),(1080,i)],fill=v)
    blk=Image.new('RGB',(1080,h),(10,10,10))
    y=1350-h if not top else 0
    im.paste(blk,(0,y),g)
OFF=(244,241,234); INK=(18,18,18)
def tag(im,n,dark=False):
    d=ImageDraw.Draw(im);f=font(26,700);c=(255,255,255) if not dark else INK
    sh=(0,0,0) if not dark else (255,255,255)
    for dx,dy in ((2,2),(-1,-1)):
        d.text((72+dx,64+dy),'VIAJES · CHINA',font=f,fill=sh);d.text((1008-d.textlength(f'{n}/8',font=f)+dx,64+dy),f'{n}/8',font=f,fill=sh)
    d.text((72,64),'VIAJES · CHINA',font=f,fill=c);d.text((1008-d.textlength(f'{n}/8',font=f),64),f'{n}/8',font=f,fill=c)
def save(im,n): im.convert('RGB').save(f'{OUT}/slide_{n:02d}.jpg',quality=90,optimize=True)
# 1 cover
im=crop(frame(11.5,(55,10,100,70)),330); grad(im,h=760); d=ImageDraw.Draw(im)
text_block(d,'Antes de fabricar un zapato, hay que tocar el material',font(76,800),72,830,936,(255,255,255)); tag(im,1); save(im,1)
# 2 panel
ph=crop(frame(3),250,h=900); im=Image.new('RGB',(1080,1350),OFF); im.paste(ph,(0,0)); d=ImageDraw.Draw(im)
text_block(d,'Todo arranca en un muestrario: una página, un material.',font(62,800),72,960,936,INK); tag(im,2); save(im,2)
# 3 top band
im=crop(frame(16),380); grad(im,top=True,h=620); d=ImageDraw.Draw(im)
text_block(d,'Primero, el color. Cada material viene en su paleta.',font(72,800),72,130,936,(255,255,255)); tag(im,3); save(im,3)
# 4
im=crop(frame(36.5,(5,28,50,78)),400); grad(im,h=700); d=ImageDraw.Draw(im)
text_block(d,'Después, la textura. Se levanta, se dobla, se mira de cerca.',font(66,800),72,870,936,(255,255,255)); tag(im,4); save(im,4)
# 5 top panel dark
ph=crop(frame(66),420,h=860); im=Image.new('RGB',(1080,1350),(22,22,22)); im.paste(ph,(0,490)); d=ImageDraw.Draw(im)
text_block(d,'Se ve cómo se dobla y cómo toma la luz.',font(64,800),72,130,936,(240,236,228)); tag(im,5); save(im,5)
# 6
ph=crop(frame(10.5),500,h=900); im=Image.new('RGB',(1080,1350),OFF); im.paste(ph,(0,0)); d=ImageDraw.Draw(im)
text_block(d,'En cada página, el material ya hecho zapato.',font(62,800),72,960,936,INK); tag(im,6,dark=True); save(im,6)
# 7 pause
im=Image.new('RGB',(1080,1350),(18,18,18)); d=ImageDraw.Draw(im)
text_block(d,'Acá se define cómo va a verse y sentirse el zapato.',font(80,800),72,480,936,(244,241,234),lh=1.22); tag(im,7); save(im,7)
# 8 CTA
im=crop(frame(80.5),520); ov=Image.new('RGB',(1080,1350),(10,10,10)); im=Image.blend(im,ov,0.42); d=ImageDraw.Draw(im)
y=text_block(d,'¿Qué material elegirías para tu próximo zapato?',font(72,800),72,430,936,(255,255,255),shadow=True)
text_block(d,'Contame en los comentarios.',font(40,600),72,y+30,936,(235,231,222),shadow=True); tag(im,8); save(im,8)
