"""Spatial two-link solution, world-ground contacts with heel and toe roll."""
import numpy as np, math
from scipy.interpolate import CubicSpline
from data import *
from math import pi,cos,sin,asin,acos,atan2,hypot
vec=lambda *v:np.array(v,dtype='d')
def rx(a):
 c,s=cos(a),sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a):
 c,s=cos(a),sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a):
 c,s=cos(a),sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def unit(a):return a/np.linalg.norm(a)
def basis(d):
 z=unit(d);y=unit(np.cross(z,[1,0,0]));x=np.cross(y,z)
 return np.column_stack([x,y,z])
def affine(a=(0,0,0),rot=np.eye(3),pivot=(0,0,0)):
 m=np.eye(4);m[:3,:3]=rot;m[:3,3]=np.array(a)-rot@pivot;return m
def move(m,p):return m[:3,:3]@p+m[:3,3]
def cycle(points):
 x,y=zip(*points)
 c=CubicSpline(x,y,bc_type='periodic')
 return lambda u:float(c(u%1))
def step(q):
 q=max(0,min(1,q));return q*q*q*(10+q*(-15+6*q))
def transit(q):
 q=max(0,min(1,q));return q*q*(3-2*q)
def ease(t,a,b):return transit((t-a)/(b-a))
def grade(t,a,b):return step((t-a)/(b-a))
FPS=30
PERIOD=60
DIST=4.26
zspring=cycle([(0,.008),(.055,-.082),(.123,-.17),(.18,-.149),(.265,-.086),(.38,-.03),(.565,.076),(.717,.121),(.866,.086),(.967,.047),(1,.008)])
drag=cycle([(0,.004),(.105,-.056),(.18,-.047),(.331,-.006),(.63,.045),(.866,.035),(1,.004)])
shock=cycle([(0,.0),(.073,.009),(.168,.034),(.295,.019),(.41,-.002),(.68,-.013),(.915,-.01),(1,0)])
heads={'Travel':vec(0,0,0),'Pelvis':vec(0,.516,4.04),'Cabin':vec(0,.34,4.622)}
tails={'Travel':vec(0,-1,0),'Pelvis':heads['Cabin'],'Cabin':vec(0,.34,6.612)}
parents={'Travel':None,'Pelvis':'Travel','Cabin':'Pelvis'}
feet={}
for s,side in [(1,'L'),(-1,'R')]:
 H=vec(s*1.14,.519,4.041)
 K=vec(s*1.26,1.363,2.871)
 A=vec(s*1.43,.019,.81)
 S=vec(s*2.205,.641,5.60)
 E=vec(s*2.237,.294,4.716)
 D=vec(s*2.24,-.931,4.015)
 T=vec(s*1.606,.777,3.573)
 B=vec(s*1.704,.883,2.353)
 for bone,start,end,par in [('Thigh',H,K,'Pelvis'),('Shin',K,A,'Thigh_'+side),('Foot',A,A+vec(0,-1.179,-.481),'Shin_'+side),('UpperArm',S,E,'Cabin'),('Forearm',E,D,'UpperArm_'+side),('Ram',T,T+(B-T)*.42,'Thigh_'+side),('Slide',B,B+(T-B)*.47,'Shin_'+side)]:
  key=bone+'_'+side;heads[key]=start;tails[key]=end;parents[key]=par
 pts=np.load(base/'solids'/('Foot_'+side+'.npz'))['V'][:,:3].astype('d')
 from scipy.spatial import ConvexHull
 feet[side]=pts[ConvexHull(pts[:,1:]).vertices]
def stride(t):
 # Curve parameter t is measured in cycles (two seconds), zero is left heel strike.
 phase=t%1;beat=(2*t)%1;omega=2*pi*phase
 travel=vec(0,-t*DIST,0)
 W={'Travel':affine(travel)}
 bx=.388*sin(omega-.286)-.043*sin(3*omega-.126)
 offset=vec(bx,-.041+drag(beat),zspring(beat)-.023)
 P=parents
 torso=np.array([-.007+shock(beat),.031*sin(omega+.37),-.063*cos(omega-.23)])
 pelvic=rz(torso[2])@ry(torso[1])@rx(torso[0])
 W['Pelvis']=affine(heads['Pelvis']+travel+offset,pelvic,heads['Pelvis'])
 cab=rz(.078*cos(omega-.35))@ry(-.038*sin(omega-.586))@rx(-.023-1.14*shock((beat-.036)%1))
 W['Cabin']=affine(move(W['Pelvis'],heads['Cabin']),cab,heads['Cabin'])
 aux={}
 for s,side in [(1,'L'),(-1,'R')]:
  def tag(x):return x+'_'+side
  p=(phase+(s==-1)*.5)%1
  H,K,A,S,E,T,B=[heads[tag(x)] for x in ['Thigh','Shin','Foot','UpperArm','Forearm','Ram','Slide']]
  h=move(W['Pelvis'],H)
  # lock a shoe at a ground station, then roll off and transfer to the next station
  take=.595
  sweep=grade(p,.595,.998)*.67+ease(p,.595,.982)*.33
  angle=math.radians(-4.9*(1-ease(p,0,.062))+10.7*ease(p,.485,.622)+4.8*ease(p,.622,.714)-22*grade(p,.695,.907)+1.6*ease(p,.907,1.0))
  shoe=rx(angle)
  heel=vec(A[0],1.162,0)
  toe=vec(A[0],-1.521,0)
  contact=heel if angle<0 else toe
  roll=(shoe-np.eye(3))@(A-contact)
  # quiet heel strike after travel, fastest motion through the middle of the swing
  lift=(.385*ease(p,take,.731)+.105*grade(p,.679,.799))*(1-grade(p,.788,1.001))
  lateral=.083*s*grade(p,.595,.748)*(1-grade(p,.8,1))
  rise=-(feet[side]@shoe[2]).min()
  shift=vec(lateral,DIST*(p-.267-sweep)+roll[1],lift+rise)
  a=shoe@A+travel+shift
  W[tag('Foot')]=affine(a,shoe,A)
  yaw=-.017*cos(omega-.1)
  dx,dy,dz=rz(-yaw)@(a-h)
  tilt=asin((A[0]-H[0])/hypot(dx,dz))-atan2(dx,-dz)
  plane=rz(yaw)@ry(tilt)
  vec2=plane.T@(a-h)
  r=np.linalg.norm(vec2[1:]);l1=np.linalg.norm((K-H)[1:]);l2=np.linalg.norm((A-K)[1:])
  assert abs(l1-l2)<r<l1+l2,(p,r,l1+l2)
  def angleX(v):return atan2(v[1],-v[2])
  flexion=angleX(vec2)+acos((l1*l1+r*r-l2*l2)/(2*l1*r))
  thigh=plane@rx(flexion-angleX(K-H))
  k=h+thigh@(K-H)
  shin=plane@rx(angleX(plane.T@(a-k))-angleX(A-K))
  assert np.linalg.norm(k+shin@(A-K)-a)<1e-5
  W[tag('Thigh')]=affine(h,thigh,H);W[tag('Shin')]=affine(k,shin,K)
  b0=move(W[tag('Thigh')],T);b1=move(W[tag('Shin')],B)
  link=basis(b1-b0)@basis(B-T).T
  W[tag('Ram')]=affine(b0,link,T)
  W[tag('Slide')]=affine(b1,link,B)
  # Counter-swing with a delayed wrist stabiliser, no rubber deformation.
  lever=.244*s*cos(omega-.225)-.008+.016*sin(2*omega)
  upper=cab@rx(lever)@ry(-s*(.077+.022*sin(omega*s)))
  fore=rz(.05*cos(omega-.39))@ry(.031*s)@rx(.053*s*cos(omega-.603)+.027+shock((beat-.11)%1)*1.21)
  W[tag('UpperArm')]=affine(move(W['Cabin'],S),upper,S)
  W[tag('Forearm')]=affine(move(W[tag('UpperArm')],E),fore,E)
  aux[side]=[*h,*k,*a,np.linalg.norm(b1-b0),lift+rise,angle,r]
 return W,aux
if __name__=='__main__':
 rows=[]
 for j in range(61):
  pose,aux=stride(j/PERIOD)
  rows.append(aux['L'])
  if j%4==0:
   row=np.array(rows[-1]); row[1:9:3]+=j/PERIOD*DIST
   print(j,'H, K, A, ram, lift, ang, r',np.round(row,2))
 print('range',np.min(rows,0).round(3),np.max(rows,0).round(3))
 info=dict(names=list(heads),parents=parents,heads={k:list(v) for k,v in heads.items()},tails={k:list(v) for k,v in tails.items()},distance=DIST)
 (base/'bones.json').write_text(json.dumps(info))
 np.save(base/'poses.npy',np.array([[pose[k] for k in heads] for t in range(61) for pose in [stride(t/60)[0]]]))
