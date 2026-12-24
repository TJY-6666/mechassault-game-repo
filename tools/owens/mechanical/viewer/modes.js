// glTF +Y 朝上，+Z 朝前，+X 指向机体左侧。以下为整机坐标系的位移，以母版单位的千分之一计。
import * as T from 'three'

const original = {
  Pelvis: [0, 0, 0], Turntable: [0, 79, 0], Chassis: [0, 163, 0], Roof: [0, 305, 0],
  ShoulderAxle: [113, 163, 0], Shoulder: [222, 163, 0], Pod: [310, 163, 0],
  HexLow: [338, 593, 124], RingLow: [290, 596, 124], RingMiddle: [314, 631, 124],
  RingHigh: [290, 667, 124], HexHigh: [338, 670, 124],
  HipAxle: [25, -81, 0], Thigh: [196, -81, 0], KneeAxle: [196, -231, 0],
  Shin: [196, -335, 0], AnkleAxle: [196, -422, 0], Foot: [196, -560, 0],
  UpperPin: [-79, -135, 87], Cylinder: [-79, -215, 87],
  Piston: [-79, -320, 87], LowerPin: [-79, -397, 87],
}
// Whole-body offsets. Keep the two suspended barrel groups separate from the hip disks.
const cougar = {
  Pelvis: [0, 0, 0], Turntable: [0, 89, 0], Chassis: [0, 187, 0], Roof: [0, 383, 0],
  Jet: [0, 232, -310], ShoulderAxle: [119, 187, 0], Shoulder: [242, 187, 0],
  ElbowAxle: [330, 154, 0], Pod: [402, 93, 0], WristAxle: [405, -8, 0],
  Cradle: [369, -154, 0], MuzzleHigh: [329, -75, 206], MuzzleLow: [329, -212, 206],
  HipAxle: [32, -96, 0], Thigh: [198, -103, 0], KneeAxle: [198, -269, 0],
  Shin: [198, -386, 0], AnkleAxle: [198, -523, 0], Foot: [198, -656, 0],
  UpperPin: [-73, -168, 151], Cylinder: [-73, -252, 151],
  Piston: [-73, -367, 151], LowerPin: [-73, -447, 151]
}
const pitch = {Shoulder: [-12, 8], Thigh: [-10, 9], Shin: [12, -7], Foot: [-2, -2]}
const point = node => node.getWorldPosition(new T.Vector3())
const rotation = node => node.getWorldQuaternion(new T.Quaternion())

export function assembly(model) {
  let isCougar = false
  model.traverse(node => { if(node.userData.name === 'Cradle.L') isCougar = true })
  const spread = isCougar ? cougar : original
  const parts = new Map()
  model.traverse(node => {
    const name = node.userData.name
    if (!name) return
    const [key, side] = name.split('.')
    if (!Object.hasOwn(spread, key)) return
    if (parts.has(name)) throw Error('零件重名 ' + name)
    parts.set(name, {node, key, right:side==='R', position:node.position.clone(), quaternion:node.quaternion.clone()})
  })
  const get = name => {
    if (!parts.has(name)) throw Error('缺少零件 ' + name)
    return parts.get(name).node
  }
  for (const key of Object.keys(spread)) {
    if (['Chassis', 'Pelvis', 'Roof', 'Turntable', 'Jet'].includes(key)) get(key)
    else { get(key + '.L'); get(key + '.R') }
  }
  if (parts.size !== (isCougar ? 41 : 40)) throw Error('机械拆件数量错误')
  // 预存缸、杆各自局部坐标系中的轴向。试姿时由新销轴中心求解，保留两段原长。
  const rods = []
  for (const side of ['.L', '.R']) {
    const upper = get('UpperPin'+side), lower = get('LowerPin'+side)
    for (const [node, start, end] of [
      [get('Cylinder'+side), upper, lower], [get('Piston'+side), lower, upper]
    ]) {
      const axis = point(end).sub(point(start)).normalize().applyQuaternion(rotation(node).invert())
      rods.push({node, start, end, axis})
    }
  }
  const pose = id => {
    const moves = new Map()
    for (const {node, key, right, position, quaternion} of parts.values()) {
      node.position.copy(position)
      node.quaternion.copy(quaternion)
      if (id === 1) {
        const [x, y, z] = spread[key]
        moves.set(node, new T.Vector3(right ? -x : x, y, z).multiplyScalar(.001))
      } else if (id === 2) {
        if (key==='Chassis') node.rotateY(T.MathUtils.degToRad(-10))
        if (isCougar && key==='Pod') node.rotateX(T.MathUtils.degToRad(right ? -7 : 9))
        if (isCougar && key==='Cradle') node.rotateX(T.MathUtils.degToRad(right ? 4 : -5))
        if (pitch[key]) node.rotateX(T.MathUtils.degToRad(pitch[key][right ? 1 : 0]))
      }
    }
    // 扣除父件已有的整机位移，避免按层级重复展开。
    for (const [node, move] of moves) {
      const local = move.clone().sub(moves.get(node.parent) ?? new T.Vector3())
      node.position.add(local.applyQuaternion(rotation(node.parent).invert()))
    }
    if (id === 2) {
      for (const {node, start, end, axis} of rods) {
        const goal = point(end).sub(point(start)).normalize().applyQuaternion(rotation(node.parent).invert())
        const now = axis.clone().applyQuaternion(node.quaternion)
        node.quaternion.premultiply(new T.Quaternion().setFromUnitVectors(now, goal))
      }
    }
    model.updateWorldMatrix(true, true)
  }
  pose.count = parts.size
  return pose
}

export function installModes(model, refresh) {
  const pose = assembly(model)
  const buttons = document.querySelectorAll('[data-mode]')
  function set(id) {
    pose(id)
    for (const button of buttons) button.setAttribute('aria-pressed', String(+button.dataset.mode === id))
    document.querySelector('#modelTag').textContent = [`组装 · ${pose.count} 件`, `拆件 · ${pose.count} 件`, '试姿 · 液压联动'][id]
    refresh(id)
  }
  for (const button of buttons) button.addEventListener('click', () => set(+button.dataset.mode))
  window.addEventListener('keydown', e => {
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return
    const id = ['KeyA', 'KeyE', 'KeyP'].indexOf(e.code)
    if (id >= 0) set(id)
  })
}
