// Run with Node.js from any directory. An optional GLB path overrides the sibling export.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { Box3, Texture, Vector3 } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const file = process.argv[2] ?? new URL('./PulseLaser.glb', import.meta.url)
const bytes = await readFile(file)
const uint = offset => bytes.readUInt32LE(offset)
assert(bytes.length >= 28 && uint(0) === 0x46546c67 && uint(4) === 2, 'Expected a glTF 2 binary')
assert.equal(uint(8), bytes.length, 'Incomplete GLB file')
const bin = 20 + uint(12)
assert(uint(16) === 0x4e4f534a && bin + 8 <= bytes.length && uint(bin + 4) === 0x004e4942, 'Missing JSON or BIN chunk')
assert.equal(bin + 8 + uint(bin), bytes.length, 'Invalid binary chunk length')
const doc = JSON.parse(bytes.toString('utf8', 20, bin))
assert.equal(doc.asset.version, '2.0')
assert.equal(doc.buffers.length, 1, 'Expected one embedded binary buffer')
const buffer = doc.buffers[0]
assert(!('uri' in buffer) && buffer.byteLength <= uint(bin) && uint(bin) - buffer.byteLength < 4, 'Invalid or external buffer')
for (const view of doc.bufferViews) {
  const offset = view.byteOffset ?? 0
  assert(view.buffer === 0 && offset >= 0 && view.byteLength > 0 && offset + view.byteLength <= buffer.byteLength, 'Invalid buffer view')
}
for (const key of ['animations', 'cameras', 'skins']) assert(!doc[key]?.length, 'Unexpected ' + key)
assert(!doc.extensions?.KHR_lights_punctual?.lights?.length, 'Studio light exported with asset')

// Blender stores its embedded images inside BIN views. Check their sources before
// loading. This offline check does not decode images or need a browser canvas.
for (const image of doc.images ?? []) {
  const view = doc.bufferViews[image.bufferView]
  assert(view && !('uri' in image) && image.mimeType?.startsWith('image/'), 'External or missing image')
  const offset = bin + 8 + (view.byteOffset ?? 0)
  const signature = bytes.subarray(offset, offset + Math.min(view.byteLength, 16)).toString('hex')
  if (image.mimeType === 'image/png') assert(signature.startsWith('89504e470d0a1a0a'), 'Invalid PNG signature')
  if (image.mimeType === 'image/jpeg') assert(signature.startsWith('ffd8ff'), 'Invalid JPEG signature')
}
for (const tex of doc.textures ?? []) assert(doc.images?.[tex.source], 'Missing texture source')
const loader = new GLTFLoader()
if (doc.textures?.length) {
  loader.register(() => ({
    name: 'OfflineTextureReferences',
    loadTexture(i) {
      assert(doc.textures[i], 'Invalid texture reference')
      return Promise.resolve(new Texture())
    }
  }))
}
const { scene, parser } = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '')
scene.updateMatrixWorld(true)
const bounds = new Box3()
const surfaces = new Set(), components = new Set(), used = new Set()
const a = new Vector3(), b = new Vector3(), c = new Vector3()
const finite = vec => Number.isFinite(vec.x) && Number.isFinite(vec.y) && Number.isFinite(vec.z)
let triangles = 0, vertices = 0, draws = 0, minArea = Infinity

scene.traverse(obj => {
  assert(!obj.isCamera && !obj.isLight && !obj.isLine && !obj.isPoints, 'Unexpected non-mesh scene content')
  assert(obj.matrixWorld.elements.every(Number.isFinite), 'Invalid transform for ' + obj.name)
  const ref = parser.associations.get(obj)
  if (ref?.nodes != null && doc.nodes[ref.nodes].name) components.add(doc.nodes[ref.nodes].name)
  if (!obj.isMesh) return
  const label = obj.name || obj.uuid
  const primitive = doc.meshes[ref.meshes].primitives[ref.primitives]
  used.add(ref.meshes + '/' + ref.primitives)
  const { geometry: geo, material: mat } = obj
  const { position: pos, normal: norm, color } = geo.attributes
  assert((primitive.mode ?? 4) === 4 && pos?.itemSize === 3 && pos.count > 0, label + ' missing triangle geometry')
  assert(primitive.attributes.NORMAL != null && norm?.itemSize === 3 && norm.count === pos.count, label + ' missing normals')
  assert(doc.materials?.[primitive.material] && mat?.isMaterial, label + ' missing material')
  assert([...mat.color.toArray(), mat.opacity, mat.roughness ?? 0, mat.metalness ?? 0,
    ...(mat.emissive?.toArray() ?? []), mat.emissiveIntensity ?? 0].every(Number.isFinite), label + ' invalid material')
  surfaces.add(mat.name || 'Material #' + primitive.material)
  if (color) assert(mat.vertexColors && color.count === pos.count, label + ' invalid vertex colors')
  const local = new Box3()
  for (let i = 0; i < pos.count; i++) {
    a.fromBufferAttribute(pos, i)
    assert(finite(a), label + ' invalid position')
    local.expandByPoint(a)
    bounds.expandByPoint(a.applyMatrix4(obj.matrixWorld))
    const n = b.fromBufferAttribute(norm, i).length()
    assert(Math.abs(n - 1) < .001, label + ' invalid normal')
    if (color) assert(finite(c.fromBufferAttribute(color, i)), label + ' invalid vertex color')
  }
  const declared = doc.accessors[primitive.attributes.POSITION]
  for (const key of ['min', 'max']) {
    assert(declared[key]?.length === 3, label + ' missing bounds')
    assert(local[key].toArray().every((v, i) => Math.abs(v - declared[key][i]) <= 1e-6 * Math.max(1, Math.abs(v))), label + ' incorrect bounds')
  }
  const count = geo.index?.count ?? pos.count
  assert(count > 0 && count % 3 === 0, label + ' incomplete triangles')
  function vertex(v, i) {
    const ix = geo.index ? geo.index.getX(i) : i
    assert(Number.isInteger(ix) && ix >= 0 && ix < pos.count, label + ' invalid index')
    return v.fromBufferAttribute(pos, ix).applyMatrix4(obj.matrixWorld)
  }
  for (let i = 0; i < count; i += 3) {
    vertex(a, i); vertex(b, i + 1); vertex(c, i + 2)
    const area = b.sub(a).cross(c.sub(a)).length() / 2
    assert(Number.isFinite(area) && area > 0, label + ' zero-area or invalid triangle #' + i / 3)
    minArea = Math.min(minArea, area)
  }
  triangles += count / 3
  vertices += pos.count
  draws++
})
assert.equal(used.size, doc.meshes.reduce((sum, m) => sum + m.primitives.length, 0), 'Unused mesh geometry')
const size = bounds.getSize(new Vector3())
assert(triangles && finite(size) && Math.min(...size.toArray()) > 0, 'Empty or flat scene')
const fmt = v => v.toArray().map(n => Number(n.toPrecision(6))).join(', ')
console.log('PASS — standalone GLB with static geometry and embedded material sources')
console.log(triangles, 'triangles,', vertices, 'vertices,', draws, 'mesh primitives')
console.log('XYZ size [' + fmt(size) + ']   bounds [' + fmt(bounds.min) + '] to [' + fmt(bounds.max) + ']')
console.log('Minimum triangle area', minArea.toExponential(3))
console.log('Materials (' + surfaces.size + ')', [...surfaces].join(', '))
console.log('Components (' + components.size + ')', [...components].join(', '))
