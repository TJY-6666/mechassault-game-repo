from data import *
from math import sin,cos,pi
from collections import defaultdict
joints=json.loads((base/'bones.json').read_text())
names=joints['names']
anchors={k:np.array(v) for k,v in joints['heads'].items()}
materials=[('Iron • section','#29282a',.77,.48),('Case • oxide','#453e35',.77,.402),('Steel • burnished','#a4a3a0',.87,.25),('Ochre • chipped','#a55a23',.59,.37),('Seal • grease','#18191a',.32,.5),('Pins • copper','#a87237',.79,.28)]
def solid():
 parts=defaultdict(list)
 def cylinder(k,c,axis,t0,t1,r,mat=0,n=28,b=.009):
  axis=axis/np.linalg.norm(axis)
  u=np.cross([0,1,0] if abs(axis[0])>.6 else [1,0,0],axis)
  u/=np.linalg.norm(u);v=np.cross(axis,u)
  c=np.array(c)
  b=min(b,r*.21,(t1-t0)*.35)
  outline=[(t0,r-b),(t0+b,r),(t1-b,r),(t1,r-b)]
  vs=[];ns=[];fs=[]
  for j in range(3):
   ta,ra=outline[j]
   tb,rb=outline[j+1]
   a=len(vs)
   for i in range(n):
    t=2*pi*i/n
    d=u*cos(t)+v*sin(t)
    norm=d*(tb-ta)-axis*(rb-ra)
    norm/=np.linalg.norm(norm)
    vs.extend([c+axis*ta+d*ra,c+axis*tb+d*rb]);ns.extend([norm,norm])
    h=a+2*i;g=a+2*((i+1)%n)
    fs.extend([(h,g,g+1),(h,g+1,h+1)])
  for e,sign in [(0,-1),(-1,1)]:
   t,r=outline[e];a=len(vs)
   for i in range(n):
    w=sign*2*pi*i/n
    vs.append(c+axis*t+(u*cos(w)+v*sin(w))*r)
    ns.append(axis*sign)
   fs.extend([(a,a+i,a+i+1) for i in range(1,n-1)])
  V=np.hstack((vs,np.zeros((len(vs),2)),ns)).astype('f')
  parts[k].append((mat,V,np.array(fs,'i')))
 def axle(k,p,width,rad,mat):
  s=1 if p[0]>0 else -1
  axis=np.array([s,0.,0.])
  cylinder(k,p,axis,-width,width,rad,mat,40,.024)
 for t,s in [('L',1),('R',-1)]:
  leg='Thigh_'+t;shin='Shin_'+t;shoe='Foot_'+t;arm='UpperArm_'+t
  ram='Ram_'+t;shaft='Slide_'+t
  a,b=anchors[ram],anchors[shaft];d=b-a
  for x,y,r,m in [(-.056,.122,.109,0),(.082,.63,.092,1),(.126,.168,.099,2),(.192,.219,.098,5),(.494,.542,.099,4),(.54,.602,.103,3),(.607,.687,.102,2),(.672,.717,.08,4)]:
   cylinder(ram,a,d,x,y,r,m)
  for x,y,r,m in [(-.06,.105,.092,0),(.077,.159,.076,1),(.123,.746,.052,2),(.151,.195,.066,5)]:cylinder(shaft,b,-d,x,y,r,m)
  axis=np.array([s,0,0])
  for p,k in [(a,leg),(b,shin)]:
   cylinder(k,p,axis,-.294,.116,.12,0,24)
   cylinder(k,p,axis,.083,.136,.109,1,28)
   cylinder(k,p,axis,.129,.147,.075,2,16)
   cylinder(k,p,axis,.14,.156,.045,4,6,.004)
  # Hidden rotational seats close the moving cut and maintain nested overlap.
  cylinder(leg,anchors[leg],axis,-.546,.168,.278,0,32,.018)
  c=anchors[shin]
  axle(shin,c,.393,.31,0)
  axle(shin,c,.312,.338,1)
  for j in [1,-1]:
   cylinder(leg,c,axis*j,.209,.267,.349,0,32)
   cylinder(leg,c,axis*j,.267,.291,.332,5,32)
   cylinder(shin,c,axis*j,.325,.375,.325,0,32)
   cylinder(shin,c,axis*j,.368,.404,.268,1,32)
   cylinder(shin,c,axis*j,.401,.425,.171,0,28)
   cylinder(shin,c,axis*j,.421,.442,.131,2,18)
   cylinder(shin,c,axis*j,.438,.464,.088,1,8)
  q=anchors[shoe]
  axle(shin,q,.295,.239,0)
  axle(shoe,q,.342,.206,1)
  cylinder(shin,q,(0,0,1),-.031,.323,.192,0)
  for j in [-1,1]:
   cylinder(shoe,q,axis*j,.32,.363,.177,0)
   cylinder(shoe,q,axis*j,.362,.387,.124,3)
   cylinder(shoe,q,axis*j,.379,.407,.083,1,10)
  e=anchors['Forearm_'+t]
  axle(arm,e,.207,.162,0)
  cylinder(arm,e+np.array([0,.03,0]),(0,0,1),-.143,.124,.178,1)
  cylinder(arm,anchors[arm],axis,-.402,.118,.228,0,32,.013)
 cylinder('Pelvis',anchors['Cabin'],(0,0,1),-.177,.143,.423,0,48)
 cylinder('Pelvis',anchors['Cabin'],(0,0,1),-.027,.027,.498,1,48)
 # join cable at aerial foot
 cylinder('Cabin',(.69,1.155,7.333),(0,0,1),-.49,.169,.03,0,12)
 return parts
def surfaces():
 for f in sorted((base/'solids').glob('*.npz')):
  d=np.load(f);V=d['V'];F=d['F'];nc=int(d['cap'])
  yield f.stem,-1,V,F[:-nc]
  M=F[-nc:]
  # keep a separate normal across each closing plate
  vp=V[M].reshape(-1,8)
  norm=np.cross(vp[1::3,:3]-vp[0::3,:3],vp[2::3,:3]-vp[0::3,:3])
  norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-15)
  vp[:,5:]=np.repeat(norm,3,axis=0)
  yield f.stem,0,vp,np.arange(len(vp),dtype='i').reshape(-1,3)
 for k,p in solid().items():
  for mat in sorted(set(x[0] for x in p)):
   V=[];F=[];start=0
   for m,v,f in p:
    if m==mat:
     V.append(v);F.append(f+start);start+=len(v)
   yield k,mat,np.concatenate(V),np.concatenate(F)
if __name__=='__main__':
 for name,p in solid().items(): print(name,len(p))
