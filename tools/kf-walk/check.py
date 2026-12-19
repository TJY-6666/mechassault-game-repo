from hardware import *
M=np.load(base/'baked.npy')
def at(name,p):
 mat=M[:,names.index(name)]
 return mat[:,:3,:3]@p+mat[:,:3,3]
for bone in names:
 parent=joints['parents'][bone]
 if parent is None or parent=="Travel":continue
 a=at(bone,anchors[bone])
 b=at(parent,anchors[bone])
 err=np.linalg.norm(a-b,axis=1).max()
 print('Pin error',bone,round(err,7))
 assert err<.0001
for side,off in [('L',0),('R',30)]:
 key='Foot_'+side
 D=M[:,names.index(key)]
 P=np.load(base/'solids'/(key+'.npz'))['V'][:,:3]
 floor=(P@D[:,:3,:3].transpose(0,2,1)[:,:,2].T +D[:,2,3]).min(0)
 print(key,'min',floor.min(),'max',floor.max())
 assert floor.min()>-.0001
 q=np.arange(5,30)
 q=(q+off)%60
 footprint=at(key,anchors[key])[q]
 print('flat drift',np.linalg.norm(footprint-footprint[:1],axis=1).max())
 assert np.ptp(footprint,axis=0).max()<.0001
 spacing=at('Slide_'+side,anchors['Slide_'+side])-at('Ram_'+side,anchors['Ram_'+side])
 ext=np.linalg.norm(spacing,axis=1)
 print('actuator range',ext.min(),ext.max(),'minimum overlap',.717+.746-ext.max())
 assert ext.max()<1.463
 cyclic=(M[-1]-M[0]);cyclic[:,1,3]+=joints['distance']
 print('loop error',abs(cyclic).max());assert abs(cyclic).max()<.0001
for path in (base/'solids').glob('*.npz'):
 d=np.load(path); F=d['F'];P=d['V'][:,:3].copy()
 ix=np.unique(P.view('V12').ravel(),return_inverse=True)[1].ravel().astype(np.int64)
 a=ix[F].ravel();b=ix[F[:,[1,2,0]]].ravel()
 k=np.int64(len(P));closed=np.array_equal(np.sort(a*k+b),np.sort(b*k+a))
 print(path.stem,'welded, oriented, closed',closed)
 assert closed, path.stem
