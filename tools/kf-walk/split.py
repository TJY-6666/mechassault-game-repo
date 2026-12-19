from data import *
def classify(P):
 x,y,z=P.T
 a=np.abs(x)
 hand=(a>np.interp(z,[3.3,3.48,4.60,4.69],[3.,1.69,1.69,1.8927]))
 up=(z>np.interp(a,[.492,.551,.929,.959],[4.625,4.663,4.665,4.693]))
 waist=(a<.7097)&(z>3.493)
 ankle=(z<1.0043)
 rod=z>3.1414
 I=np.select([hand&(z>4.7173),hand,up,waist,ankle,rod],[6,7,0,1,4,2],default=3)
 return (I+((x<0)&(I>1))*10).astype(np.int32)
def classify0():
 P,F,uv=load()
 lab=classify(P)
 T=lab[F]
 L=np.where(T[:,0]==T[:,1],T[:,0],T[:,2]);np.save(base/'labels.npy',np.where(L>=10,L-10,L))
 cuts=np.where(np.min(T,axis=1)!=np.max(T,axis=1))[0]
 print('cuts count',len(cuts))
 for a,b in np.unique(np.sort(T[cuts])[:,[0,-1]],axis=0):
  mask=(T[cuts].min(1)==a)&(T[cuts].max(1)==b)
  Q=P[F[cuts[mask]].flatten()]
  print(a,b,len(Q)//3,np.round(Q.min(0),3),np.round(Q.max(0),3))
if __name__=='__main__':classify0()
