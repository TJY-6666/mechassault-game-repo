// Reconstruct both clips from their serialized joint tracks, independent of Blender.
import { readFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'
import { Matrix4, Vector3, Quaternion } from 'three'

function open(path) {
  const data = readFileSync(new URL(path, import.meta.url))
  const end = 20 + data.readUInt32LE(12)
  const doc = JSON.parse(data.toString('utf8', 20, end))
  assert.equal(data.readUInt32LE(8), data.length)
  function view(id) {
    const v = doc.bufferViews[id]
    const start = end + 8 + (v.byteOffset || 0)
    return data.subarray(start, start + v.byteLength)
  }
  function values(id) {
    const a = doc.accessors[id], b = view(a.bufferView)
    assert.ok(!a.byteOffset && a.componentType === 5126)
    return new Float32Array(b.buffer,b.byteOffset,b.length / 4)
  }
  return { doc, view, values }
}

const stride = .348, floor = -.501
const one = new Vector3(1,1,1)

function poses({doc, values}, clip) {
  const joints = doc.nodes.slice(0,-1)
  const parent = []
  joints.forEach((b,i) => b.children?.forEach(child => {parent[child]=i}))
  const tracks = clip.channels.map(({target, sampler}) => {
    const { input, output, interpolation } = clip.samplers[sampler]
    assert.equal(interpolation,'LINEAR')
    const times = values(input)
    assert.equal(times.length,61)
    times.forEach((t,i) => assert.ok(Math.abs(t-i/30)<1e-6))
    assert.ok(['rotation','translation'].includes(target.path))
    return { ...target, samples:values(output) }
  })
  const p = joints.map(b=>new Vector3().fromArray(b.translation))
  const q = joints.map(b=>new Quaternion().fromArray(b.rotation))
  return Array.from({length:61},(_,frame)=>{
    for (const {node,path,samples} of tracks) {
      if (path === 'rotation') q[node].fromArray(samples,4*frame)
      else p[node].fromArray(samples,3*frame)
    }
    const world = []
    joints.forEach((b,i)=>{
      assert.ok(Math.abs(q[i].length()-1)<1e-6)
      const m = new Matrix4().compose(p[i],q[i],one)
      if (i) m.premultiply(world[parent[i]])
      world.push(m)
    })
    return world
  })
}

for (let level=0;level<4;level++) {
  const model = open('./Uller-Walk-LOD'+level+'.glb')
  const rig = open('../Rig/Uller-Rig-LOD'+level+'.glb')
  const { doc, view, values } = model
  assert.deepEqual(doc.nodes.slice(0,-1),rig.doc.nodes.slice(0,-1))
  assert.deepEqual(doc.skins,rig.doc.skins)
  assert.deepEqual(doc.materials,rig.doc.materials)
  const ibm = doc.skins[0].inverseBindMatrices
  for (let i=0;i<=ibm;i++) {
    assert.deepEqual(doc.accessors[i],rig.doc.accessors[i])
    const v = doc.accessors[i].bufferView
    assert.ok(view(v).equals(rig.view(v)))
  }
  doc.images.forEach((im,i)=>assert.ok(view(im.bufferView).equals(rig.view(rig.doc.images[i].bufferView))))
  assert.deepEqual(doc.animations.map(a=>a.name),['Walk Forward','Walk In Place'])
  const [walk, stationary] = doc.animations.map(a=>poses(model,a))
  const id = Object.fromEntries(doc.nodes.map((n,i)=>[n.name,i]))
  for (let i=0;i<=60;i++) {
    walk[i].forEach((bone,j)=>{
      bone.elements.forEach((x,k)=>{
        const fixed = x - (k===14 ? i*stride/60 : 0)
        assert.ok(Math.abs(fixed-stationary[i][j].elements[k]) < 2e-6)
        if (i===60) assert.ok(Math.abs(fixed-walk[0][j].elements[k])<2e-6)
      })
    })
  }
  const attrs = doc.meshes[0].primitives[0].attributes
  const vertices = values(attrs.POSITION)
  const joints = view(doc.accessors[attrs.JOINTS_0].bufferView)
  let slide=0, contact=0, lift=0
  for (const side of ['.L','.R']) {
    const foot = id['Foot'+side], offset = side==='.L' ? 0 : 30
    const inverse = new Matrix4().fromArray(values(ibm),foot*16)
    const sole = []
    for (let i=0;i<joints.length;i+=4) {
      if (joints[i] === foot) sole.push(new Vector3().fromArray(vertices,3*i/4).applyMatrix4(inverse))
    }
    assert.ok(sole.length)
    const planted = walk[3+offset][foot]
    const lengths = {Link:[],Cylinder:[]}
    for (let i=0;i<=60;i++) {
      const phase=(i+60-offset)%60
      const loc=k=>new Vector3().setFromMatrixPosition(walk[i][id[k+side]])
      const axis=k=>new Vector3().setFromMatrixColumn(walk[i][id[k+side]],1)
      for (const [a,b] of [['Link','Rod'],['Cylinder','Piston']]) {
        const d=loc(b).sub(loc(a))
        lengths[a].push(d.length())
        assert.ok(d.normalize().dot(axis(a))>.99999)
        if (a==='Cylinder') assert.ok(d.dot(axis(b))<-.99999)
        else assert.ok(loc('Rod').distanceTo(loc('Pod'))<1e-6)
      }
      let gap = Infinity
      for (const point of sole) {
        const current=point.clone().applyMatrix4(walk[i][foot])
        gap=Math.min(gap,current.y-floor)
        if (phase>=3 && phase<=27) {
          slide=Math.max(slide,current.distanceTo(point.clone().applyMatrix4(planted)))
        }
      }
      if (phase<=36) contact=Math.max(contact,Math.abs(gap))
      assert.ok(gap>-.001)
      lift=Math.max(lift,gap)
    }
    for (const samples of Object.values(lengths)) {
      assert.ok(Math.max(...samples)-Math.min(...samples)>.004)
    }
  }
  assert.ok(slide<1e-6 && contact<(level===0 ? 1e-6 : .001) && lift>.03)
  console.log('Uller walk LOD'+level,{slide,contact,lift})
}
