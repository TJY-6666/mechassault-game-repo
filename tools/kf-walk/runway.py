import numpy as np,math
def build():
 rng=np.random.default_rng(7031)
 r=rng.uniform
 pts=[]
 def tri(a,b,c,color):
  n=np.cross(b-a,c-a);n/=np.linalg.norm(n)+1e-9
  for p in (a,b,c):pts.append([*p,*n,*color])
 def block(x,y,z,w,d,h,c,offset=(0,0),ratio=1.,angle=0.):
  cs=math.cos(angle);sn=math.sin(angle)
  vs=[]
  for i in range(8):
   u,v=[(-1,-1),(1,-1),(1,1),(-1,1)][i%4]
   f=1 if i<4 else ratio
   xx=u*w*f*.5;yy=v*d*f*.5
   vs.append(np.array([x+cs*xx-sn*yy+(offset[0] if i>3 else 0),y+sn*xx+cs*yy+(offset[1] if i>3 else 0),z if i<4 else z+h]))
  for i,j,k,l in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
   tri(vs[i],vs[j],vs[k],c);tri(vs[i],vs[k],vs[l],c)
 for s in [-1,1]:
  for y in np.arange(-59,34,4.13):
   if r()<.3:continue
   x=13.1*s
   c=np.array([.224,.203,.187])*r(.62,1.13)
   block(x,y,0,.899,4.05,.305,c,ratio=.96)
   block(x,y,.29,.82,4.02,.88,c,ratio=.78)
   if r()<.67:
    block(x,y,1.17,.613,3.12,.051,(.36,.243,.116))
   for u in [-1,1]:
    block(x-.37*s,y+u*1.011,.733,.053,.254,.255,(.39,.191,.042))
  for j in range(19):
   y=r(-74,53)
   x=s*r(24,53)
   h=r(1.35,5.3);w=r(3,8);d=r(3,8)
   co=np.array([.144,.119,.099])*r(.5,1.2)
   block(x,y,-.22,w,d,h,co)
   block(x,y,h-.25,w+.13,d+.14,.196,co*1.61)
   for i in range(3):
    block(x,y+r(-d*.36,d*.36),h-.325,w*.37,d*.143,r(.28,1.38),co*.698)
   if j%3==0:
    for jx in range(2):block(x+s*jx*1.8,y-.664,h-.51,.883,.846,r(3.8,6.7),co*1.25,ratio=.72)
  for y in [-61,-36,-10,13,40]:
   x=s*r(20.9,32.71)
   grey=np.array([.072,.066,.06]);h=r(6.28,10.3)
   for j in [-1,1]:
    block(x,y+j*.84,0,.174,.19,h,grey,(0,-j*.523))
   for k in range(5):
    z=k*h*.17
    block(x,y,z,.089,.112,h*.17,grey,(0,.05))
    for j in [-1,1]:
     b=.84-.089*k
     block(x,y+j*b,z,.079,.092,h*.17,grey,(0,j*(-2*b+.089)))
   for t in range(2):
    block(x,y,h-.49-t*.97,.24,2.73+t*.97,.159,grey)

 for j in range(540):
  cx=r(4.65,18.8)*rng.choice([-1,1]);cy=r(-40,20)
  scale=(.027+.37*r()**2.3)*(.54+abs(cx*.045))
  if j%13==3:scale*=2.23
  for a in range(rng.integers(2,6)):
   x=cx+r(-1.7,1.7)*scale;y=cy+r(-1.7,1.7)*scale
   sc=scale*(1 if a==0 else r(.18,.6))
   color=np.array([.172,.148,.125])*r(.43,1.52)
   count=rng.integers(5,8);off=r(0,6.28);tops=[];bots=[]
   ht=sc*r(.25,.72);wi=sc*r(.33,.73);le=sc*r(.42,.77)
   dx=r(-.13,.13);dy=r(-.13,.13)
   for n in range(count):
    angle=off+(n+r(-.24,.24))*6.283/count
    xx=wi*math.cos(angle)*r(.71,1.22);yy=le*math.sin(angle)*r(.72,1.19)
    bots.append(np.array([x+xx,y+yy,-.016]))
    tops.append(np.array([x+xx*r(.4,.87)+sc*dx,y+yy*r(.4,.8)+sc*dy,ht*r(.32,.84)]))
   crown=np.array([x+dx*sc*.6,y+dy*sc*.6,ht])
   for n in range(count):
    tri(bots[n-1],bots[n],tops[n-1],color*.75)
    tri(tops[n-1],bots[n],tops[n],color)
    tri(tops[n-1],tops[n],crown,color*r(.89,1.11))
 return np.array(pts,'f')
