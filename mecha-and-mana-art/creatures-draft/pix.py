import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

def hexc(h):
    h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))

BAYER=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16.0
LIGHT=np.array([-0.55,-0.65,0.52]); LIGHT/=np.linalg.norm(LIGHT)

class Sprite:
    def __init__(s,w,h):
        s.w,s.h=w,h
        s.parts=[]  # (mask, ramp, opts)
    def mask(s):
        return np.zeros((s.h,s.w),bool)
    # primitives returning masks
    def ellipse(s,cx,cy,rx,ry):
        y,x=np.mgrid[0:s.h,0:s.w]
        return ((x+0.5-cx)/rx)**2+((y+0.5-cy)/ry)**2<=1
    def rect(s,x0,y0,x1,y1):
        m=s.mask(); m[max(0,y0):y1+1,max(0,x0):x1+1]=True; return m
    def capsule(s,a,b,r):
        y,x=np.mgrid[0:s.h,0:s.w]; px,py=x+0.5,y+0.5
        ax,ay=a; bx,by=b; dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy or 1e-6
        t=np.clip(((px-ax)*dx+(py-ay)*dy)/L,0,1)
        return (px-ax-t*dx)**2+(py-ay-t*dy)**2<=r*r
    def poly(s,pts):
        im=Image.new('L',(s.w,s.h),0); ImageDraw.Draw(im).polygon(pts,fill=1)
        return np.array(im)>0
    def add(s,m,ramp,**o):
        s.parts.append((m,[hexc(c) for c in ramp],o))
    def render(s,outline=True,ground_shadow=None):
        img=np.zeros((s.h,s.w,4),np.uint8)
        union=np.zeros((s.h,s.w),bool)
        owner=-np.ones((s.h,s.w),int)
        for i,(m,ramp,o) in enumerate(s.parts):
            m=m&~o.get('cut',np.zeros_like(m))
            d=distance_transform_edt(np.pad(m,1))[1:-1,1:-1]
            r=o.get('round',3.0)
            hgt=np.sqrt(np.clip(d/r,0,1))
            hgt=gaussian_filter(hgt,o.get('soft',0.7))
            gy,gx=np.gradient(hgt)
            n=np.dstack([-gx*o.get('bump',2.2),-gy*o.get('bump',2.2),np.ones_like(gx)])
            n/=np.linalg.norm(n,axis=2,keepdims=True)
            lam=np.clip((n@LIGHT),0,1)
            v=o.get('amb',0.12)+o.get('gain',0.78)*lam+o.get('bias',0)
            ys=np.where(m.any(1))[0]
            if len(ys):
                yy=(np.arange(s.h)[:,None]-ys[0])/max(1,ys[-1]-ys[0])
                v=v-o.get('ao',0.18)*np.clip(yy,0,1)
                # bounce rim light at lower-right edge
                rim=(d<=1.0)&(n[...,0]>0.25)&(n[...,1]>0.1)
                v=np.where(rim&m,v+o.get('rim',0.18),v)
            # ambient occlusion where under previously drawn parts' edges handled by contact
            # occlusion by later parts: darken pixels of this part adjacent to union of later? simple: darken near bottom edge
            n_r=len(ramp)
            v=v*n_r + (BAYER[np.arange(s.h)[:,None]%4,np.arange(s.w)[None,:]%4]-0.5)*o.get('dither',0.22)
            idx=np.clip(v.astype(int),0,n_r-1)
            # contact shadow: pixels of this part just below/right of an earlier-drawn other part boundary
            if o.get('contact',True) and union.any():
                prev=union.copy()
                sh=np.zeros_like(prev); sh[1:,:]|=prev[:-1,:]; 
                # pixels in this part that are where earlier parts were NOT, but neighbor-under earlier part -> no
            col=np.array(ramp)[idx]
            img[m,:3]=col[m]; img[m,3]=255
            union|=m; owner[m]=i
        s.union=union; s.owner=owner
        if outline:
            out=img.copy()
            for y in range(s.h):
                for x in range(s.w):
                    if union[y,x]: continue
                    nb=[]
                    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        xx,yy=x+dx,y+dy
                        if 0<=xx<s.w and 0<=yy<s.h and union[yy,xx]: nb.append((owner[yy,xx],dx,dy))
                    if nb:
                        pi,dx,dy=nb[0]
                        ramp=s.parts[pi][1]
                        dark=np.array(ramp[0])*0.55
                        lit_side=(dx==1 or dy==1)  # pixel lies up/left of shape
                        c=np.array(ramp[0])*0.85 if lit_side else dark
                        out[y,x,:3]=np.clip(c,0,255); out[y,x,3]=255
            # internal part borders: darken pixel of front part where it meets back part from below-right
            img=out
        s.img=img
        return img
    def px(s,x,y,c,a=255):
        if 0<=x<s.w and 0<=y<s.h:
            c=hexc(c); s.img[y,x,:3]=c; s.img[y,x,3]=a
    def pxs(s,pts,c):
        for x,y in pts: s.px(x,y,c)
    def inner_lines(s,depth=0.72):
        # darken boundary pixels between parts where the front part (higher index) sits over back
        img=s.img; o=s.owner
        res=img.copy()
        for y in range(s.h):
            for x in range(s.w):
                i=o[y,x]
                if i<0: continue
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    xx,yy=x+dx,y+dy
                    if 0<=xx<s.w and 0<=yy<s.h and o[yy,xx]>=0 and o[yy,xx]>i and not s.parts[i][2].get('noline'):
                        res[y,x,:3]=(img[y,x,:3]*depth).astype(np.uint8); break
        s.img=res

def to_pil(a): return Image.fromarray(a,'RGBA')
