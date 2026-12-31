import json,sys,os
from PIL import Image,ImageDraw,ImageFont
W,H,FOTO,MX=1080,1350,888,96
COL={"niko":{"fuerte":("#D3121A","#FFFFFF","#E9E9E9"),"oscuro":("#17171A","#FFFFFF","#D3121A"),"gris":("#DADADA","#17171A","#D3121A")},"vialola":{"fuerte":("#C2186B","#FFFFFF","#EFE6EA"),"oscuro":("#2A1720","#FFFFFF","#C2186B"),"gris":("#EADFE4","#2A1720","#C2186B")}}
def F(s,p):
    f=ImageFont.truetype("Inter.ttf",s); f.set_variation_by_axes([28,p]); return f
C=json.load(open(sys.argv[1])); os.makedirs(sys.argv[2],exist_ok=True)
for i,p in enumerate(C["placas"],1):
    im=Image.open(p["foto"]).convert("RGB"); x,y,w=p["recorte"]; h=round(w*FOTO/W); assert x+w<=im.width and y+h<=im.height,(im.size,h)
    bg,tinta,lin=COL[C["marca"]][p["franja"]]; c=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(c)
    c.paste(im.crop((x,y,x+w,y+h)).resize((W,FOTO)),(0,0)); d.rectangle((0,FOTO,W,FOTO+13),fill=lin)
    s=p.get("cuerpo",68); alto=H-FOTO-14
    while True:
        L=[]
        for k,(e,t) in enumerate(p["texto"]):
            f=F(s,700 if e=="titulo" else 600); l=""
            for q in t.split():
                n=(l+" "+q).strip()
                if l and d.textlength(n.replace("~"," "),font=f)>W-2*MX: L.append((l,f,0)); l=q
                else: l=n
            L.append((l,f,s*.32 if k<len(p["texto"])-1 else 0))
        tot=sum(s*1.22+g for _,_,g in L)
        if tot<=alto-90 or s<40: break
        s-=1
    yy=FOTO+14+(alto-tot)/2
    for l,f,g in L: d.text((MX,yy+s*.61),l.replace("~"," "),font=f,fill=tinta,anchor="lm"); yy+=s*1.22+g
    c.save(f"{sys.argv[2]}/slide_{i:02d}.jpg",quality=92); print(i,s)
