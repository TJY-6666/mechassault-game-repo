// Read back the shipped skins, independently of Blender and its bake cache.
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { Matrix4, Vector3, Quaternion } from 'three'

function open(path) {
  const file = readFileSync(new URL(path,import.meta.url))
  assert.equal(file.toString('ascii',0,4),'glTF')
  assert.equal(file.readUInt32LE(8),file.length)
  const end = 20 + file.readUInt32LE(12)
  const doc = JSON.parse(file.toString('utf8',20,end))
  const bytes = id => {
    const view = doc.bufferViews[id]
    const start = end+8+(view.byteOffset || 0)
    return file.subarray(start,start+view.byteLength)
  }
  function read(id) {
    const a = doc.accessors[id]
    const b = bytes(a.bufferView)
    const Type = {5126:Float32Array,5121:Uint8Array,5125:Uint32Array}[a.componentType]
    assert.ok(Type && !a.byteOffset)
    return new Type(b.buffer,b.byteOffset,b.length/Type.BYTES_PER_ELEMENT)
  }
  return {doc, read, images:doc.images.map(im=>bytes(im.bufferView))}
}

const counts = [95672,47958,19386,8350]
let skeleton, example
for (const [i,count] of counts.entries()) {
  const label = 'LOD'+i
  const {doc,read,images} = open('./Uller-Rig-'+label+'.glb')
  const original = open('../GameReady/'+label+'/Uller-'+label+'.glb')
  for (const [index,source] of original.images.entries()) assert.ok(source.equals(images[index]))
  const [skin] = doc.skins
  assert.equal(doc.materials.length,1)
  assert.equal(doc.meshes.length,1)
  assert.equal(doc.meshes[0].primitives.length,1)
  assert.equal(skin.joints.length,42)
  const pr = doc.meshes[0].primitives[0]
  const attrs = pr.attributes
  const joints = read(attrs.JOINTS_0), weights = read(attrs.WEIGHTS_0)
  const faces = read(pr.indices)
  assert.equal(faces.length,count*3)
  assert.equal(joints.length,4*doc.accessors[attrs.POSITION].count)
  assert.equal(joints.length,weights.length)
  const used = new Set()
  for (let j=0;j<weights.length;j++) {
    assert.equal(weights[j],j%4===0 ? 1 : 0)
    if (j%4===0) used.add(joints[j])
  }
  assert.equal(used.size,26)
  assert.ok(Math.max(...used)<skin.joints.length)
  for (let j=0;j<faces.length;j+=3) {
    const k = joints[4*faces[j]]
    assert.ok(k!=null && k===joints[4*faces[j+1]] && k===joints[4*faces[j+2]])
  }
  const {nodes,animations} = doc
  const bones = skin.joints.map(id=>nodes[id])
  const clip = animations[0]
  const channels = clip.channels.map(({sampler,target})=>{
    const track = clip.samplers[sampler]
    const times = read(track.input)
    assert.ok(times.length===361 && times[0]===0 && times[360]===12)
    assert.ok(['translation','rotation'].includes(target.path))
    return { ...target, values:read(track.output) }
  })
  const info = {bones,channels,bind:read(skin.inverseBindMatrices)}
  if (skeleton) assert.deepEqual(info,skeleton)
  else {
    skeleton = info
    example = label
  }
  console.log(label,count,'triangles, rigid weights and original textures verified')
}

const {bones,channels,bind} = skeleton
const one = new Vector3(1,1,1)
const rest = bones.map((b,i)=>new Matrix4().fromArray(bind,i*16).invert())
const ids = Object.fromEntries(bones.map((b,i)=>[b.name,i]))
const parent = []
bones.forEach((b,i)=>b.children?.forEach(j=>{ parent[j]=i }))
const position = bones.map(b=>new Vector3().fromArray(b.translation))
const rotation = bones.map(b=>new Quaternion().fromArray(b.rotation))
const initial = {}
const range = {}
for (let frame=0;frame<=360;frame++) {
  for (const {node,path,values} of channels) {
    if (path==='rotation') rotation[node].fromArray(values,4*frame)
    else position[node].fromArray(values,3*frame)
  }
  const world = []
  bones.forEach((b,i)=>{
    assert.ok(Math.abs(rotation[i].length()-1)<1e-6)
    const m = new Matrix4().compose(position[i],rotation[i],one)
    if (i) m.premultiply(world[parent[i]])
    world.push(m)
    if (frame===0 || frame===360) {
      m.elements.forEach((x,j)=>assert.ok(Math.abs(x-rest[i].elements[j])<5e-6))
    }
  })
  const loc = name=>new Vector3().setFromMatrixPosition(world[ids[name]])
  const axis = (name,column)=>new Vector3().setFromMatrixColumn(world[ids[name]],column)
  for (const side of ['.L','.R']) {
    const foot = 'Foot'+side
    if (side==='.R' || frame<=277 || frame>=336) {
      const origin = new Vector3().setFromMatrixPosition(rest[ids[foot]])
      assert.ok(loc(foot).distanceTo(origin)<2e-6,'planted foot drift')
    }
    for (const [start,end] of [['Link','Rod'],['Cylinder','Piston']]) {
      const key=start+side
      const delta=loc(end+side).sub(loc(key))
      const length=delta.length()
      assert.ok(delta.normalize().dot(axis(key,1))>.99999)
      if (start==='Cylinder') {
        assert.ok(delta.dot(axis(end+side,1))<-.99999)
        assert.ok(length<.27 && length>.15,'rear hydraulic stroke')
      } else assert.ok(loc('Pod'+side).distanceTo(loc(end+side))<1e-6)
      initial[key] ??= length
      const stroke=length-initial[key]
      range[key]=Math.max(range[key] || 0,stroke)
    }
    for (const k of ['Upper','Lower']) {
      const name=k+side
      const delta=loc('Socket.Muzzle.'+name).sub(loc(name))
      assert.ok(delta.dot(axis('Socket.Muzzle.'+name,2))>.03)
    }
  }
}
assert.ok(range['Link.L']>.019 && range['Link.R']>.019)
assert.ok(range['Cylinder.L']>.005 && range['Cylinder.R']>.005)
console.log('PASS',example,'and shared animation · 361 samples, 42 joints, four active linkages')
