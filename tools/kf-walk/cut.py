from split import *
from collections import defaultdict
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import mapbox_earcut as ear,cv2
names={0:'Cabin',1:'Pelvis'}
for j,s in [(0,'L'),(10,'R')]:
 for k,part in [(2,'Thigh'),(3,'Shin'),(4,'Foot'),(6,'UpperArm'),(7,'Forearm')]:
  names[k+j]=part+'_'+s
meshdir=base/'solids'
meshdir.mkdir(exist_ok=True)
P,F,uv=load()
wn=weld(P)
G=wn[F]
graph=coo_matrix((np.ones(F.size,'B'),(G.ravel(),G[:,[1,2,0]].ravel())),shape=(wn.max()+1,)*2).tocsr()
nc,cid=connected_components(graph,directed=False)
cc=cid[G[:,0]]
# Keep the radio antenna and eliminate tiny isolated reconstruction flakes.
keep=(cc==np.bincount(cc).argmax()) | ((P[F[:,0],2]>7.41)&(P[F[:,0],0]>.60))
F=F[keep];del graph,G,cc,cid
W=classify(P)
sel=W[F]
cross=(sel.max(1)!=sel.min(1))
V=np.concatenate([P,uv,np.load(base/'N.npy')],1)
def cutrings(edges,axis,points):
 # Chain the cut segments from the original oriented, welded manifold.
 nexts={}
 for a,b in edges:
  assert a not in nexts,(a,nexts[a],b)
  nexts[a]=b
 rings=[]
 while nexts:
  start=next(iter(nexts))
  r=[start];v=nexts.pop(start)
  while v!=start:
   r.append(v);v=nexts.pop(v)
  rings.append(r)
 # Group holes with the smallest enclosing contour.
 idx=[i for i in [0,1,2] if i!=axis]
 R=[np.asarray([points[j] for j in r],np.float64)[:,idx] for r in rings]
 C=[v.astype('f') for v in R]
 A=np.array([abs(cv2.contourArea(v)) for v in C])
 parent=[]
 for i,p in enumerate(R):
  inside=[j for j in range(len(R)) if A[j]>A[i] and cv2.pointPolygonTest(C[j],tuple(p[0]),False)>0]
  parent.append(min(inside,key=lambda j:A[j]) if inside else -1)
 def depth(i):return 0 if parent[i]<0 else 1+depth(parent[i])
 caps=[]
 for i,r in enumerate(rings):
  if depth(i)%2:continue
  ids=[i]+[j for j in range(len(rings)) if parent[j]==i]
  flat=np.concatenate([np.array(rings[j]) for j in ids])
  pts=np.ascontiguousarray(np.concatenate([R[j] for j in ids]))
  ends=np.cumsum([len(R[j]) for j in ids]).astype('uint32')
  tri=flat[ear.triangulate_float64(pts,ends).reshape(-1,3)]
  # Cap winds opposite to the shell boundary.
  if len(tri) and cv2.contourArea(C[i],oriented=True)>0:tri=tri[:,::-1]
  if len(tri)!=len(flat)+2*(len(ids)-1)-2:print('CAP TALLY',i,len(tri),len(flat))
  caps.extend(tri.tolist())
 return caps
def cut(k):
 key=names[k]
 regular=F[(~cross)&(sel[:,0]==k)]
 face=F[cross&(sel==k).any(1)]
 add=[];addfaces=[];rim={};edgeMap={};pointMap={}
 def intersection(i,j):
  label=tuple(sorted([W[i],W[j]]))
  axis,value={(0,1):(2,4.625),(0,6):(0,1.8927),(0,16):(0,-1.8927),(1,2):(0,.7097),(1,12):(0,-.7097),(2,3):(2,3.1414),(12,13):(2,3.1414),(3,4):(2,1.0043),(13,14):(2,1.0043),(6,7):(2,4.7173),(16,17):(2,4.7173)}[label]
  if label not in rim:rim[label]=(axis,[])
  a,b=sorted([i,j])
  e=(a,b)
  if e in edgeMap:return edgeMap[e],label
  t=(value-float(P[a,axis]))/(float(P[b,axis])-float(P[a,axis]))
  assert 0<t<1,(key,t,label,P[i],P[j])
  v=(V[a].astype('d')*(1-t)+V[b]*t).astype('f')
  v[:3]=(P[a].astype('d')*(1-t)+P[b].astype('d')*t).astype('f')
  q=tuple(sorted([wn[i],wn[j]]))
  at=len(add)+len(P)
  if q in pointMap:v[:3]=add[pointMap[q]-len(P)][:3]
  else:pointMap[q]=at
  add.append(v);edgeMap[e]=at
  return at,label
 for ixx in face:
  poly=[];seam=None
  for i,j in zip(ixx,ixx[[1,2,0]]):
   if W[i]==k:poly.append(i)
   if (W[i]==k)!=(W[j]==k):
    u,label=intersection(i,j);poly.append(u)
    h=pointMap[tuple(sorted([wn[i],wn[j]]))]
    if W[i]==k:start=h
    else:end=h
  rim[label][1].append((start,end))
  for j in range(2,len(poly)):addfaces.append((poly[0],poly[j-1],poly[j]))
 capfaces=[]
 points={i+len(P):v[:3] for i,v in enumerate(add)}
 for pair,(ax,es) in rim.items():
  capfaces.extend(cutrings(es,ax,points))
 # Compact individual arrays, preserve vertex splits for UV seams.
 allfaces=np.concatenate([regular,np.asarray(addfaces),np.asarray(capfaces)]).astype('i')
 IDs,local=np.unique(allfaces,return_inverse=True);local=local.reshape(-1,3).astype('i')
 num=(IDs<len(P)).sum()
 D=np.concatenate([V[IDs[:num]],np.array(add)[IDs[num:]-len(P)]])
 D[:,5:]/=np.maximum(1.e-12,np.linalg.norm(D[:,5:],axis=1,keepdims=True))
 np.savez(meshdir/(key+'.npz'),V=D,F=local,cap=len(capfaces))
 print(key,len(D),len(local),len(capfaces))
for k in names:cut(k)
