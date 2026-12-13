"""Elliptical gymnasium, with independently modelled shell, ribs, curtain wall, and entrance."""
from geometry import *
import math

def make(s,p):
    # Local X points along the building's short axis, Y towards the playing field.
    A=p['width']*.5;B=p['depth']*.5;H=p['height']/24
    count=96
    def node(t,k,z):return (A*k*sin(t),-B*k*cos(t),z*H)
    def strip(levels,material,n=count):
        for (k1,z1),(k2,z2) in zip(levels,levels[1:]):
            for j in range(n):
                t=j*math.tau/n;u=(j+1)*math.tau/n
                s.mesh([node(t,k1,z1),node(u,k1,z1),node(u,k2,z2),node(t,k2,z2)],[(0,1,2,3)],material)
    def disk(k,z,m):
        s.mesh([node(t*math.tau/count,k,z) for t in range(count)],[tuple(range(count))],m)
    strip([(.85,0),(.85,5.25)],'tlbrick')
    for z in [.38,3.91,5.08]:strip([(.854,z),(.854,z+.18)],'sill')
    strip([(.85,5.25),(.834,5.42),(.834,14.2)],'glass2')
    for z in np.linspace(5.38,14.16,7):
        strip([(.838,z-.038),(.838,z+.038)],'metal')
    for i in range(count):
        t=i*math.tau/count
        s.beam(node(t,.837,5.27),node(t,.837,14.21),.097 if i%6==0 else .053,'steel',5)
        if i%3==2 and min(i,count-i)>5:
            x,y,_=node(t,.85,2.2)
            a=math.atan2(B*sin(t),A*cos(t))
            s.box((x,y,2.12*H),(2.05,.26,2.86*H),'sill',a)
            s.box((x+.15*sin(a),y-.15*cos(a),2.12*H),(1.78,.12,2.53*H),'glass',a)
            s.box((x+.214*sin(a),y-.214*cos(a),2.12*H),(.06,.12,2.53*H),'steel',a)
    strip([(.834,14.2),(.902,14.7),(.902,16.3),(.956,16.5),(1.04,17.6),(1.04,18.46)],'tlaluminium')
    strip([(1.041,17.55),(1.041,17.77)],'metal')
    for i in range(count):
        t=i*math.tau/count
        s.beam(node(t,1.041,17.73),node(t,1.041,18.47),.034,'steel',4)
        if i%2==0:s.beam(node(t,.856,15.2),node(t,1.036,17.52),.086,'sill',5)
    disk(1.04,18.46,'tlaluminium')
    strip([(1.04,18.46),(.96,18.97),(.84,19.65),(.72,20.1),(.55,20.5),(.40,20.68)],'tlaluminium')
    disk(.40,20.68,'tlaluminium')
    # Curved raised roof monitor and glazing between the two roof surfaces.
    def top(t,offset):
        return (A*.41*sin(t),B*.84*cos(t),H*(20.6+offset-1.28*cos(t)**2))
    for i in range(72):
        t=i*math.tau/72;u=(i+1)*math.tau/72
        s.mesh([top(t,-.75),top(t,2.1),top(u,2.1),top(u,-.75)],[(0,1,2,3)],'glass2')
        s.beam(top(t,-.46),top(t,2.15),.078,'sill',5)
        s.mesh([top(t,2.1),(0,0,24*H),top(u,2.1)],[(0,1,2)],'tlaluminium')
        s.beam(top(t,2.11),top(u,2.11),.083,'metal',5)
    # Outboard buttresses taper towards the curved eaves.
    for side in (-1,1):
        for k in [-1,1]:
            foot=(side*A*1.019,k*B*.61,.11)
            peak=(side*A*.884,k*B*.43,17.83*H)
            s.beam(foot,peak,1.28,'sill',4,.79)
            s.beam((side*A*1.031,k*B*.63,.14),peak,.152,'metal',6)
            s.box((foot[0],foot[1],.25),(2.6,2.85,.5),'concrete')
    # Broad stone stairs and handrails to the west entrance.
    back=-B*.852
    for i in range(27):
        s.box((0,back-9.23+i*.317,(i+1)*.092*H),(10.24,.32,.184*(i+1)*H),'stone')
    s.box((0,back+.51,2.488*H),(10.27,2.72,4.98*H),'tlbrick')
    for side in (-1,1):
        for k in range(7):
            y=back-9.26+k*1.373; z=(.22+k*.796)*H
            s.cylinder((5*side,y,z+.37),.053,1.22,'steel',6)
        s.beam((5*side,back-9.26,1.03+.22*H),(5*side,back-1.022,1.03+5*H),.085,'steel',6)
        s.box((5.13*side,back,6.7*H),(.65,1.96,3.62*H),'sill')
    s.box((0,back+.28,6.8*H),(10.24,.42,3.62*H),'dark')
    for j in range(-3,4):
        s.box((j*1.29,back-.02,6.56*H),(1.2,.22,3.09*H),'glass2')
        s.box((j*1.29+.41,back-.186,6.41*H),(.066,.13,.86*H),'metal')
    s.box((0,back-.21,8.67*H),(12.4,3.24,.69*H),'sill')

