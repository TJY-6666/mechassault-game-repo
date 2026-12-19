// Run with Node.js from any directory. An optional GLB path overrides the sibling export.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { Box3, Texture, Vector3 } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const file = process.argv[2] ?? new URL('./KitFox.glb', import.meta.url)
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

// Check the source graph before GLTFLoader can reparent duplicate children.
const roots = doc.scenes[doc.scene ?? 0].nodes
const visited = new Set(), assemblies = new Map()
let depth = 0
function visit(id, level) {
  assert(Number.isInteger(id) && doc.nodes[id], 'Missing transform node #' + id)
  const node = doc.nodes[id], name = node.name || 'Node #' + id
  assert(!visited.has(id), name + ' has multiple parents or a cycle')
  visited.add(id)
  depth = Math.max(depth, level)
  for (const [key, n] of [['translation', 3], ['scale', 3], ['rotation', 4], ['matrix', 16]]) {
    if (key in node) assert(node[key].length === n && node[key].every(Number.isFinite), name + ' invalid ' + key)
  }
  if (node.matrix) assert(!node.translation && !node.rotation && !node.scale, name + ' mixes matrix and TRS')
  if (node.rotation) assert(Math.abs(Math.hypot(...node.rotation) - 1) < 1e-4, name + ' invalid rotation')
  if (node.mesh != null) {
    assert(doc.meshes[node.mesh]?.primitives.length, name + ' missing assembly mesh')
    assemblies.set(id, { name, bounds: new Box3(), primitives: 0 })
  }
  for (const child of node.children ?? []) visit(child, level + 1)
}
for (const root of roots) visit(root, 1)
assert.equal(visited.size, doc.nodes.length, 'Unreachable transform nodes')
assert(depth > 1 && assemblies.size >= 10, 'Missing section hierarchy')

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
const surfaces = new Set(), used = new Set(), parentNode = new WeakMap()
const a = new Vector3(), b = new Vector3(), c = new Vector3()
const finite = vec => Number.isFinite(vec.x) && Number.isFinite(vec.y) && Number.isFinite(vec.z)
let triangles = 0, vertices = 0, draws = 0, minArea = Infinity

scene.traverse(obj => {
  assert(!obj.isCamera && !obj.isLight && !obj.isLine && !obj.isPoints, 'Unexpected non-mesh scene content')
  assert(obj.matrixWorld.elements.every(Number.isFinite), 'Invalid transform for ' + obj.name)
  assert(obj.matrixWorld.determinant() !== 0, 'Singular transform for ' + obj.name)
  const ref = parser.associations.get(obj)
  const node = ref?.nodes ?? parentNode.get(obj.parent)
  parentNode.set(obj, node)
  if (!obj.isMesh) return
  const assembly = assemblies.get(node)
  assert(assembly, 'No assembly for ' + obj.name)
  assembly.primitives++
  const label = assembly.name + ' primitive ' + ref.primitives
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
    assembly.bounds.expandByPoint(a)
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
const tolerance = 0.0002
assert(Math.abs(bounds.min.y) <= tolerance, 'Expected feet on Y=0, lowest Y is ' + bounds.min.y)
const feet = []
for (const [id, { name, bounds: box, primitives }] of assemblies) {
  assert.equal(primitives, doc.meshes[doc.nodes[id].mesh].primitives.length, name + ' missing a primitive')
  if (box.min.y <= tolerance) feet.push({ name, x: box.getCenter(new Vector3()).x, y: box.min.y, toe: box.max.z })
}
assert(feet.some(f => f.x < -tolerance) && feet.some(f => f.x > tolerance),
  'Expected two grounded assemblies on opposite sides of X=0, found ' + JSON.stringify(feet))
// In the authored stance the left foot (+X) steps forward along Blender -Y,
// which becomes +Z in the Y-up GLB.
const left = feet.find(f => f.name.includes('Foot.L'))
const right = feet.find(f => f.name.includes('Foot.R'))
if (left || right) {
  assert(left?.x > 0 && right?.x < 0, 'Missing or reversed left and right foot assemblies')
  assert(left.toe > right.toe, 'Expected the left toe to lead toward +Z')
}
const fmt = v => v.toArray().map(n => Number(n.toPrecision(6))).join(', ')
console.log('PASS — standalone GLB with static geometry and embedded material sources')
console.log(triangles, 'triangles,', vertices, 'vertices,', draws, 'mesh primitives')
console.log('XYZ size [' + fmt(size) + ']   bounds [' + fmt(bounds.min) + '] to [' + fmt(bounds.max) + ']')
console.log('Minimum triangle area', minArea.toExponential(3))
console.log('Materials (' + surfaces.size + ')', [...surfaces].join(', '))
console.log(visited.size, 'nodes,', depth, 'hierarchy levels,', assemblies.size, 'assemblies')
console.log('Ground contact (Y up)', feet.map(f => f.name + ' at Y=' + Number(f.y.toPrecision(4))).join(', '))
console.log('Assemblies', [...assemblies.values()].map(a => a.name + ' (' + a.primitives + ')').join(', '))
