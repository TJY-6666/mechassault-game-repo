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
// Uziel carries its barrels at the ends of lateral struts and has two rear vents.
const uziel = {
  Pelvis:[0,0,0], Turntable:[0,99,0], Chassis:[0,210,0], Roof:[0,460,0],
  Engine:[0,235,-306], Jet:[147,190,-323], ShoulderAxle:[135,210,0], Shoulder:[233,210,0],
  ElbowAxle:[358,210,0], Pod:[459,210,0], Muzzle:[459,210,190],
  HipAxle:[71,-127,0], Thigh:[190,-140,0], KneeAxle:[195,-293,0],
  Shin:[194,-407,0], AnkleAxle:[192,-558,0], Foot:[194,-689,0],
  UpperPin:[-105,-190,150], Cylinder:[-105,-301,150],
  Piston:[-105,-424,150], LowerPin:[-105,-552,150],
  AnkleUpperPin:[-242,-270,324], AnkleCylinder:[-242,-345,324],
  AnklePiston:[-242,-462,324], AnkleLowerPin:[-242,-560,324]
}
// Vulture has high shoulder racks fixed to the torso and separate paired arm tubes.
const vulture = {
  Pelvis:[0,0,0], Turntable:[0,104,0], Chassis:[0,223,0], Roof:[0,475,152],
  Engine:[0,250,-368], RingAux:[0,133,410], Rack:[122,341,382],
  ShoulderAxle:[186,223,0], Shoulder:[320,220,0], ElbowAxle:[425,212,0],
  Pod:[545,204,0], MuzzleHigh:[547,290,221], MuzzleLow:[547,134,221],
  HipAxle:[75,-132,0], Thigh:[231,-150,0], KneeAxle:[231,-305,0],
  Shin:[231,-410,0], AnkleAxle:[231,-521,0], Foot:[231,-637,0],
  UpperPin:[-110,-208,122], Cylinder:[-110,-308,122],
  Piston:[-110,-428,122], LowerPin:[-110,-545,122]
}
// The Mad Dog shares the rack pivots but has one long tube on each side.
const madDog = {
  Pelvis:[0,0,0], Turntable:[0,104,0], Chassis:[0,232,0], Roof:[0,503,163],
  Engine:[0,250,-400], RingAux:[0,123,456], Rack:[192,357,405],
  ShoulderAxle:[186,223,0], Shoulder:[320,220,0], ElbowAxle:[425,212,0],
  Pod:[565,204,0], Muzzle:[565,204,245],
  HipAxle:[75,-132,0], Thigh:[231,-150,0], KneeAxle:[231,-305,0],
  Shin:[231,-410,0], AnkleAxle:[231,-521,0], Foot:[231,-637,0],
  UpperPin:[-110,-208,122], Cylinder:[-110,-308,122],
  Piston:[-110,-428,122], LowerPin:[-110,-545,122]
}
// The twin pods pitch independently. All four muzzle groups belong to the nose.
const catapult = {
  Pelvis:[0,0,0], Turntable:[0,87,0], Chassis:[0,277,0], Roof:[0,500,125],
  Engine:[0,250,-384], Jet:[190,90,-324], ShoulderAxle:[184,228,0],
  Shoulder:[313,230,0], ElbowAxle:[462,231,0], Pod:[602,280,0],
  MuzzleHigh:[98,283,217], MuzzleLow:[126,158,217],
  HipAxle:[77,-132,0], Thigh:[234,-150,0], KneeAxle:[234,-305,0],
  Shin:[234,-420,0], AnkleAxle:[234,-554,0], Foot:[234,-683,0],
  UpperPin:[-205,-194,155], Cylinder:[-205,-297,155],
  Piston:[-205,-425,155], LowerPin:[-205,-536,155]
}
// A single upper drum pivots above the left shoulder. The forearms carry
// their own emitters, unlike the lower tubes on the Catapult hull.
const thor = {
  Pelvis:[0,0,0], Turntable:[0,93,0], Chassis:[0,238,0], Roof:[-85,454,135],
  Engine:[0,254,-337], Jet:[204,88,-334], TowerAxle:[196,413,0], Tower:[134,539,0],
  ShoulderAxle:[144,230,0], Shoulder:[305,235,0], ElbowAxle:[442,210,0],
  Pod:[580,220,0], MuzzleHigh:[552,283,219], MuzzleLow:[552,140,219],
  HipAxle:[99,-131,0], Thigh:[260,-179,0], KneeAxle:[249,-356,0],
  Shin:[248,-469,0], AnkleAxle:[247,-616,0], Foot:[247,-717,0],
  UpperPin:[-116,-207,114], Cylinder:[-116,-327,114],
  Piston:[-116,-469,114], LowerPin:[-116,-573,114]
}

const pitch = {Shoulder: [-12, 8], Thigh: [-10, 9], Shin: [12, -7], Foot: [-2, -2]}
const point = node => node.getWorldPosition(new T.Vector3())
const rotation = node => node.getWorldQuaternion(new T.Quaternion())

export function assembly(model) {
  const labels = new Set()
  model.traverse(node => labels.add(node.userData.name))
  const isCougar = labels.has('Cradle.L'), isUziel = labels.has('AnkleCylinder.L')
  const isVulture = labels.has('Rack.L')
  const rightGun = labels.has("MuzzleTower")
  const isThor = labels.has('Tower')
  const singleLeft = isThor && !labels.has('MuzzleLow.L')
  const isCatapult = !isThor && labels.has('Jet.L') && labels.has('MuzzleHigh.L')
  const isMadDog = isVulture && labels.has('Muzzle.L')
  const isMadCat = isVulture && !isMadDog && !labels.has('RingAux')
  const isBelial = isUziel && labels.has('Vent.L')
  const details = labels.has('RingAux') ? {RingBrow:[90,356,274],RingAux:[labels.has('Jet.L') ? 459 : -459,42,186]} : {}
  const {RingAux, ...paired} = vulture
  const madCat = {...paired, Rack:[227,469,357], MuzzleHigh:[580,107,352], MuzzleLow:[194,176,440]}
  const isTimberWolf = labels.has('MuzzleCheek.L')
  const timberWolf = {...madCat, MuzzleHigh:[580,202,352], MuzzleLow:[580,61,352], MuzzleCheek:madCat.MuzzleLow}
  const isAtlas = labels.has('ChestPod.L')
  const {Rack, ...arms} = paired
  const atlas = {
    ...arms, ChestPod:[174,282,403], MuzzleChest:[174,157,546],
    Roof:[0,512,71], MuzzleHigh:[610,304,347], MuzzleLow:[610,153,347],
    Shoulder:[350,252,0], Pod:[656,189,0], ElbowAxle:[493,230,0]
  }
  const cannon = {...thor, Tower:[-265,560,0], TowerAxle:[-190,378,0],
    MuzzleTower:[-265,610,420], Roof:[110,502,110], Pod:[665,200,0],
    MuzzleHigh:[660,338,345], MuzzleLow:[660,134,345]}
  delete cannon.Jet
  const spread = rightGun ? cannon : isAtlas ? atlas : isTimberWolf ? timberWolf : isMadCat ? madCat : isThor ? thor : isCatapult ? catapult : isMadDog ? madDog : isVulture ? vulture : isBelial
    ? {...uziel, ...details, Jet:[0,25,-358], Vent:[155,150,-369]}
    : isUziel ? {...uziel, ...details} : isCougar ? cougar : original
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
    if (['Chassis', 'Pelvis', 'Roof', 'Turntable', 'Engine', 'RingAux', 'Tower', 'TowerAxle', 'MuzzleTower'].includes(key) || (key==='Jet' && !isThor && !isCatapult && (!isUziel || isBelial))) get(key)
    else if (singleLeft && key === 'MuzzleLow') get('MuzzleLow.R')
    else { get(key + '.L'); get(key + '.R') }
  }
  if (parts.size !== (isThor ? ((rightGun || singleLeft) ? 40 : 41) : isCatapult ? 39 : (isTimberWolf || isAtlas) ? 41 : isMadCat ? 39 : isMadDog ? 38 : isBelial ? 49 : isUziel ? (labels.has('RingAux') ? 48 : 45) : isCougar ? 41 : 40)) throw Error('机械拆件数量错误')
  // 预存缸、杆各自局部坐标系中的轴向。试姿时由新销轴中心求解，保留两段原长。
  const rods = []
  for (const side of ['.L', '.R']) {
    for (const prefix of isUziel ? ['', 'Ankle'] : ['']) {
      const upper = get(prefix+'UpperPin'+side), lower = get(prefix+'LowerPin'+side)
      for (const [node, start, end] of [
        [get(prefix+'Cylinder'+side), upper, lower], [get(prefix+'Piston'+side), lower, upper]
      ]) {
        const axis = point(end).sub(point(start)).normalize().applyQuaternion(rotation(node).invert())
        rods.push({node, start, end, axis})
      }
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
        if (isThor || isAtlas) {
          const test = {Tower:[-7,-7], Shoulder:[-4,3], Pod:isAtlas ? [-7,5] : [-5,2], Thigh:[-7,5], Shin:[11,-5], Foot:[-4,0]}
          if (test[key]) node.rotateX(T.MathUtils.degToRad(test[key][right ? 1 : 0]))
          continue
        }
        if (isVulture && key==='Pod') node.rotateX(T.MathUtils.degToRad(right ? 6 : -7.5))
        if ((isCougar || isUziel) && key==='Pod') node.rotateX(T.MathUtils.degToRad(right ? -7 : 9))
        if (isCougar && key==='Cradle') node.rotateX(T.MathUtils.degToRad(right ? 4 : -5))
        if (isCatapult && key==='Shoulder') continue
        if (isCatapult && key==='Pod') node.rotateX(T.MathUtils.degToRad(right ? 4 : -8))
        if (isVulture && key==='Shoulder') node.rotateX(T.MathUtils.degToRad(right ? 0.75 : -0.75))
        else if ((isVulture || isCatapult) && key==='Shin') node.rotateX(T.MathUtils.degToRad(right ? -6 : 6))
        else if ((isVulture || isCatapult) && key==='Thigh') node.rotateX(T.MathUtils.degToRad(right ? 8 : -4))
        else if (pitch[key]) node.rotateX(T.MathUtils.degToRad(pitch[key][right ? 1 : 0]))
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
