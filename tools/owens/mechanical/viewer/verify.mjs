// 对导出 GLB 的真实关节层级执行与浏览器相同的姿态函数，无需打开 WebGL 窗口。
import assert from 'node:assert/strict'
import * as T from 'three'
import { assembly } from './modes.js'

export function verify(bytes, count = 40) {
  assert.equal(bytes.toString('ascii',0,4), 'glTF')
  assert.equal(bytes.readUInt32LE(4), 2)
  assert.equal(bytes.readUInt32LE(8), bytes.length)
  const doc = JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)))
  assert(![...doc.buffers, ...doc.images].some(i=>i.uri))
  const model = new T.Group(), byName = new Map(), boxes = new Map()
  function attach(index, parent) {
    const source = doc.nodes[index], node = new T.Object3D()
    const name = source.name
    node.userData.name = name
    parent.add(node)
    if (source.translation) node.position.fromArray(source.translation)
    if (source.rotation) node.quaternion.fromArray(source.rotation)
    if (source.scale) node.scale.fromArray(source.scale)
    if (source.matrix) new T.Matrix4().fromArray(source.matrix).decompose(node.position,node.quaternion,node.scale)
    assert.equal(node.scale.distanceTo(new T.Vector3(1,1,1)),0)
    const box = new T.Box3()
    for (const part of doc.meshes[source.mesh].primitives) {
      const a = doc.accessors[part.attributes.POSITION]
      box.expandByPoint(new T.Vector3(...a.min))
      box.expandByPoint(new T.Vector3(...a.max))
    }
    boxes.set(name,box)
    byName.set(name,node)
    for (const child of source.children ?? []) attach(child,node)
  }
  for (const index of doc.scenes[doc.scene??0].nodes) attach(index,model)
  assert.equal(byName.size,count)
  const set = assembly(model)
  assert.equal(set.count,count)
  set(0)
  const original = new Map([...byName].map(([k,v])=>[k,v.matrixWorld.clone()]))
  const pos = name => byName.get(name).getWorldPosition(new T.Vector3())
  const rest = name => new T.Vector3().setFromMatrixPosition(original.get(name))
  set(1)
  const expanded = []
  for (const [key,box] of boxes) {
    const moved = box.clone().applyMatrix4(byName.get(key).matrixWorld)
    for (const [other,b] of expanded) assert(!moved.intersectsBox(b),key+' 展开时碰到 '+other)
    expanded.push([key,moved])
  }
  set(2)
  const degrees = T.MathUtils.radToDeg
  assert(Math.abs(degrees(byName.get('Chassis').rotation.y)+10)<1e-6)
  for (const s of ['.L','.R']) {
    const isVulture = byName.has('Rack.L')
    const isThor = byName.has('Tower')
    if (isThor) {
      assert(Math.abs(degrees(byName.get('Tower').rotation.x)+7)<1e-6)
      assert(Math.abs(degrees(byName.get('Pod'+s).rotation.x)-(s==='.L' ? -5 : 2))<1e-6)
      const single = count === 40 && !byName.has('MuzzleTower') && s === '.L'
      if (byName.has('MuzzleTower')) assert(byName.get('MuzzleTower').parent === byName.get('Tower'))
      assert.equal(byName.has('MuzzleLow'+s), !single)
      const tubes = single ? ['MuzzleHigh'] : ['MuzzleHigh','MuzzleLow']
      for (const key of tubes) assert(byName.get(key+s).parent===byName.get('Pod'+s))
    }
    const isCatapult = !isThor && byName.has('Jet.L') && byName.has('MuzzleHigh.L')
    if (isCatapult) {
      assert(Math.abs(degrees(byName.get('Pod'+s).rotation.x)-(s==='.L' ? -8 : 4))<1e-6)
      for (const key of ['MuzzleHigh', 'MuzzleLow']) assert(byName.get(key+s).parent===byName.get('Chassis'))
    }
    const isAtlas = byName.has('ChestPod'+s)
    if (isAtlas) {
      assert(byName.get('ChestPod'+s).parent === byName.get('Chassis'))
      assert(byName.get('MuzzleChest'+s).parent === byName.get('ChestPod'+s))
      for (const key of ['MuzzleHigh','MuzzleLow']) assert(byName.get(key+s).parent === byName.get('Pod'+s))
      assert(Math.abs(degrees(byName.get('Pod'+s).rotation.x) - (s==='.L' ? -7 : 5))<1e-6)
    }
    const expected = (isThor || isAtlas) ? (s==='.L' ? [-4,-7,11,-4] : [3,5,-5,0]) : isCatapult ? (s==='.L' ? [0,-4,6,-2] : [0,8,-6,-2]) : isVulture ? (s==='.L' ? [-.75,-4,6,-2] : [.75,8,-6,-2]) : s==='.L' ? [-12,-10,12,-2] : [8,9,-7,-2]
    for (const [i,key] of ['Shoulder','Thigh','Shin','Foot'].entries())
      assert(Math.abs(degrees(byName.get(key+s).rotation.x)-expected[i])<1e-6)
    if (isVulture) {
      assert(Math.abs(degrees(byName.get('Pod'+s).rotation.x)-(s==='.L' ? -7.5 : 6))<1e-6)
      assert(byName.get('Rack'+s).rotation.x===0)
      if (byName.has('MuzzleHigh'+s) && !byName.has('RingAux')) {
        assert(byName.get('MuzzleHigh'+s).parent===byName.get('Pod'+s))
        const cheek = byName.get('MuzzleCheek'+s)
        if (cheek) assert(cheek.parent===byName.get('Chassis'))
        assert(byName.get('MuzzleLow'+s).parent===byName.get(cheek ? 'Pod'+s : 'Chassis'))
      }
    }
    for (const prefix of byName.has('AnkleCylinder'+s) ? ['', 'Ankle'] : ['']) {
      for (const [body,start,end] of [['Cylinder','UpperPin','LowerPin'], ['Piston','LowerPin','UpperPin']]) {
        const axis = rest(prefix+end+s).sub(rest(prefix+start+s)).normalize()
        const transform = byName.get(prefix+body+s).matrixWorld.clone().multiply(original.get(prefix+body+s).clone().invert())
        axis.transformDirection(transform)
        assert(pos(prefix+body+s).distanceTo(pos(prefix+start+s))<1e-6,body+s+' 脱销')
        assert(axis.distanceTo(pos(prefix+end+s).sub(pos(prefix+start+s)).normalize())<1e-6,body+s+' 未对准')
      }
      const current = pos(prefix+'UpperPin'+s).distanceTo(pos(prefix+'LowerPin'+s))
      const initial = rest(prefix+'UpperPin'+s).distanceTo(rest(prefix+'LowerPin'+s))
      const [minimum, maximum] = (isThor || isAtlas) ? [.58, 1.15] : (isVulture || isCatapult) ? [.60, 1.16] : [.655, 1.215]
      assert(current > minimum*initial && current < maximum*initial, s+' 活塞超出行程')
    }
  }
  set(0)
  for (const [key,m] of original) assert(byName.get(key).matrixWorld.equals(m),key+' 复位漂移')
  console.log(count, '件展开包围盒互不相交，试姿角度、销轴、缸杆轴线和行程、复位全部通过。')
}
