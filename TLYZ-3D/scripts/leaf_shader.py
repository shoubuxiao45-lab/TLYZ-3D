"""Tileable broadleaf sprigs, baked as alpha-tested base colour for glTF."""
import math
import random

import numpy as np
from PIL import Image


def generate(root):
    n=1024
    rng=random.Random(7442)
    atlas=np.empty((n,n,4),dtype=np.uint8)
    atlas[:]=[215,227,207,0]

    def blade(x,y,theta,length,width,shade,stem=False):
        c=math.cos(theta);s=math.sin(theta)
        dx,dy=length*c,length*s
        reach=width*1.42+2
        left=math.floor(min(x,x+dx)-reach);right=math.ceil(max(x,x+dx)+reach)
        top=math.floor(min(y,y+dy)-reach);bottom=math.ceil(max(y,y+dy)+reach)
        yy,xx=np.mgrid[top:bottom,left:right]
        u=((xx-x)*c+(yy-y)*s)/length
        v=((yy-y)*c-(xx-x)*s)/width
        bow=rng.uniform(-.39,.39)
        profile=4*u*(1-u)
        v=v-bow*profile
        edge=(1-u*.68) if stem else profile*(1.18-.37*u+.03*np.sin(39*u))
        m=(u>=0)&(u<1)&(np.abs(v)<=edge)
        d=u[m];side=v[m]
        if stem:
            intensity=shade*(.93+.16*d)
        else:
            veins=np.abs(np.sin((d-.18*np.abs(side))*19.5))
            intensity=shade*(.94+.085*np.sign(side)+.097*d+
                            .13*(np.abs(side)<.092)+.066*(veins<.17)-.056*side**2)
        i,j=yy[m]%n,xx[m]%n
        for k,f in enumerate((1.02,.95,.78) if stem else (.97,1.,.87)):
            atlas[i,j,k]=np.clip(intensity*f,1,255).astype(np.uint8)
        atlas[i,j,3]=255

    # UV period 3 m. A mature leaf is typically 9–16 cm long in this texture.
    # Distributing branches over two depths breaks up repeats without leaving
    # large empty regions in the far mip levels.
    for i in range(137):
        x=rng.random()*n;y=rng.random()*n
        t=rng.random()*math.tau
        length=rng.uniform(85,152)
        blade(x,y,t,length,2.63,145,True)
        tone=rng.uniform(190,238) if i<72 else rng.uniform(209,247)
        for j in range(10):
            a=j/10
            theta=t+(-1)**j*(1.12-.56*a)+rng.uniform(-.33,.33)
            w=rng.uniform(7.1,13.6)
            blade(x+math.cos(t)*length*a,y+math.sin(t)*length*a,
                  theta,rng.uniform(30,53),w,tone*rng.uniform(.91,1.09))
        blade(x+math.cos(t)*length,y+math.sin(t)*length,t,43,10,tone)
    Image.fromarray(atlas).save(root/'twigs.png')

