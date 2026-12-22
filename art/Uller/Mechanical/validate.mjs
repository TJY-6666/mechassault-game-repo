// Regression checks for the Blender export. Positions here are glTF Y-up.
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

function glb(file){
  const bytes=readFileSync(new URL(file,import.meta.url))
  assert.equal(bytes.toString('ascii',0,4),'glTF')
  assert.equal(bytes.readUInt32LE(8),bytes.length)
  const end=20+bytes.readUInt32LE(12)
  const doc=JSON.parse(bytes.toString('utf8',20,end))
  const images=doc.images.map(image=>{
    const view=doc.bufferViews[image.bufferView]
    const start=end+8+(view.byteOffset||0)
    return createHash('sha256').update(bytes.subarray(start,start+view.byteLength)).digest('hex')
  })
  return {doc,images}
}
const {doc,images}=glb('Uller-Mechanical.glb')
assert.deepEqual(images,glb('../Hi3D/Uller-Hi3D.glb').images)
assert.equal(doc.nodes.length,49)
assert.equal(doc.meshes.length,49)
const nodes=new Map(doc.nodes.map(n=>[n.name,n]))
const parent=new Map()
let triangles=0
for(const node of doc.nodes){
  for(const id of node.children||[]){
    const child=doc.nodes[id]
    assert(!parent.has(child))
    parent.set(child,node)
  }
  for(const p of doc.meshes[node.mesh].primitives){
    const count=doc.accessors[p.indices].count
    assert.equal(count%3,0)
    triangles+=count/3
    if(doc.materials[p.material].pbrMetallicRoughness.baseColorTexture)
      assert(p.attributes.TEXCOORD_0!=null)
  }
}
assert.equal(triangles,2014326)
function checkChain(...chain){
  for(let i=1;i<chain.length;i++)
    assert.equal(parent.get(nodes.get(chain[i]))?.name,chain[i-1])
}
for(const side of ['L','R']){
  const tag=name=>name+'.'+side
  checkChain('Pelvis','Chassis','Canopy')
  checkChain('Chassis',tag('Tower'),tag('Backplate'))
  checkChain('Chassis',...['Shoulder','Link','Pod','Lower'].map(tag))
  checkChain(tag('Pod'),tag('Upper'))
  checkChain('Pelvis',...['Thigh','Shin','Ankle','Foot'].map(tag))
  const plate=nodes.get(tag('Backplate'))
  assert(plate.children.length===4)
}
checkChain('Lower.L','Port.L')
function tip(name){
  const child=nodes.get(name)
  let z=0
  for(let n=child;n;n=parent.get(n)){
    assert(!n.rotation&&!n.scale&&!n.matrix)
    z+=n.translation?.[2]||0
  }
  return z+Math.max(...doc.meshes[child.mesh].primitives.map(p=>doc.accessors[p.attributes.POSITION].max[2]))
}
assert(Math.abs(tip('Upper.L')-tip('Port.L'))<.003)
assert(tip('Port.L')<.12 && tip('Lower.L')<.10)
assert(Math.abs(tip('Lower.R')-.30989)<.0001)
console.log('PASS Uller — 49 meshes, both packed images, rigid hierarchy and arm extents,',triangles,'triangles')
