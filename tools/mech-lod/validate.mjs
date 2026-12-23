// Quick asset regression tests. audit.py additionally measures topology and silhouettes.
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'

const [, , mech, parts, groups, hulls] = process.argv
if (!mech || !hulls) throw Error('Specify machine name, part, group and hull counts')
function read(file) {
  return readFileSync(new URL('../../art/'+mech+'/GameReady/'+file, import.meta.url))
}
const stats = JSON.parse(read('stats.json'))
const transforms = nodes => nodes.map(({mesh, ...rest}) => rest)
let master
for (const name of ['Master','LOD0','LOD1','LOD2','LOD3','Collision']) {
  const data = read(name === 'Master' ? '../Mechanical/'+mech+'-Mechanical.glb' : name+'/'+mech+'-'+name+'.glb')
  const info = stats[name]
  assert.equal(data.toString('ascii',0,4), 'glTF')
  assert.equal(data.readUInt32LE(8), data.length)
  assert.equal(data.length, info.bytes)
  const end = data.readUInt32LE(12)+20
  const doc = JSON.parse(data.toString('utf8',20,end))
  const primitives = doc.meshes.flatMap(mesh => mesh.primitives)
  const sum = accessor => primitives.reduce((n,p) => n + doc.accessors[accessor(p)].count,0)
  assert.equal(sum(p => p.indices)/3, info.triangles)
  assert.equal(sum(p => p.attributes.POSITION), info.vertices)
  assert.equal(primitives.length, info.primitives)
  if (name === 'Master') {
    assert.equal(doc.nodes.length, Number(parts))
    master = doc
    continue
  }
  assert.deepEqual(transforms(doc.nodes), transforms(master.nodes))
  if (name === 'Collision') {
    assert.equal(primitives.length,Number(hulls))
    assert.ok(doc.meshes.every(m => m.name.startsWith('UCX_')))
    assert.equal(doc.images,undefined)
    continue
  }
  const level = Number(name.at(-1))
  const count = stats.LOD0.triangles
  const ratio = info.triangles / count
  assert.ok(count >= 60000 && count <= 100000)
  assert.ok(ratio >= [1,.45,.17,.05][level] && ratio <= [1,.55,.23,.1][level])
  assert.equal(info.yawIoU.length,8)
  assert.ok(Math.min(...info.yawIoU) > .95)
  assert.equal(primitives.length,Number(groups))
  assert.ok(primitives.every(p => p.material === 0 && p.attributes.TANGENT != null))
  assert.equal(doc.materials.length,1)
  const mat = doc.materials[0]
  assert.equal(mat.pbrMetallicRoughness.baseColorTexture.index,0)
  assert.equal(mat.pbrMetallicRoughness.metallicRoughnessTexture.index,1)
  assert.equal(mat.occlusionTexture.index,1)
  assert.equal(mat.normalTexture.index,2)
  assert.equal(doc.images.length,3)
  for (const [index,img] of doc.images.entries()) {
    const view = doc.bufferViews[img.bufferView]
    const start = end+8+(view.byteOffset || 0)
    assert.ok(start+view.byteLength <= data.length)
    assert.equal(doc.textures[index].source,index)
    if (index === 0) assert.equal(data.readUInt16BE(start),0xffd8)
    else {
      assert.equal(data.readUInt32BE(start),0x89504e47)
      assert.equal(data.readUInt32BE(start+16),4096 >> level)
      assert.equal(data.readUInt32BE(start+20),4096 >> level)
    }
  }
}
console.log(mech, '· 4 LODs,',parts,'transforms, 12 embedded textures,',hulls,'collision hulls')
