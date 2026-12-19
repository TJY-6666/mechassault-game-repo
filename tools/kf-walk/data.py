from pathlib import Path
import numpy as np,struct,json,sys,time
base=Path(__file__).parent
root=base.parents[1]/'art/KitFox'
out=root/'Walk'
src=root/'Hi3D/KitFox-Hi3D.glb'
def glbread(src):
 f=src.open('rb')
 d=json.loads(f.read(struct.unpack('<4sIIII',f.read(20))[3]))
 f.read(8);b=f.read();f.close()
 def buf(i):
  a=d['bufferViews'][i];return memoryview(b)[a.get('byteOffset',0):a.get('byteOffset',0)+a['byteLength']]
 return d,buf
def load():
 d,buf=glbread(src)
 F=np.frombuffer(buf(0),'u4').reshape(-1,3)
 V=np.frombuffer(buf(1),'f4').reshape(-1,3)
 P=V[:,[0,2,1]].copy(); P[:,1]*=-1;P[:,2]+=.500067234;P*=8
 uv=np.frombuffer(buf(4),'f4').reshape(-1,2).copy()
 return P,F,uv
def normals(P,F,idx=None):
 T=P[F]
 N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
 del T
 I=F if idx is None else idx[F]
 R=np.stack([sum(np.bincount(I[:,j],weights=N[:,k],minlength=len(P)) for j in range(3)) for k in range(3)],axis=1).astype('f')
 if idx is not None:R=R[idx]
 R/=np.maximum(1e-14,np.linalg.norm(R,axis=1,keepdims=True))
 return R
def weld(P):
 cache=base/'weld.npy'
 if not cache.exists():
  inds=np.unique(P.view('V12').ravel(),return_inverse=True)[1].astype('i').ravel()
  np.save(cache,inds)
 return np.load(cache)
if __name__=='__main__':
 P,F,uv=load()
 I=weld(P)
 G=I[F]
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 adj=coo_matrix((np.ones(F.size,'B'),(G.ravel(),G[:,[1,2,0]].ravel())),shape=(I.max()+1,)*2).tocsr()
 print('vertices',len(P),I.max()+1,'faces',len(F),'boundary',np.sum((adj-adj.T).data!=0))
 n,type=connected_components(adj,directed=False)
 sizes=np.bincount(type)
 print('connected components',n)
 for c in sizes.argsort()[::-1][:18]:
  R=P[type[I]==c];print(c,sizes[c],np.round(R.min(axis=0),3),np.round(R.max(axis=0),3))
 print('orphan',len(P)-len(np.unique(F)))
 np.save(base/'N.npy',normals(P,F,I))
