// Inspect the actual exported clips. No Blender cache or pose generator is needed.
import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { Matrix4, Quaternion, Vector3 } from 'three'

const file = name => readFileSync(new URL(name, import.meta.url))
const { fps, ground, clips, playlist } = JSON.parse(file('motion.json'))
const actions = new Map(clips.map(c => [c.name, c]))
assert.equal(actions.size, clips.length)
assert.deepEqual(new Set(playlist), new Set(actions.keys()))
for (const [i, name] of playlist.entries()) {
  assert.equal(actions.get(playlist.at(i - 1)).to, actions.get(name).from, 'Playlist join ' + name)
}

function open(name) {
  const bytes = file(name)
  assert.equal(bytes.toString('ascii', 0, 4), 'glTF')
  assert.equal(bytes.readUInt32LE(4), 2)
  assert.equal(bytes.readUInt32LE(8), bytes.length)
  const end = 20 + bytes.readUInt32LE(12)
  const doc = JSON.parse(bytes.toString('utf8', 20, end))
  function view(id) {
    const v = doc.bufferViews[id]
    const start = end + 8 + (v.byteOffset || 0)
    assert.ok(start + v.byteLength <= bytes.length)
    return bytes.subarray(start, start + v.byteLength)
  }
  function read(id) {
    const a = doc.accessors[id], b = view(a.bufferView)
    const Type = { 5126: Float32Array, 5121: Uint8Array }[a.componentType]
    const width = { SCALAR: 1, VEC3: 3, VEC4: 4, MAT4: 16 }[a.type]
    assert.ok(Type && !a.byteOffset && !doc.bufferViews[a.bufferView].byteStride)
    assert.equal(b.length, a.count * width * Type.BYTES_PER_ELEMENT)
    return new Type(b.buffer, b.byteOffset, a.count * width)
  }
  return { doc, read, view }
}

function verifySkin({ doc, view }, rig) {
  for (const key of ['skins', 'materials', 'textures']) assert.deepEqual(doc[key], rig.doc[key])
  assert.deepEqual(doc.nodes.slice(0, -1), rig.doc.nodes.slice(0, -1))
  assert.deepEqual(doc.meshes[0].primitives, rig.doc.meshes[0].primitives)
  const ibm = doc.skins[0].inverseBindMatrices
  for (let i = 0; i <= ibm; i++) {
    const a = doc.accessors[i]
    assert.deepEqual(a, rig.doc.accessors[i])
    assert.ok(view(a.bufferView).equals(rig.view(a.bufferView)), 'Rig geometry or skin changed')
  }
  assert.equal(doc.images.length, rig.doc.images.length)
  doc.images.forEach((im, i) => assert.ok(view(im.bufferView).equals(rig.view(rig.doc.images[i].bufferView))))
  assert.deepEqual(doc.animations.map(a => a.name), [...actions.keys()])
  const extras = doc.scenes[0].extras
  assert.deepEqual(extras.playlist, playlist)
  assert.equal(extras.fps, fps)
  assert.equal(extras.ground, ground)
}

const sides = ['.L', '.R']
const one = new Vector3(1, 1, 1)
const position = matrix => new Vector3().setFromMatrixPosition(matrix)
const axis = (matrix, i) => new Vector3().setFromMatrixColumn(matrix, i)
const distance = (a, b) => position(a).distanceTo(position(b))

function decode({ doc, read }, clip) {
  const bones = doc.skins[0].joints.map(i => doc.nodes[i])
  const parents = []
  bones.forEach((b, i) => b.children?.forEach(child => { parents[child] = i }))
  const p = bones.map(b => new Vector3().fromArray(b.translation))
  const q = bones.map(b => new Quaternion().fromArray(b.rotation))
  const { frames } = actions.get(clip.name)
  const used = new Set()
  const tracks = clip.channels.map(({ sampler, target: { path, node } }) => {
    const key = node + '/' + path
    assert.ok(bones[node] && ['rotation', 'translation'].includes(path) && !used.has(key))
    used.add(key)
    const { input, output, interpolation } = clip.samplers[sampler]
    assert.equal(interpolation, 'LINEAR')
    const times = read(input), samples = read(output)
    assert.equal(times.length, frames + 1)
    times.forEach((t, i) => assert.ok(Math.abs(t - i / fps) < 1e-6, clip.name + ' sample time'))
    assert.equal(samples.length, times.length * (path === 'rotation' ? 4 : 3))
    assert.ok(samples.every(Number.isFinite))
    return { path, node, samples }
  })
  return Array.from({ length: frames + 1 }, (_, frame) => {
    for (const { path, node, samples } of tracks) {
      if (path === 'rotation') q[node].fromArray(samples, 4 * frame)
      else p[node].fromArray(samples, 3 * frame)
    }
    const world = {}
    bones.forEach((b, i) => {
      assert.ok(Math.abs(q[i].lengthSq() - 1) < 2e-6, clip.name + ' quaternion ' + b.name)
      const m = new Matrix4().compose(p[i], q[i], one)
      if (i) m.premultiply(world[bones[parents[i]].name])
      world[b.name] = m
    })
    return world
  })
}

// The root pivots at the feet. A position subtraction alone cannot remove turns.
const states = new Map()
let seam = 0
function join(label, world, clip) {
  const inverse = world.Root.clone().invert()
  const reference = states.get(label) || {}
  for (const [name, m] of Object.entries(world)) {
    const local = m.clone().premultiply(inverse)
    reference[name] ??= local
    local.elements.forEach((x, i) => {
      const error = Math.abs(x - reference[name].elements[i])
      assert.ok(error < 5e-6, clip + ' at ' + label + ' join ' + name + ' ' + error)
      seam = Math.max(seam, error)
    })
  }
  states.set(label, reference)
}

function mechanics(name, frames) {
  const { from, to } = actions.get(name)
  join(from, frames[0], name)
  join(to, frames.at(-1), name)
  const root = frames[0].Root, end = frames.at(-1).Root
  const delta = position(end).sub(position(root))
  const forward = axis(end.clone().multiply(root.clone().invert()), 2)
  const yaw = Math.atan2(forward.x, forward.z) * 180 / Math.PI
  if (name === 'Walk Forward') assert.ok(Math.abs(delta.z - .348) < 1e-6)
  const height = frames.map(pose => pose.Pelvis.elements[13])
  const compression = Math.max(...height) - Math.min(...height)
  assert.ok(compression > .001, name + ' suspension is static')
  if (name === 'Heavy Landing' || name === 'Jump Takeoff') assert.ok(compression > .015)
  if (name === 'Aim') {
    // The local -Y direction of Chassis points along the model's forward axis.
    const headings = frames.map(pose => -axis(pose.Chassis, 1).x)
    assert.ok(Math.max(...headings) > .3 && Math.min(...headings) < -.3)
  }
  if (name === 'Walk Backward') assert.ok(delta.z < -.05)
  if (name === 'Accelerate' || name === 'Decelerate' || name === 'Heavy Stop') assert.ok(delta.z > 0)
  if (name.startsWith('Strafe')) assert.ok(delta.x * (name.endsWith('Left') ? 1 : -1) > .04)
  if (name.startsWith('Turn')) {
    const expected = name.endsWith('Left') ? 24 : -24
    assert.ok(Math.abs(yaw - expected) < .001 && delta.length() < 1e-6, name + ' pivot')
  } else assert.ok(Math.abs(yaw) < .001)
  const recoil = new Set()
  for (const world of frames) {
    for (const side of sides) {
      for (const [a, b] of [['Cylinder', 'Piston'], ['Link', 'Rod']]) {
        const start = world[a + side], stop = world[b + side]
        const v = position(stop).sub(position(start))
        const length = v.length()
        assert.ok(v.normalize().dot(axis(start, 1)) > .99999, name + ' alignment ' + a + side)
        if (a === 'Cylinder') {
          assert.ok(v.dot(axis(stop, 1)) < -.99999)
          // Each rear cylinder and piston extends 0.136 and 0.145 from its pin.
          assert.ok(length > .15 && length < .27, name + ' rear engagement ' + length)
        } else {
          assert.ok(distance(stop, world['Pod' + side]) < 1e-6)
          const stroke = length - armRest[side]
          assert.ok(stroke > -1e-6 && stroke < .020001, name + ' arm travel ' + stroke)
        }
      }
      for (const barrel of ['Upper', 'Lower']) {
        const key = barrel + side, socket = world['Socket.Muzzle.' + key]
        const motion = distance(world[key], world['Socket.Mount.' + key])
        assert.ok(motion < (key === 'Lower.R' ? .013 : .005) + 1e-6)
        assert.ok(position(socket).sub(position(world[key])).dot(axis(socket, 2)) > .03)
        if (motion > .001) recoil.add(key)
      }
    }
  }
  assert.equal(recoil.size, name === 'Recoil' ? 4 : 0, name + ' recoiling parts')
}

// Bone-space sole samples use the rigid skin's actual vertices, including bevels.
function sole({ doc, read }, side) {
  const skin = doc.skins[0]
  const joint = skin.joints.findIndex(i => doc.nodes[i].name === 'Foot' + side)
  const inv = new Matrix4().fromArray(read(skin.inverseBindMatrices), joint * 16)
  const attrs = doc.meshes[0].primitives[0].attributes
  const pos = read(attrs.POSITION), joints = read(attrs.JOINTS_0)
  const points = []
  for (let i = 0; i < joints.length; i += 4) {
    if (joints[i] === joint) points.push(new Vector3().fromArray(pos, i / 4 * 3).applyMatrix4(inv))
  }
  assert.ok(points.length > 0)
  return points
}

function checkSupport(name, side, frames, soles, stats) {
  let planted, peak = 0
  const support = []
  for (const [i, world] of frames.entries()) {
    const foot = world['Foot' + side], m = foot.elements
    const context = name + side + ' sample ' + i
    // Use LOD0 to identify contacts so reduction error cannot mask a suspended foot.
    for (const [level, points] of soles.entries()) {
      let y = Infinity
      for (const p of points) y = Math.min(y, m[1]*p.x + m[5]*p.y + m[9]*p.z + m[13])
      const gap = y - ground
      const tolerance = level ? .001 : 1e-6
      if (level === 0) {
        support.push(gap < tolerance)
        peak = Math.max(peak, gap)
      }
      assert.ok(gap > -tolerance, context + ' below floor ' + gap)
      if (support[i]) {
        stats.contact[level] = Math.max(stats.contact[level], Math.abs(gap))
        assert.ok(Math.abs(gap) < tolerance, context + ' LOD' + level + ' clearance ' + gap)
      }
    }
    // A grounded, level foot must hold one transform throughout full support.
    // Heel strike and toe roll have a moving contact point and are excluded.
    if (support[i] && Math.hypot(m[1], m[5]) < 1e-6) {
      if (planted) {
        const a = new Vector3(), b = new Vector3()
        for (const p of soles[0]) {
          a.copy(p).applyMatrix4(planted)
          b.copy(p).applyMatrix4(foot)
          stats.slide = Math.max(stats.slide, a.distanceTo(b))
        }
        assert.ok(stats.slide < 2e-6, context + ' sole drift ' + stats.slide)
      } else planted = foot
    } else planted = null
  }
  const stepping = /^(Walk |Turn |Strafe |Decelerate)/.test(name)
    || (name === 'Accelerate' && side === '.L') || (name === 'Heavy Stop' && side === '.R')
  if (name === 'Airborne') assert.ok(peak > .1)
  else if (stepping) {
    assert.ok(peak > .01, name + side + ' must step')
    const swings = support.filter((grounded, i) => !grounded && support[i - 1])
    assert.equal(swings.length, 1, name + side + ' swing count')
  } else assert.ok(support.every(Boolean), name + side + ' must stay in contact')
  return support
}

const models = []
for (let i = 0; i < 4; i++) {
  const lod = 'LOD' + i + '.glb'
  const model = open('Uller-Motion-' + lod)
  verifySkin(model, open('../Rig/Uller-Rig-' + lod))
  if (i) {
    // A byte-identical animation stream and bind pose make one decode sufficient.
    const base = models[0]
    assert.deepEqual(model.doc.animations, base.doc.animations)
    const inverseBind = m => m.read(m.doc.skins[0].inverseBindMatrices)
    assert.deepEqual(inverseBind(model), inverseBind(base))
    for (const clip of model.doc.animations) {
      for (const { input, output } of clip.samplers) {
        assert.deepEqual(model.read(input), base.read(input))
        assert.deepEqual(model.read(output), base.read(output))
      }
    }
  }
  models.push(model)
}
const armRest = Object.fromEntries(sides.map(side => {
  const rod = models[0].doc.nodes.find(bone => bone.name === 'Rod' + side)
  return [side, rod.translation[1]]
}))
const soles = sides.map(side => models.map(model => sole(model, side)))
const stats = { contact: [0, 0, 0, 0], slide: 0 }
let samples = 0
for (const clip of models[0].doc.animations) {
  const frames = decode(models[0], clip)
  mechanics(clip.name, frames)
  samples += frames.length
  const [left, right] = sides.map((s, i) => checkSupport(clip.name, s, frames, soles[i], stats))
  for (let i = 0; i < frames.length; i++) {
    const flying = clip.name === 'Airborne' && i > 0 && i < frames.length - 1
    assert.equal(left[i] || right[i], !flying, clip.name + ' support frame ' + i)
    if (!i || i === frames.length - 1) assert.ok(left[i] && right[i], clip.name + ' boundary contact')
  }
}
console.log('PASS Uller motion', { actions: actions.size, samples, seam, ...stats })
