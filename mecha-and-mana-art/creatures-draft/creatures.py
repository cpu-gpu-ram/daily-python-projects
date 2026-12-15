from pix import *
import numpy as np, math

SLIME=['#123326','#1f5a3a','#2f8146','#4fa94f','#8dd46a','#d2f59c']
def slime(rx,ry,lift=0,blink=False):
    s=Sprite(26,20); gy=18-lift
    body=s.ellipse(13,gy-ry+1,rx,ry)&s.rect(0,0,25,gy)
    # flatten base a bit
    s.add(body,SLIME,round=5,bump=2.4,amb=0.1,gain=0.85,ao=0.3,dither=0.25)
    img=s.render()
    # translucent core: swallowed pebble + bubbles
    cy=gy-ry+3; 
    for (x,y,c) in [(14,cy+2,'#3d5a46'),(15,cy+2,'#35503f'),(14,cy+3,'#2b4334'),(15,cy+3,'#2b4334'),(16,cy+3,'#35503f')]:
        if body[y,x]: s.px(x,y,c)
    for (x,y) in [(9,cy+3),(18,cy+1)]:
        if body[y,x]: s.px(x,y,'#a7e27e')
    # specular highlight top-left
    hy=gy-2*ry+3
    for (x,y,c) in [(9,hy,'#ffffff'),(10,hy,'#f2ffe0'),(8,hy+1,'#f2ffe0'),(8,hy+2,'#d2f59c')]:
        if body[y,x]: s.px(x,y,c)
    # eyes
    ey=gy-ry+1
    if blink:
        s.pxs([(10,ey),(11,ey),(15,ey),(16,ey)],'#0b1f17')
    else:
        for ex in (10,15):
            s.pxs([(ex,ey-1),(ex+1,ey-1),(ex,ey),(ex+1,ey)],'#0b1f17'); s.px(ex,ey-1,'#ffffff')
        s.pxs([(12,ey+2),(13,ey+2)],'#123326')
    # drip at base
    s.px(6,gy-0,SLIME[1]) if body[gy-1,6] else None
    # ground shadow
    if lift>0:
        for x in range(13-rx+3,13+rx-2): s.px(x,19,'#000000',70)
    return s.img

ZSKIN=['#1d2620','#33443a','#4f6853','#718f6c','#9db58c','#c6d6ad']
ZSHIRT=['#151b26','#24324a','#36506e','#56738f','#7f9ab0']
ZPANTS=['#22190f','#3a2a1c','#5a4129','#7b5b3a','#9c7a52']
ZHAIR=['#0f0d0c','#221d1a','#38302a','#4e4439']
ZBOOT=['#100c0a','#211915','#352820','#4a392d']
def zombie(phase=0, attack=False):
    s=Sprite(26,34)
    sw=[(-3,3),(-1,1),(3,-3),(1,-1)][phase]
    bob=[0,1,0,1][phase]
    lean=2 if attack else 0
    hipx,hipy=10,21+bob
    def leg(dx,bias,boot_bias):
        knee=(hipx+dx*0.6+ (1 if dx>0 else 0), hipy+4)
        foot=(hipx+dx, 29.5)
        s.add(s.capsule((hipx+0.5,hipy),knee,1.8)|s.capsule(knee,foot,1.6),ZPANTS,round=1.5,bias=bias,ao=0.06,gain=0.85)
        fx=int(round(foot[0]))
        s.add(s.rect(fx-1,30,fx+2,31)|s.rect(fx-1,29,fx+1,29),ZBOOT,round=1,bias=boot_bias)
    ay=12+bob-(2 if attack else 0)
    hand_drop=0 if attack else 2
    # back leg, back arm
    leg(sw[1],-0.12,-0.1)
    s.add(s.capsule((10+lean,ay),(18+lean*2,ay+hand_drop-1),1.4),ZSKIN,round=1.3,bias=-0.25)
    s.add(s.capsule((18+lean*2,ay+hand_drop-1),(20+lean*2,ay+hand_drop+1),1.0),ZSKIN,round=1,bias=-0.25)
    # torso (slightly hunched)
    t=s.poly([(7+lean,11+bob),(14+lean,11+bob),(14,21+bob),(7,21+bob)])|s.ellipse(10.5+lean,12.5+bob,4,2.5)
    s.add(t,ZSHIRT,round=2.5,ao=0.18,gain=0.85)
    leg(sw[0],0,0)
    s.add(s.rect(7,19+bob,14,21+bob),ZPANTS,round=1.5)
    hy=6+bob; hx=11.5+lean
    s.add(s.capsule((hx-0.5,hy+4),(hx-1,hy+6),1.6),ZSKIN,round=1)  # neck
    s.add(s.ellipse(hx,hy+0.5,4.8,5.0),ZSKIN,round=3,ao=0.25)
    hair=(s.ellipse(hx-1.8,hy-3.3,3.6,1.6)|s.rect(int(hx)-5,hy-2,int(hx)-5,hy+1)|s.rect(int(hx)-4,hy-2,int(hx)-4,hy-1))
    # wispy gaps
    for gx in (int(hx)-2,int(hx)+1): hair&=~s.rect(gx,hy-1,gx,hy-1)
    hair&=~s.rect(int(hx)+2,hy-1,25,hy+10)
    s.add(hair,ZHAIR,round=1.5,dither=0.3)
    s.add(s.capsule((11+lean,ay+1),(19+lean*2,ay+hand_drop),1.55),ZSKIN,round=1.3)
    s.add(s.capsule((19+lean*2,ay+hand_drop),(21+lean*2,ay+hand_drop+2),1.05),ZSKIN,round=1)
    s.add(s.capsule((10+lean,ay+1),(14+lean,ay+1.5),2.0),ZSHIRT,round=1.4)
    s.render(); s.inner_lines(0.72)
    X=int(hx)
    s.pxs([(X+1,hy),(X+2,hy),(X+4,hy)],'#121713'); s.px(X+2,hy,'#e9d76a'); s.px(X+4,hy,'#8c7d34')
    s.pxs([(X+1,hy-1),(X+2,hy-1),(X+3,hy-1),(X+4,hy-1)],'#3b4f40')
    s.pxs([(X+2,hy+3),(X+3,hy+3),(X+4,hy+3)],'#1d1112'); s.px(X+3,hy+3,'#d9cfb0'); s.px(X+4,hy+4,'#3a1d1f')
    s.pxs([(X-1,hy+1),(X-1,hy+2)],'#3a2a2a'); s.px(X-2,hy+1,'#3a2a2a'); s.px(X,hy+2,'#3a2a2a')
    s.px(X-3,hy-1,'#8a9a7c')  # bald patch
    # torn hem + rips
    for x in (8,10,13): s.px(x,18+bob,'#151b26')
    s.px(9,18+bob,'#4f6853')
    s.pxs([(11,14+bob),(12,15+bob)],'#33443a'); s.px(12,14+bob,'#718f6c')
    s.px(8+lean,13+bob,'#7f9ab0')
    s.px(11,20+bob,'#a7955c'); s.px(12,20+bob,'#6b5e38')
    # patch on knee
    s.px(10+sw[0]//2,25+bob,'#5a6b4a')
    return s.img

BATB=['#120c14','#24172a','#3a2641','#563a5c','#77557a']
BATW=['#1f1220','#38203d','#57325a','#7a4c78','#9d6e96']
def bat(f):
    s=Sprite(28,18)
    cx,cy=14,8
    wing={0:[(cx-1,cy-1),(3,1),(5,4),(2,4),(4,7),(1,7),(cx-2,cy+2)],
          1:[(cx-1,cy-1),(2,5),(4,7),(1,9),(4,10),(2,12),(cx-2,cy+2)],
          2:[(cx-1,cy),(4,11),(6,13),(4,15),(7,15),(8,16),(cx-2,cy+3)]}[f]
    L=s.poly(wing); R=s.poly([(27-x,y) for x,y in wing])
    s.add(L,BATW,round=2.5,bump=0.8,amb=0.25,gain=0.6,dither=0.0,ao=0.25,soft=1.2)
    s.add(R,BATW,round=2.5,bump=0.8,amb=0.25,gain=0.6,dither=0.0,ao=0.25,soft=1.2)
    body=s.ellipse(14,9,3.2,4.2)
    ears=s.poly([(11,6),(11,1),(13,5)])|s.poly([(17,6),(17,1),(15,5)])
    s.add(body|ears,BATB,round=2.2,dither=0.2)
    s.render(); s.inner_lines(0.8)
    # finger bones
    import itertools
    for poly in (wing,[(27-x,y) for x,y in wing]):
        root=poly[0]
        for tip in poly[1:-1:2]:
            n=14
            for k in range(1,n):
                x=round(root[0]+(tip[0]-root[0])*k/n); y=round(root[1]+(tip[1]-root[1])*k/n)
                if s.union[min(17,max(0,y)),min(27,max(0,x))] and k<n-1: s.px(x,y,'#2a1730')
    # face
    s.pxs([(13,8),(15,8)],'#ff5a4a'); s.pxs([(13,7),(15,7)],'#2a1b2c')
    s.px(14,10,'#e8e0d8'); s.px(13,10,'#1a0f1a'); s.px(15,10,'#1a0f1a')
    s.px(12,6,'#8a6a8e'); s.px(16,6,'#5d4562')
    # fur tufts
    s.pxs([(12,12),(14,13),(16,12)],'#2a1b2c')
    return s.img

BIRDB=['#14202e','#1f3a5a','#2f5d8a','#4b86b4','#7fb2d6','#c0def0']
BIRDR=['#3a170e','#6b2a14','#a2441d','#cf6a2c','#ec9a55']
BIRDW=['#161616','#2a2f36','#434c57','#67727e']
def bird(f):
    s=Sprite(22,18)
    if f==0:
        s.add(s.poly([(6,10),(1,14),(2,15),(5,14),(8,12)]),BIRDW,round=1.2)
        s.add(s.ellipse(10,10,4.8,3.6),BIRDB,round=3,ao=0.2)
        s.add(s.ellipse(11.5,11.8,3.2,2.2),BIRDR,round=2)
        s.add(s.ellipse(13.5,6.5,2.9,2.7),BIRDB,round=2)
        s.add(s.poly([(6,9),(11,8),(13,10),(9,12),(4,12)]),BIRDB,round=1.6,bias=-0.15)
        s.render(); s.inner_lines(0.78)
        s.pxs([(16,7),(17,7),(16,8)],'#d8952f'); s.px(17,7,'#f6c860')
        s.px(14,6,'#0b0b0b'); s.px(14,5,'#ffffff'); s.px(15,6,'#c0def0')
        s.pxs([(5,11),(6,11),(5,12)],'#14202e')  # primaries
        s.pxs([(7,10),(9,10)],'#7fb2d6')
        s.pxs([(10,14),(12,14),(10,15),(12,15),(9,15),(13,15)],'#5a4030')
    else:
        up=f==1
        s.add(s.poly([(5,10),(1,10),(1,13),(6,12)]),BIRDW,round=1.2)
        far=[(9,8),(12,2),(14,3),(13,8)] if up else [(9,10),(12,15),(14,14),(12,10)]
        s.add(s.poly(far),BIRDB,round=1.4,bias=-0.3)
        s.add(s.ellipse(10,10,5,2.9),BIRDB,round=2.5,ao=0.2)
        s.add(s.ellipse(11,11.6,3.6,1.6),BIRDR,round=1.5)
        s.add(s.ellipse(15,8,2.7,2.5),BIRDB,round=2)
        w=[(6,9),(7,0),(9,1),(10,0),(11,2),(12,8)] if up else [(6,10),(6,17),(8,16),(9,17),(11,15),(12,11)]
        s.add(s.poly(w),BIRDB,round=1.6)
        s.render(); s.inner_lines(0.78)
        s.pxs([(18,8),(19,8)],'#d8952f'); s.px(16,7,'#0b0b0b'); s.px(16,6,'#ffffff')
        tips=[(7,1),(9,2),(10,1),(8,2)] if up else [(6,16),(8,15),(9,16),(7,16)]
        s.pxs(tips,'#14202e')
    return s.img
