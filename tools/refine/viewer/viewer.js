import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { studio } from './studio.js'

const assets = ASSETS, motion = MOTION
const $ = id => document.getElementById(id)
const variants = [...document.querySelectorAll('[data-asset]')]
const views = [...document.querySelectorAll('[data-view]')]
const cache = new Map()
// KitFox is authored in metres with a floor at zero. Fit its eight-metre
// walk to the same studio as the unit-height rigs without baking transforms.
const kitFox = motion.mech==='KitFox'
const ground = kitFox ? -.5 : motion.ground ?? -.5

// Each row is a tracking joint, bind-pose target, camera direction, and
// minimum vertical and horizontal framing. Tune individual rigs here.
function cameras(bones) {
  if (kitFox) {
    // The starting frame already has a full stride. Specify targets relative
    // to each moving part in its original metre coordinates.
    function detail(key,xyz,dir,height,width) {
      return [key,bones.get(key).localToWorld(new T.Vector3(...xyz)).toArray(),dir,height,width]
    }
    return {
      home:    [null,[0,-.055,0],[-.54,.21,1],1.49,1.12],
      chassis: detail('Cabin',[0,1.56,1.84],[.38,.15,1],.485,.545),
      arm:     detail('ForearmR',[0,-.65,1.33],[-.63,.23,1],.273,.289),
      tower:   detail('Cabin',[0,1.52,-1.52],[.44,.22,-1],.481,.546),
      leg:     detail('RamL',[.04,-.65,-.055],[1,.11,.51],.331,.33),
      left:    detail('ForearmL',[0,-.65,1.18],[.57,.2,1],.273,.278)
    }
  }
  if (motion.mech==='Ymir') return {
    home:    [null,[-.014,-.031,0],[-.47,.23,1],1.41,1.03],
    chassis: ['Chassis',[0,.192,.1],[.32,.27,1],.56,.52],
    arm:     ['PodR',[-.281,.063,.19],[-.43,.25,1],.32,.27],
    tower:   ['MuzzleTower',[-.175,.46,.102],[-.49,.34,1],.25,.225],
    leg:     ['CylinderL',[.155,-.224,-.062],[1,.15,-.55],.46,.35]
  }
  if (motion.mech==='Ragnarok') return {
    home:    [null,[-.014,-.031,0],[-.5,.235,1],1.41,1.03],
    chassis: ['Chassis',[0,.192,.1],[.32,.27,1],.56,.52],
    arm:     ['PodR',[-.284,.064,.192],[-.53,.25,1],.33,.28],
    tower:   ['MuzzleTower',[-.181,.473,.106],[-.54,.2,1],.26,.23],
    leg:     ['CylinderL',[.155,-.224,-.062],[1,.15,-.55],.46,.35],
    back:    ['Engine',[0,.158,-.186],[.36,.23,-1],.46,.47]
  }
  if (motion.mech==='Prometheus') return {
    home:    [null,[0,-.038,0],[-.53,.205,1],1.415,.975],
    chassis: ['Chassis',[0,.282,.075],[.2,.11,1],.425,.51],
    arm:     ['PodR',[-.267,.134,.14],[-.54,.24,1],.302,.33],
    tower:   ['Roof',[0,.454,.01],[-.45,.19,1],.239,.289],
    leg:     ['CylinderL',[.133,-.176,-.036],[1,.16,-.66],.51,.407],
    left:    ['PodL',[.267,.134,.14],[.57,.2,1],.302,.33]
  }
  if (motion.mech==='Atlas') return {
    home:    [null,[0,-.047,0],[-.48,.195,1],1.45,1.055],
    chassis: ['Chassis',[0,.287,.093],[.215,.105,1],.418,.52],
    arm:     ['PodR',[-.306,.151,.147],[-.498,.212,1],.331,.369],
    tower:   ['Roof',[0,.448,.025],[-.365,.115,1],.249,.295],
    leg:     ['CylinderL',[.155,-.141,-.054],[1,.135,-.625],.49,.425],
    left:    ['PodL',[.306,.151,.147],[.498,.212,1],.331,.369]
  }
  // Other motion rigs can have shoulder banks, arm banks or a single pod.
  // Scope the average to the chosen pod so a chest socket cannot pull the
  // arm camera away from its target.
  function socketBounds(bone) {
    const pivot = bones.get(bone)
    const sockets = new T.Box3()
    pivot.traverse(node=>{
      if (node.name.startsWith('Socket')) sockets.expandByPoint(node.getWorldPosition(new T.Vector3()))
    })
    return sockets
  }
  function center(bone) {
    const sockets = socketBounds(bone)
    if (sockets.isEmpty()) return bones.get(bone).getWorldPosition(new T.Vector3())
    return sockets.getCenter(new T.Vector3())
  }
  const leg = bones.has('CylinderL') ? 'CylinderL' : 'ShinL'
  const linkage = center(leg)
  if (leg==='CylinderL' && bones.has('PistonL')) linkage.lerp(center('PistonL'),.5)
  const pod = ['PodR','ShoulderR','PodL','ShoulderL'].find(key=>bones.has(key)) ?? 'Chassis'
  const chest = bones.get('Chassis').getWorldPosition(new T.Vector3())
  const rear = bones.get('Engine')?.getWorldPosition(new T.Vector3()) ??
    chest.clone().add(new T.Vector3(0,.13,-.14))
  // Uller predates the mech field in motion.json. Its shoulder vents
  // belong to Chassis, and only the right pod carries a long lower barrel.
  if (['SocketCamera','LinkR','RodR','UpperR','LowerR','UpperL','LowerL'].every(key=>bones.has(key))) {
    const cab = center('SocketCamera').lerp(chest,.14)
    const right = center('UpperR').lerp(center('LowerR'),.39)
    const left = center('UpperL').lerp(center('LowerL'),.5)
    return {
      home:    [null,[chest.x,ground+.449,-.05],[-.52,.218,1],1.47,1.14],
      chassis: ['Chassis',cab.toArray(),[.37,.14,1],.431,.469],
      arm:     ['PodR',right.toArray(),[-.69,.22,1],.254,.327],
      tower:   ['Chassis',[-.172,.407,-.148],[-.72,.22,1],.302,.283],
      leg:     [leg,linkage.toArray(),[1,.1,-.74],.366,.338],
      left:    ['PodL',left.toArray(),[.54,.18,1],.23,.248]
    }
  }
  // A pair of hexagonal openings spans the three round ports on each pod.
  // Keep the entire array in view while the two shoulders move independently.
  if (['HexLowR','HexHighR','RingMiddleR','PodR','PodL','Roof'].every(key=>bones.has(key))) {
    function podView(key) {
      const bounds = socketBounds(key)
      const aim = bounds.getCenter(new T.Vector3())
      const size = bounds.getSize(new T.Vector3())
      return [key,aim.toArray(),[Math.sign(aim.x)*.29,.14,1],size.y+.224,size.x+.235]
    }
    const light = center('Roof').add(new T.Vector3(0,.045,.069))
    return {
      home:    [null,[0,ground+.439,0],[-.46,.205,1],1.46,1.28],
      chassis: ['Chassis',[chest.x,chest.y+.124,chest.z+.159],[.31,.17,1],.429,.588],
      arm:     podView('PodR'),
      tower:   ['Roof',light.toArray(),[-.31,.2,1],.178,.212],
      leg:     [leg,linkage.toArray(),[1,.08,.76],.325,.344],
      left:    podView('PodL')
    }
  }
  // Early rigs mount both missile banks directly on the chassis.
  // Isolate the starboard sockets, excluding the opposite bank and wrists.
  if (bones.has('CradleR') && bones.has('Jet')) {
    const sockets = bones.get('Chassis').children
      .filter(node=>/^Socket[._]?Bank/.test(node.name))
      .map(node=>node.getWorldPosition(new T.Vector3()))
      .filter(point=>point.x<chest.x)
    if (sockets.length) {
      const grid = new T.Box3().setFromPoints(sockets)
      const bank = grid.getCenter(new T.Vector3())
      const size = grid.getSize(new T.Vector3())
      const barrels = center('CradleR').lerp(bones.get('CradleR').getWorldPosition(new T.Vector3()),.28)
      const jet = bones.get('Jet').getWorldPosition(new T.Vector3())
      return {
        home:    [null,[0,ground+.437,0],[-.46,.205,1],1.48,1.31],
        chassis: ['Chassis',[chest.x,bank.y-.01,bank.z+.044],[.29,.17,1],.48,.54],
        arm:     ['CradleR',barrels.toArray(),[-.58,.185,1],.238,.264],
        tower:   ['Chassis',bank.toArray(),[-.25,.16,1],Math.max(.18,size.y+.135),Math.max(.21,size.x+.135)],
        leg:     [leg,linkage.toArray(),[1,.09,-.79],.333,.326],
        back:    ['Jet',jet.toArray(),[.33,-.07,-1],.52,.77]
      }
    }
  }
  // Track the pod that carries the secondary gun, and measure the slope
  // of the roof bank from the top and bottom socket rows.
  const side = ['R','L'].find(s=>bones.has('Muzzle'+s) && bones.has('Pod'+s) &&
    bones.get('RingAux')?.parent===bones.get('Pod'+s))
  if (side && bones.has('Roof') && !socketBounds('Roof').isEmpty()) {
    const bank = center('Roof')
    const rows = bones.get('Roof').children.filter(node=>node.name.startsWith('Socket'))
      .map(node=>node.getWorldPosition(new T.Vector3())).sort((a,b)=>a.y-b.y)
    const slope = rows.length>1 ? (rows[0].z-rows.at(-1).z)/Math.max(.01,rows.at(-1).y-rows[0].y) : 0
    const barrels = center('Muzzle'+side).lerp(center('RingAux'),.62)
    const face = bank.clone().lerp(chest,.37)
    const ankle = bones.has('AnkleCylinderL') && bones.has('AnklePistonL')
    if (ankle) linkage.lerp(center('AnkleCylinderL').lerp(center('AnklePistonL'),.5),.5)
    return {
      home:    [null,[0,ground+.428,Math.max(0,chest.z)],[-.48,.21,1],1.47,1.33],
      chassis: ['Chassis',face.toArray(),[.34,.16,1],.514,.632],
      arm:     ['Pod'+side,barrels.toArray(),[Math.sign(barrels.x)*.72,.04,1],.218,.266],
      tower:   ['Roof',bank.toArray(),[-.21,.18+slope,1],.194,.24],
      leg:     [ankle?'ShinL':leg,linkage.toArray(),[1,.1,.66],.49,.419],
      back:    [bones.has('Engine')?'Engine':'Chassis',rear.toArray(),[.29,-.12,-1],.53,.508]
    }
  }
  // The central barrel and the sloped panel above it have separate sockets.
  // Exclude arm weapons when framing the four caps in the chassis.
  if (bones.has('RingAux') && bones.has('MuzzleR')) {
    const ring = center('RingAux')
    const caps = new T.Box3()
    for (const node of bones.get('Chassis').children)
      if (/^Socket[._]?Cap/.test(node.name)) caps.expandByPoint(node.getWorldPosition(new T.Vector3()))
    const nose = caps.isEmpty() ? ring.clone().lerp(chest,.28) : caps.getCenter(new T.Vector3()).lerp(ring,.24)
    const gun = center('MuzzleR').lerp(bones.get('MuzzleR').getWorldPosition(new T.Vector3()),.35)
    return {
      home:    [null,[0,ground+.455,0],[-.61,.225,1],1.46,1.05],
      chassis: ['Chassis',nose.toArray(),[.45,.42,1],.38,.42],
      arm:     ['MuzzleR',gun.toArray(),[-.68,.245,1],.183,.23],
      tower:   ['RingAux',ring.toArray(),[.39,.18,1],.136,.168],
      leg:     [leg,linkage.toArray(),[.86,.08,1],.263,.26],
      back:    [bones.has('Engine')?'Engine':'Chassis',rear.toArray(),[.42,.26,-1],.52,.63]
    }
  }
  // A separate missile rack sits above and behind the arm guns. Frame its
  // socket grid from the outboard side so the cockpit stays clear of it.
  const rack = ['RackR','RackL','Tower'].find(key=>bones.has(key) && !socketBounds(key).isEmpty())
  if (rack) {
    const grid = socketBounds(rack)
    const size = grid.getSize(new T.Vector3())
    const bank = grid.getCenter(new T.Vector3())
    const guns = center(pod).lerp(bones.get(pod).getWorldPosition(new T.Vector3()),.13)
    const roof = bones.get('Roof')?.getWorldPosition(new T.Vector3())
    if (pod==='PodR' && bones.has('RingAux') && bones.has('MuzzleHighR') && bones.has('MuzzleLowR')) {
      const ring = center('RingAux')
      const cab = roof ? ring.clone().lerp(roof,.4) : chest.clone().lerp(ring,.7)
      // The barrels project well beyond the pod. Track their length from
      // the breeches to their socket plane, independently of the pod pivot.
      const breech = bones.get('MuzzleHighR').getWorldPosition(new T.Vector3())
        .lerp(bones.get('MuzzleLowR').getWorldPosition(new T.Vector3()),.5)
      const barrels = breech.lerp(center('PodR'),.65)
      const port = socketBounds('RackL').getCenter(new T.Vector3())
      return {
        home:    [null,[0,ground+.45,0],[-.53,.2,1],1.51,1.25],
        chassis: ['Chassis',cab.toArray(),[.49,.25,1],.46,.51],
        arm:     ['PodR',barrels.toArray(),[-.77,.19,1],.216,.292],
        tower:   [rack,bank.toArray(),[-.135,.19,1],size.y+.124,size.x+.137],
        left:    ['RackL',port.toArray(),[.135,.19,1],size.y+.124,size.x+.137],
        leg:     [leg,linkage.toArray(),[.86,.1,1],.26,.27],
        ring:    ['RingAux',ring.toArray(),[.55,.08,1],.178,.193]
      }
    }
    if (rack==='Tower') {
      // The roof locates an offset cab opposite the single launcher.
      const cab = roof ?? chest.clone().add(new T.Vector3(0,.23,0))
      return {
        home:    [null,[0,ground+.45,0],[-.49,.21,1],1.46,1.01],
        chassis: ['Chassis',[cab.x*.8,cab.y-.014,cab.z+.025],[Math.sign(cab.x)*.42,.32,1],.32,.35],
        arm:     [pod,guns.toArray(),[Math.sign(guns.x)*.49,.22,1],.26,.31],
        tower:   [rack,bank.toArray(),[Math.sign(bank.x)*.35,.16,1],Math.max(.235,size.y+.18),Math.max(.255,size.x+.2)],
        leg:     [leg,linkage.toArray(),[1,.13,-.54],.376,.34],
        back:    [bones.has('Engine')?'Engine':'Chassis',rear.toArray(),[.35,.11,-1],.48,.49]
      }
    }
    // The paired racks have their own pivots. Aim almost square on to
    // keep the inboard corners clear of the canopy in both variants.
    function rackView(key, bounds) {
      const aim = bounds.getCenter(new T.Vector3())
      const span = bounds.getSize(new T.Vector3())
      return [key,aim.toArray(),[Math.sign(aim.x)*.145,.11,1],
        Math.max(.26,span.y+.18),Math.max(.28,span.x+.2)]
    }
    const cockpitY = roof ? T.MathUtils.lerp(chest.y,roof.y,.61) : chest.y+.17
    const left = rack==='RackR' && bones.has('RackL') && socketBounds('RackL')
    return {
      home:    [null,[0,ground+.445,0],[-.51,.215,1],1.47,1.06],
      chassis: ['Chassis',[chest.x,cockpitY,chest.z+.2],[.28,.13,1],.385,.405],
      arm:     [pod,guns.toArray(),[Math.sign(guns.x)*.54,.24,1],.29,.32],
      tower:   rackView(rack,grid),
      leg:     [leg,linkage.toArray(),[1,.13,-.67],.48,.36],
      back:    [bones.has('Engine')?'Engine':'Chassis',rear.toArray(),[.36,.23,-1],.49,.5],
      ...(left && !left.isEmpty() ? {left:rackView('RackL',left)} : {})
    }
  }
  // Twin pod banks with independently mounted guns below the canopy.
  const muzzles = ['MuzzleHighL','MuzzleHighR','MuzzleLowL','MuzzleLowR']
  if (muzzles.every(key=>bones.has(key)) && ['PodL','PodR'].every(key=>
    bones.get(key)?.children.some(node=>/^Socket[._]?Bank/.test(node.name)))) {
    function bankView(key) {
      const bounds = socketBounds(key)
      const bank = bounds.getCenter(new T.Vector3())
      const size = bounds.getSize(new T.Vector3())
      return [key,bank.toArray(),[Math.sign(bank.x)*.31,.17,1],
        Math.max(.29,size.y+.193),Math.max(.31,size.x+.20)]
    }
    const guns = new T.Box3().setFromPoints(muzzles.map(center))
    const aim = guns.getCenter(new T.Vector3())
    const roof = bones.get('Roof')?.getWorldPosition(new T.Vector3())
    const cab = roof ? aim.clone().lerp(roof,.41) : chest.clone().lerp(aim,.6)
    return {
      home:    [null,[0,ground+.435,0],[-.46,.21,1],1.51,1.13],
      chassis: ['Chassis',cab.toArray(),[.29,.19,1],.51,.565],
      arm:     ['Chassis',aim.toArray(),[-.3,.12,1],.317,guns.getSize(new T.Vector3()).x+.16],
      tower:   bankView('PodR'),
      leg:     [leg,linkage.toArray(),[1,.12,-.64],.327,.34],
      left:    bankView('PodL')
    }
  }
  return {
    // Give the longest muzzles and forward toes room above the playback bar.
    home:    [null,[0,ground+.435,0],[-.47,.23,1],1.5,1.34],
    chassis: ['Chassis',[chest.x,chest.y+.13,chest.z+.15],[.32,.27,1],.65,.66],
    arm:     [pod,center(pod).toArray(),[-.43,.25,1],.46,.45],
    tower:   [bones.has('Engine')?'Engine':'Chassis',rear.toArray(),[.49,.34,-1],.66,.74],
    leg:     [leg,linkage.toArray(),[1,.15,-.55],.55,.47]
  }
}

async function load(asset) {
  const bytes = new Uint8Array(asset.size)
  let offset = 0, received = 0
  async function worker() {
    while (offset < bytes.length) {
      const start = offset
      offset += asset.chunk
      const path = asset.prefix+'-'+(start/asset.chunk)+'.bin'
      const res = await fetch(path)
      if (!res.ok) throw Error('模型分块请求失败 ' + res.status)
      const part = new Uint8Array(await res.arrayBuffer())
      if (part.length!==Math.min(asset.size-start, asset.chunk)) throw Error('模型下载不完整')
      bytes.set(part,start)
      received += part.length
      $('progress').value = received / bytes.length
      $('loading').textContent = '正在加载 ' + Math.round(received/bytes.length*100) + '%'
    }
  }
  await Promise.all(Array.from({length:4},worker))
  $('loading').textContent = '正在准备贴图与动作'
  const {scene:model,animations,parser} = await new GLTFLoader().parseAsync(bytes.buffer,'')
  const mixer = new T.AnimationMixer(model)
  const actions = new Map(animations.map(clip=>[clip.name,mixer.clipAction(clip)]))
  for (const item of motion.clips) if (!actions.has(item.name)) throw Error('模型缺少动作 ' + item.name)
  const bones = new Map()
  let triangles = 0
  model.traverse(node=>{
    // Both KitFox variants animate rigid nodes. Exclude the extra objects
    // GLTFLoader creates for the individual primitives of each part.
    if (node.isBone) bones.set(node.name.replace(/[._]/g,''),node)
    else if (kitFox && parser.associations.get(node)?.nodes!=null)
      bones.set(node.userData.name.replace(/_/g,''),node)
    if (!node.isMesh) return
    node.castShadow = node.receiveShadow = true
    if (node.isSkinnedMesh) node.frustumCulled = false
    triangles += (node.geometry.index?.count ?? node.geometry.attributes.position.count)/3
  })
  if (kitFox) {
    model.scale.setScalar(1/8)
    model.position.y = ground
  }
  model.updateMatrixWorld(true)
  const root = bones.get(kitFox ? 'Travel' : 'Root')
  const origin = root.position.clone()
  const feet = []
  const {footX,footZ} = motion.soles ?? (bones.has('SocketCamera') && bones.has('RodR')
    ? {footX:[.18,-.162],footZ:[-.231,.146]} : {footX:[.16,-.16],footZ:[-.13,.09]})
  for (const [i,side] of ['L','R'].entries()) {
    const bone = bones.get('Foot'+side)
    if (!bone) continue
    if (kitFox) {
      for (const z of [-.96,.16,1.32]) feet.push({bone,local:new T.Vector3(0,-.81,z)})
      continue
    }
    for (const z of [footZ[0],(footZ[0]+footZ[1])/2,footZ[1]]) {
      feet.push({bone,local:bone.worldToLocal(new T.Vector3(footX[i],ground,z))})
    }
  }

  // Points in the bind pose move with their real joints, even when the body
  // twists or the shoulder turns. The inspection camera can still pan freely.
  const presets = cameras(bones)
  for (const [key,p] of Object.entries(presets)) {
    const bone = bones.get(p[0])
    const local = new T.Vector3(...p[1])
    if (bone) bone.worldToLocal(local)
    presets[key] = {bone,local,dir:new T.Vector3(...p[2]).normalize(),height:p[3],width:p[4]}
  }
  let current
  function pose(name,time) {
    const action = actions.get(name)
    if (current !== action) {
      current?.stop()
      current = action
      action.setLoop(T.LoopOnce,1)
      action.clampWhenFinished = true
      action.reset().play()
    }
    action.time = Math.min(time,action.getClip().duration)
    mixer.update(0)
    // Keep the tracked chassis over the plate. Retain bounce, recoil and yaw.
    model.position.x = (origin.x-root.position.x)*model.scale.x
    model.position.z = (origin.z-root.position.z)*model.scale.z
    model.updateMatrixWorld(true)
  }
  return {model,presets,pose,feet,triangles,asset,bytes}
}

function setupViews(presets) {
  const launcher = presets.tower.bone?.name
  if (presets.back || presets.left || presets.ring) {
    const twin = presets.left && (launcher?.startsWith('Pod') || launcher?.startsWith('Rack'))
    const spotlight = launcher==='Roof' && presets.arm.bone?.children.some(node=>node.name.startsWith('Hex'))
    if (kitFox) {
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = '座舱'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = '右臂'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = '背部'
    } else if (spotlight) {
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = '座舱'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = '右舱'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = '顶灯'
    } else if (launcher==='RingAux') {
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = '前甲'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = '臂炮'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = '副炮'
    } else if (twin) {
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = '座舱'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = launcher.startsWith('Rack') ? '臂炮' : '机炮'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = '右舱'
    } else if (launcher==='Tower' || launcher?.startsWith('Rack') || (presets.back && (launcher==='Roof' || launcher==='Chassis'))) {
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = '座舱'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = '臂炮'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = '导弹'
    } else if (presets.left) {
      const vents = launcher==='Chassis'
      views.find(b=>b.dataset.view==='chassis').lastChild.textContent = vents ? '座舱' : '胸甲'
      views.find(b=>b.dataset.view==='arm').lastChild.textContent = '右臂'
      views.find(b=>b.dataset.view==='tower').lastChild.textContent = vents ? '格栅' : '头甲'
    }
    for (const [key,label] of [['back','背部'],['ring','副炮'],['left',twin || spotlight ? '左舱' : '左臂']]) {
      if (!presets[key]) continue
      const extra = document.createElement('button')
      extra.dataset.view = key
      extra.innerHTML = '<b>0'+(views.length+1)+'</b>' + label
      $('cameras').append(extra)
      views.push(extra)
    }
  } else if (motion.mech!=='Ymir') {
    views.find(b=>b.dataset.view==='arm').lastChild.textContent = '挂舱'
    views.find(b=>b.dataset.view==='tower').lastChild.textContent = '背部'
  }
}

async function start() {
  const canvas = $('stage')
  const renderer = new T.WebGLRenderer({canvas,antialias:true,alpha:true})
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.03
  const {scene,updateFeet} = studio(renderer,ground)
  const camera = new T.PerspectiveCamera(25,1,.008,18)
  const controls = new OrbitControls(camera,canvas)
  controls.minDistance = .17
  controls.maxDistance = 8
  controls.rotateSpeed = .68
  controls.zoomSpeed = .94
  controls.zoomToCursor = true
  controls.autoRotateSpeed = 1.1

  let active, view='home', busy=false, frame=0
  let current = motion.clips.find(c=>c.name==='Idle') ?? motion.clips[0]
  let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches
  let dirty=true, previous=0
  const focus = new T.Vector3()
  const point = new T.Vector3()
  function tracking() {
    const {local,bone} = active.presets[view]
    point.copy(local)
    if (bone) point.applyMatrix4(bone.matrixWorld)
    return point
  }
  function spin(on) {
    controls.autoRotate = on
    $('spin').setAttribute('aria-pressed',on)
    dirty = true
  }
  controls.addEventListener('start',()=>spin(false))
  controls.addEventListener('change',()=>{dirty=true})
  function preset(key) {
    view = key
    spin(false)
    canvas.parentElement.classList.toggle('detail', key!=='home')
    views.forEach(el=>el.setAttribute('aria-pressed',el.dataset.view===key))
    if (!active) return
    const p = active.presets[view]
    const scale = innerHeight<=570 ? 1.11 : camera.aspect<.85 ? 1.12 : 1
    const height = Math.max(p.height*scale,p.width/camera.aspect)
    const distance = height/(2*Math.tan(T.MathUtils.degToRad(camera.fov/2)))
    controls.target.copy(focus.copy(tracking()))
    camera.position.copy(controls.target).addScaledVector(p.dir,distance)
    controls.update()
    dirty = true
  }
  function resize() {
    const w=canvas.clientWidth,h=canvas.clientHeight
    renderer.setPixelRatio(Math.min(devicePixelRatio,2,Math.sqrt(3_000_000/(w*h))))
    renderer.setSize(w,h,false)
    camera.aspect=w/h
    camera.updateProjectionMatrix()
    preset(view)
  }
  resize()
  window.addEventListener('resize',resize)
  function play(on) {
    playing = on
    $('glyph').setAttribute('d',on?'M5 4h5v16H5zM14 4h5v16h-5z':'M6 3l14 9-14 9z')
    $('play').setAttribute('aria-pressed',on)
    dirty = true
  }
  function select(name) {
    current = motion.clips.find(c=>c.name===name)
    $('clips').value = name
    $('seek').max = current.frames-1
    frame=0
    dirty=true
  }
  function seek(value) {
    play(false)
    frame = T.MathUtils.euclideanModulo(value,current.frames)
  }
  for (const {name,label} of motion.clips) $('clips').add(new Option(label,name))
  $('clips').onchange = e=>{select(e.target.value);play(true)}
  $('seek').oninput = e=>seek(Number(e.target.value))
  $('play').onclick = ()=>play(!playing)
  $('spin').onclick = ()=>spin(!controls.autoRotate)
  $('reset').onclick = ()=>preset('home')
  if (!document.fullscreenEnabled) $('expand').hidden=true
  $('expand').onclick = ()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
  $('save').onclick = ()=>{
    if (!active) return
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([active.bytes],{type:'model/gltf-binary'}))
    a.download=active.asset.filename
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),60000)
  }
  $('save').disabled = true
  // Share the same pose the inspector measured. Public frame numbers are
  // one-based, just like the timeline. Ignore unknown clips and frames.
  const query = new URLSearchParams(location.search)
  const clip = motion.clips.find(c=>c.name===query.get('clip'))
  select((clip || current).name)
  const requestedFrame = Number(query.get('frame'))
  if (clip && Number.isInteger(requestedFrame) && requestedFrame>=1 && requestedFrame<=current.frames)
    seek(requestedFrame-1)
  else play(playing)

  async function change(key) {
    if (busy || (active && active===cache.get(key))) return
    busy = true
    // Pause both motion and orbit when comparing the exact same frame.
    if (active) {play(false);spin(false)}
    variants.forEach(el=>el.disabled=true)
    $('progress').value = 0
    $('loading').textContent = '正在加载模型'
    $('status').hidden = false
    if (!cache.has(key)) cache.set(key,await load(assets[key]))
    const first = !active
    if (active) scene.remove(active.model)
    active = cache.get(key)
    scene.add(active.model)
    active.pose(current.name,frame/motion.fps)
    if (first) {
      setupViews(active.presets)
      views.forEach(el=>el.onclick=()=>preset(el.dataset.view))
      const requested = query.get('view')
      preset(views.some(el=>el.dataset.view===requested) ? requested : 'home')
    }
    $('stats').textContent = active.triangles.toLocaleString('en-US')+' 三角面　·　'+(active.asset.size/1e6).toFixed(1)+' MB'
    $('save').disabled = false
    variants.forEach(el=>{
      el.setAttribute('aria-pressed',el.dataset.asset===key)
      el.disabled=false
    })
    busy=false
    $('status').hidden=true
    dirty=true
  }

  variants.forEach(el=>el.onclick=()=>change(el.dataset.asset).catch(fail))
  window.addEventListener('keydown',e=>{
    if (e.altKey||e.ctrlKey||e.metaKey) return
    if (e.code==='KeyA') change('original').catch(fail)
    else if (e.code==='KeyB') change('refined').catch(fail)
    else if (e.target.matches('input,select')) return
    else if (e.code==='Space' && !e.target.matches('button')) play(!playing)
    else if (e.key==='ArrowLeft') seek(Math.floor(frame)-1)
    else if (e.key==='ArrowRight') seek(Math.floor(frame)+1)
    else if (e.code==='KeyR') preset('home')
    else if (e.key>='1'&&e.key<=String(views.length)) views[Number(e.key)-1]?.click()
    else return
    e.preventDefault()
  })
  await change('refined')
  const move = new T.Vector3()
  function draw(now) {
    const dt = previous?Math.min(.15,(now-previous)/1000):0
    previous = now
    if (!playing && !dirty && !controls.autoRotate) return
    // KitFox sample 61 closes the loop. Keep it available to the scrubber.
    if (playing) frame = (frame+dt*motion.fps)%(kitFox ? current.frames-1 : current.frames)
    active.pose(current.name,frame/motion.fps)
    updateFeet(active.feet)
    move.subVectors(tracking(),focus)
    camera.position.add(move)
    controls.target.add(move)
    focus.copy(point)
    controls.update(dt)
    const index = Math.floor(frame)
    $('seek').value = index
    $('seek').style.setProperty('--percent',index/(current.frames-1)*100+'%')
    $('time').textContent = (index+1)+' / '+current.frames
    renderer.render(scene,camera)
    dirty=false
  }
  renderer.setAnimationLoop(draw)
}

function fail(err) {
  console.error(err)
  $('status').hidden=false
  $('loading').textContent = '加载失败 · '+err.message
  $('progress').hidden=true
  $('retry').hidden=false
  $('retry').onclick = ()=>location.reload()
}
start().catch(fail)
