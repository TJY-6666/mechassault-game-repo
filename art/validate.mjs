import { readFile } from 'node:fs/promises'
import { strict as assert } from 'node:assert'
import { Box3, Vector3 } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const loader = new GLTFLoader()
for (const id of ['rook', 'kite', 'anvil', 'vesper']) {
  const bytes = await readFile(new URL('../src/models/'+id+'.glb', import.meta.url))
  const {scene} = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
  scene.updateMatrixWorld()
  function node(name,parent) {
    const obj=scene.getObjectByName(name)
    assert(obj, 'missing '+name)
    if (parent) assert.equal(obj.parent.name,parent)
    assert(obj.quaternion.angleTo(scene.quaternion) < .00001)
    return obj
  }
  node('Rig')
  node('Hull','Rig')
  for (const s of ['L','R']) {
    node('Hip'+s, 'Rig')
    node('Knee'+s, 'Hip'+s)
    node('Foot'+s,'Knee'+s)
    node('Arm'+s,'Hull')
    for (const [socket,parent] of [['Muzzle','Arm'+s],['Jet','Hull'],['Pod','Hull']]){
      const p = node(socket+s,parent).getWorldPosition(new Vector3())
      assert(s==='L'? p.x<0 : p.x>0)
      assert(socket==='Jet'? p.z>0 : p.z<0)
      assert(p.y>2)
    }
  }
  const bounds = new Box3().setFromObject(scene, true)
  const extent = bounds.getSize(new Vector3())
  assert(Math.abs(bounds.min.y) < .00001)
  assert(extent.y>4.4 && extent.y<5.55)
  let triangles=0, draws=0, degenerate=0, minNorm=1
  const materials = new Set()
  const u=new Vector3(), v=new Vector3(), w=new Vector3()
  scene.traverse(mesh => {
    if (!mesh.isMesh) return
    const mat=mesh.material
    materials.add(mat.name)
    const geo=mesh.geometry, {position:P,color,normal}=geo.attributes
    if (mat.name!=='Glow') {
      assert(color&&mat.vertexColors)
      assert(color.count===P.count)
    } else assert(mat.emissiveIntensity>1)
    for(let i=0;i<normal.count;i++) minNorm=Math.min(minNorm,u.fromBufferAttribute(normal,i).length())
    draws++
    const idx=geo.index.array
    triangles+=idx.length/3
    for(let i=0;i<idx.length;i+=3){
      u.fromBufferAttribute(P,idx[i]); v.fromBufferAttribute(P,idx[i+1]); w.fromBufferAttribute(P,idx[i+2])
      if (v.sub(u).cross(w.sub(u)).length()<1e-8) degenerate++
    }
  })
  assert.deepEqual(materials,new Set(['Shell','Metal','Trim','Glow']))
  assert(draws<42&&triangles<50000)
  assert.equal(degenerate,0)
  assert(minNorm>.99)
  console.log(id, extent.toArray().map(n=>n.toFixed(3)).join(' x '), triangles,'triangles,',draws,'draws, valid joints, colors and normals')
}
