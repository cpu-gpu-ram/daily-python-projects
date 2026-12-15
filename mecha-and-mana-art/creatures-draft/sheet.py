from creatures import *
from PIL import Image, ImageDraw, ImageFont
S=6
rows=[('Slime  (idle, squash, hop, land)',[slime(9,7),slime(10,6,blink=True),slime(7,9,lift=3),slime(11,5)]),
      ('Zombie  (walk x4, lunge)',[zombie(0),zombie(1),zombie(2),zombie(3),zombie(1,attack=True)]),
      ('Bat  (flap x3)',[bat(0),bat(1),bat(2)]),
      ('Bird  (perched, flap up, flap down)',[bird(0),bird(1),bird(2)])]
W=1300; y=20
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
except: font=ImageFont.load_default()
H=sum(max(a.shape[0] for a in fr)*S+70 for _,fr in rows)+30
sheet=Image.new('RGBA',(W,H),(30,34,44,255)); d=ImageDraw.Draw(sheet)
for title,fr in rows:
    d.text((24,y),title,fill=(220,226,236),font=font); y+=34
    x=24
    for a in fr:
        im=Image.fromarray(a,'RGBA').resize((a.shape[1]*S,a.shape[0]*S),Image.NEAREST)
        d.rectangle([x-4,y-4,x+im.width+4,y+im.height+4],fill=(44,50,64,255))
        sheet.alpha_composite(im,(x,y)); x+=im.width+28
    y+=max(a.shape[0] for a in fr)*S+36
sheet.save('creatures_preview.png'); print(sheet.size)
# in-game scale scene (3x): night cave mouth strip
from PIL import Image
S2=3
sc=Image.new('RGBA',(1300,330),(22,26,40,255)); d=ImageDraw.Draw(sc)
d.text((24,14),'In-game scale (3x), next to the 1-tile grid',fill=(220,226,236),font=font)
# ground tiles: simple placeholder grid lines to show 16px tile size
gy=270
for x in range(0,1300,16*S2):
    d.rectangle([x,gy,x+16*S2-1,gy+16*S2-1],fill=(74,56,40,255),outline=(58,43,30,255))
    d.rectangle([x,gy,x+16*S2-1,gy+2*S2],fill=(70,120,58,255))
def put(a,x):
    im=Image.fromarray(a,'RGBA').resize((a.shape[1]*S2,a.shape[0]*S2),Image.NEAREST)
    # find lowest opaque row so it stands on ground
    import numpy as np
    rows=np.where(a[...,3].any(1))[0]; bottom=(rows[-1]+1)*S2
    sc.alpha_composite(im,(x,gy-bottom)); return im
put(slime(9,7),80); put(zombie(1),260)
im=Image.fromarray(bat(0),'RGBA').resize((28*S2,18*S2),Image.NEAREST); sc.alpha_composite(im,(520,90))
im=Image.fromarray(bird(1),'RGBA').resize((22*S2,18*S2),Image.NEAREST); sc.alpha_composite(im,(760,70))
put(bird(0),980); put(slime(11,5),1120)
sc.save('creatures_ingame.png')
