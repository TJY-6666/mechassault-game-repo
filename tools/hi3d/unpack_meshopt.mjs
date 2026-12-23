// Expand Hi3D's single quantized primitive for offline inspection and Blender.
// Keep the original file. Never re-encode either PBR image, move a seam or simplify.
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

const [src, dest] = process.argv.slice(2)
assert(src && dest, 'node tools/hi3d/unpack_meshopt.mjs source.glb expanded.glb')
const data = readFileSync(src)
assert.equal(data.toString('ascii', 0, 4), 'glTF')
assert.equal(data.readUInt32LE(4), 2)
assert.equal(data.readUInt32LE(8), data.length)
assert.equal(data.toString('ascii', 16, 20), 'JSON')
const end = 20 + data.readUInt32LE(12)
const doc = JSON.parse(data.toString('utf8', 20, end))
const bytes = data.subarray(end + 8)
assert.equal(bytes.length, data.readUInt32LE(end))
assert.deepEqual([...doc.extensionsRequired].sort(), ['EXT_meshopt_compression', 'KHR_mesh_quantization'])
assert(!doc.animations && !doc.skins && !doc.extensions)
assert(doc.nodes.length === 1 && doc.meshes.length === 1 && doc.meshes[0].primitives.length === 1)
const node = doc.nodes[0]
const mesh = doc.meshes[0].primitives[0]
assert(node.mesh === 0 && !node.matrix && !node.rotation)
assert(node.scale.every(n => Number.isFinite(n) && n > 0))
assert.deepEqual(mesh.attributes, { POSITION: 0, TEXCOORD_0: 1 })
assert.equal(mesh.indices, 2)
assert.equal(doc.accessors.length, 3)
assert.equal(doc.bufferViews.length, 5)
assert.equal(doc.images.length, 2)
assert.deepEqual(doc.images.map(i => i.bufferView).sort(), [0, 1])
assert(!doc.images.some(i => i.uri))
const [pos, uv, tri] = doc.accessors
assert(pos.componentType === 5123 && pos.type === 'VEC3' && !pos.normalized)
assert(uv.componentType === 5126 && uv.type === 'VEC2' && pos.count === uv.count)
assert(tri.componentType === 5125 && tri.type === 'SCALAR' && tri.count % 3 === 0)
assert.deepEqual(doc.accessors.map(a => a.bufferView), [2, 3, 4])
assert(doc.accessors.every(a => !a.byteOffset && !a.sparse))
function slice(v) {
  assert(v.buffer === 0 && v.byteLength > 0)
  const start = v.byteOffset ?? 0
  assert(start >= 0 && start + v.byteLength <= bytes.length)
  return bytes.subarray(start, start + v.byteLength)
}
await MeshoptDecoder.ready
const chunks = []
let offset = 0
function append(data, target) {
  const result = {buffer:0, byteOffset:offset, byteLength:data.length, target}
  chunks.push(data, Buffer.alloc((-data.length) & 3))
  offset += data.length + ((-data.length) & 3)
  return result
}
doc.bufferViews = doc.bufferViews.map((v, i) => {
  if (i < 2) return append(slice(v))
  const q = v.extensions.EXT_meshopt_compression
  const stride = i === 4 ? 4 : 8
  assert(q.byteStride === stride && q.count === doc.accessors[i-2].count)
  assert(v.byteLength === q.count * stride && v.byteLength < 200_000_000)
  const plain = Buffer.alloc(v.byteLength)
  MeshoptDecoder.decodeGltfBuffer(plain, q.count, stride, slice(q), q.mode, q.filter)
  if (i !== 2) return append(plain, v.target)
  const xyz = Buffer.alloc(q.count * 12)
  pos.componentType = 5126
  pos.min = [Infinity, Infinity, Infinity]
  pos.max = [-Infinity, -Infinity, -Infinity]
  for (let j = 0; j < q.count; j++) {
    for (let k = 0; k < 3; k++) {
      const n = Math.fround(node.translation[k] + plain.readUInt16LE(8*j + 2*k) * node.scale[k])
      assert(Number.isFinite(n))
      xyz.writeFloatLE(n, 12*j + k*4)
      pos.min[k] = Math.min(pos.min[k], n)
      pos.max[k] = Math.max(pos.max[k], n)
    }
  }
  return append(xyz, v.target)
})
delete node.translation
delete node.scale
delete doc.extensionsUsed
delete doc.extensionsRequired
doc.buffers = [{byteLength:offset}]
doc.asset.generator = 'Mech asset preparation / MeshoptDecoder'
const json = Buffer.from(JSON.stringify(doc))
const chunk = Buffer.concat([json, Buffer.alloc((-json.length)&3, 32)])
const header = Buffer.alloc(20)
header.write('glTF')
header.writeUInt32LE(2, 4)
header.writeUInt32LE(28 + chunk.length + offset, 8)
header.writeUInt32LE(chunk.length, 12)
header.write('JSON',16)
const binary = Buffer.alloc(8)
binary.writeUInt32LE(offset)
binary.write('BIN',4)
writeFileSync(dest, Buffer.concat([header,chunk,binary,...chunks]), {flag:'wx'})
console.log(dest, pos.count, tri.count/3)
