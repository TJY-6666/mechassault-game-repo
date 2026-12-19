"""Rigid node animation from the evaluated Blender poses, PBR bitstreams preserved."""
from hardware import *
from scipy.spatial.transform import Rotation
d,buf=glbread(src)
raw=bytearray()
def push(b):
 while len(raw)%4:raw.append(0)
 doc['bufferViews'].append(dict(buffer=0,byteLength=len(b),byteOffset=len(raw)))
 raw.extend(b)
 return len(doc['bufferViews'])-1
def accessor(a,extent=False):
 a=np.ascontiguousarray(a)
 info=dict(bufferView=push(a.tobytes()),count=len(a),componentType=5126 if a.dtype.kind=='f' else 5125,type=['SCALAR','VEC2','VEC3','VEC4'][0 if a.ndim==1 else a.shape[1]-1])
 if extent:info.update(min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist())
 doc['accessors'].append(info)
 return len(doc['accessors'])-1
coord=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
doc={'asset':{'version':'2.0','generator':'KX30 | Evaluated rigid links from Blender 4.5.3'},'scene':0,'scenes':[{'name':'KitFox Walk','nodes':[0]}],'nodes':[],'meshes':[],'bufferViews':[],'accessors':[],'animations':[]}
doc.update(images=d['images'],textures=d['textures'],materials=d['materials'])
if 'samplers' in d:doc['samplers']=d['samplers']
for i,img in enumerate(d['images']):img['bufferView']=push(buf(img['bufferView']))
for label,c,metal,rough in materials:
 color=[(x/255.)**2.2 for x in bytes.fromhex(c[1:])]+[1.]
 doc['materials'].append(dict(name=label,pbrMetallicRoughness=dict(baseColorFactor=color,metallicFactor=metal,roughnessFactor=rough)))
M=np.load(base/'baked.npy')
anim=dict(name='KitFox_HeavyWalk',samplers=[],channels=[])
timeIx=accessor(np.arange(61,dtype='f')/30,True)
for i,name in enumerate(names):
 par=joints['parents'][name]
 kids=[j for j,k in enumerate(names) if joints['parents'][k]==name]
 R=M[:,i,:3,:3];p=R@anchors[name]+M[:,i,:3,3]
 if par:
  m=M[:,names.index(par)]
  A=m[:,:3,:3].transpose(0,2,1)
  p=np.einsum('bij,bj->bi',A,p-m[:,:3,3])-anchors[par]
  R=A@R
 q=Rotation.from_matrix(coord@R@coord.T).as_quat()
 for j in range(1,61):
  if q[j-1]@q[j]<0:q[j]*=-1
 p=p@coord.T
 node={'name':name,'translation':p[0].tolist(),'rotation':q[0].tolist()}
 if kids:node['children']=kids
 doc['nodes'].append(node)
 for channel,data in [('translation',p),('rotation',q)]:
  if np.ptp(data,axis=0).max()<.00001:continue
  anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i,path=channel)))
  anim['samplers'].append(dict(input=timeIx,output=accessor(data.astype('f')),interpolation='LINEAR'))
doc['animations']=[anim]
for key,mat,V,F in surfaces():
 node=doc['nodes'][names.index(key)]
 if 'mesh' not in node:
  node['mesh']=len(doc['meshes']);doc['meshes'].append(dict(name=key,primitives=[]))
 attrs={'POSITION':accessor(((V[:,:3]-anchors[key])@coord.T).astype('f'),True),'NORMAL':accessor((V[:,5:]@coord.T).astype('f'))}
 if mat<0:attrs['TEXCOORD_0']=accessor(V[:,3:5])
 doc['meshes'][node['mesh']]['primitives'].append(dict(attributes=attrs,indices=accessor(F.astype('u4').ravel()),material=mat+1))
while len(raw)%4:raw.append(0)
doc['buffers']=[dict(byteLength=len(raw))]
meta=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
while len(meta)%4:meta+=b' '
with (out/'KitFox-Walk.glb').open('wb') as f:
 f.write(struct.pack('<4sIIII',b'glTF',2,28+len(raw)+len(meta),len(meta),0x4e4f534a))
 f.write(meta);f.write(struct.pack('<II',len(raw),0x004e4942));f.write(raw)
print(len(raw),len(doc['meshes']),len(anim['channels']))
