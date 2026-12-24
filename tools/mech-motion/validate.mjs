// Check embedded data on disk, including every level's skin and animation bytes.
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const [name, count, socketCount] = process.argv.slice(2)
const root = fileURLToPath(new URL('../../art/'+name+'/', import.meta.url))
const read = path => readFileSync(resolve(root,path))
const {fps,ground,clips,playlist,mech,stride} = JSON.parse(read('Motion/motion.json'))
assert.equal(name,mech)
assert.equal(fps,30)
assert.ok(Number.isFinite(ground))
assert.ok(Number.isFinite(stride) && stride > 0)
const byName = new Map(clips.map(c=>[c.name,c]))
assert.equal(byName.size,clips.length)
assert.deepEqual(new Set([...playlist,'Walk In Place']), new Set(byName.keys()))
for (const [i,key] of playlist.entries()) {
  assert.equal(byName.get(playlist.at(i-1)).to,byName.get(key).from)
}
const stats=JSON.parse(read('GameReady/stats.json'))
function open(path) {
  const raw=read(path)
  assert.equal(raw.toString('ascii',0,4),'glTF')
  assert.equal(raw.readUInt32LE(4),2)
  assert.equal(raw.readUInt32LE(8),raw.length)
  const end=20+raw.readUInt32LE(12)
  const doc=JSON.parse(raw.toString('utf8',20,end))
  assert.equal(raw.readUInt32LE(end)+end+8,raw.length)
  const view=i=>{
    const v=doc.bufferViews[i]
    const offset=end+8+(v.byteOffset || 0)
    assert.ok(offset+v.byteLength<=raw.length)
    return raw.subarray(offset,offset+v.byteLength)
  }
  return {doc,view,acc:i=>view(doc.accessors[i].bufferView)}
}
let base
for (let n=0;n<4;n++) {
  const level='LOD'+n
  const asset=open('Motion/'+name+'-Motion-'+level+'.glb')
  const {doc,acc,view}=asset
  const game=open('GameReady/'+level+'/'+name+'-'+level+'.glb')
  const skin=doc.skins[0]
  assert.equal(skin.joints.length,Number(count))
  assert.equal(doc.nodes.filter(n=>n.name.startsWith('Socket.')).length,Number(socketCount))
  assert.equal(doc.nodes.length,skin.joints.length+1)
  assert.equal(doc.meshes.length,1)
  assert.equal(doc.meshes[0].primitives.length,1)
  const {indices,attributes}=doc.meshes[0].primitives[0]
  assert.equal(doc.accessors[indices].count,3*stats[level].triangles)
  assert.equal(doc.accessors[attributes.POSITION].count,stats[level].vertices)
  const joint=acc(attributes.JOINTS_0)
  const weights=acc(attributes.WEIGHTS_0)
  const used=new Set()
  for(let j=0;j<joint.length;j+=4) {
    assert.ok(joint[j]<skin.joints.length)
    used.add(joint[j])
    assert.equal(weights.readFloatLE(4*j),1)
    for(let k=1;k<4;k++)assert.equal(weights.readFloatLE(4*(j+k)),0)
  }
  assert.equal(used.size,stats[level].primitives)
  assert.deepEqual(doc.materials,game.doc.materials)
  assert.equal(doc.images.length,3)
  for(const [i,img] of doc.images.entries())assert.ok(view(img.bufferView).equals(game.view(game.doc.images[i].bufferView)))
  assert.deepEqual(doc.animations.map(a=>a.name),clips.map(c=>c.name))
  base ??= asset
  assert.deepEqual(doc.nodes.slice(0,-1),base.doc.nodes.slice(0,-1))
  assert.deepEqual(doc.skins,base.doc.skins)
  assert.ok(acc(skin.inverseBindMatrices).equals(base.acc(skin.inverseBindMatrices)))
  assert.deepEqual(doc.animations,base.doc.animations)
  // Each stride is a complete two-step cycle in the exported glTF +Z direction.
  const walk=doc.animations.find(a=>a.name==='Walk Forward')
  const rootMove=walk.channels.find(({target})=>
    doc.nodes[target.node].name==='Root' && target.path==='translation')
  const output=walk.samplers[rootMove.sampler].output
  const motion=acc(output)
  assert.equal(doc.accessors[output].type,'VEC3')
  assert.equal(doc.accessors[output].componentType,5126)
  assert.equal(motion.length,12*doc.accessors[output].count)
  const traveled=motion.readFloatLE(motion.length-4)-motion.readFloatLE(8)
  assert.ok(Math.abs(traveled-stride)<1e-6, name+' '+level+' stride differs from root motion')
  for(const clip of doc.animations) {
    const samples=byName.get(clip.name).frames+1
    for(const {target,sampler} of clip.channels) {
      const {input,output,interpolation}=clip.samplers[sampler]
      assert.equal(interpolation,'LINEAR')
      assert.ok(['rotation','translation'].includes(target.path))
      for(const id of [input,output]) {
        assert.equal(doc.accessors[id].count,samples)
        assert.ok(acc(id).equals(base.acc(id)))
      }
    }
  }
}
console.log(name, '· four animated LODs,',count,'joints,',clips.length,'clips, rigid weights and matching PBR images')
