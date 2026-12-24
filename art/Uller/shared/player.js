import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const asset = MODEL_ASSET
export const $ = id => document.getElementById(id)
const canvas = $('view')
const overlay = $('overlay')
const stage = $('stage')
const timeline = $('timeline')

async function download(asset, label, message) {
  const bytes = new Uint8Array(asset.bytes)
  const embedded = $('inline')?.textContent
  if (embedded) {
    const raw = atob(embedded)
    if (raw.length !== bytes.length) throw Error('模型数据不完整')
    for (let i = 0; i < bytes.length; ++i) bytes[i] = raw.charCodeAt(i)
    $('inline').remove()
    return bytes
  }
  let offset = 0, received = 0
  async function worker() {
    while (offset < bytes.length) {
      const start = offset
      offset += asset.chunk
      const response = await fetch(asset.prefix + (start / asset.chunk) + '.bin')
      if (!response.ok) throw Error('HTTP ' + response.status)
      const data = new Uint8Array(await response.arrayBuffer())
      if (data.length !== Math.min(asset.chunk, bytes.length - start)) throw Error('缺少模型数据')
      bytes.set(data, start)
      received += data.length
      message.textContent = label + ' · ' + Math.floor(received / bytes.length * 100) + '%'
    }
  }
  await Promise.all(Array.from({length: 4}, worker))
  return bytes
}

// A world-space surface shared by all actions.
function runwayTexture(renderer, width, length) {
  const surface = document.createElement('canvas')
  const W = surface.width = 2048
  const H = surface.height = 1024
  const ctx = surface.getContext('2d')
  ctx.setTransform(W/width, 0, 0, H/length, W/2, 0)
  let seed = 4681
  const random = () => ((seed = Math.imul(1664525, seed) + 1013904223 >>> 0) / 4294967296)
  function rect(x,z,w,d,color) {
    ctx.fillStyle = color
    ctx.fillRect(x,z,w,d)
  }
  function line(x,z,u,v,color,weight) {
    ctx.strokeStyle = color
    ctx.lineWidth = weight
    ctx.beginPath()
    ctx.moveTo(x,z)
    ctx.lineTo(u,v)
    ctx.stroke()
  }
  function fastener(x,z) {
    for (const [radius,color] of [[.0085,'#939da1'],[.0075,'#242c33'],[.004,'#707b82']]) {
      ctx.fillStyle = color
      ctx.beginPath()
      ctx.arc(x,z,radius,0,Math.PI*2)
      ctx.fill()
    }
  }
  rect(-width/2,0,width,length,'#212931')
  for (let i = -4; i < 4; ++i) {
    const x = i*width/8, depth = length / 4
    for (let k = -1; k < 4; ++k) {
      const z = (k + (i&1)*.5)*depth
      const lightness = 35 + random()*5
      rect(x+.002,z+.002,width/8-.004,depth-.004,'hsl(208,9%,'+lightness+'%)')
      rect(x+.002,z+.002,width/8-.004,.0015,'#969c9d')
      rect(x+.002,z+.003,.0015,depth-.005,'#777e83')
      for (const a of [.018,width/8-.018]) {
        for (const b of [.018,depth-.018]) fastener(x+a,z+b)
      }
    }
  }
  for (const side of [-1,1]) {
    ctx.save()
    ctx.scale(side,1)
    // Recessed cable trench and ribbed sill along each side of the lane.
    rect(.55,0,.086,length,'#27323e')
    rect(.546,0,.006,length,'#9faeb9')
    rect(.626,0,.006,length,'#b6b8b4')
    rect(.445,0,.017,length,'#c99548')
    rect(.475,0,.003,length,'#d1cab4')
    for (let i = 0; i < 64; ++i) {
      const z = i*length/64
      rect(.558,z,.059,.006,'#586573')
      rect(.558,z,.059,.002,'#9aa9b3')
      const major = i%8 === 0
      rect(.429 - (major ? .054 : .013),z,major ? .054 : .013,major ? .01 : .003,'#d3d5cc')
      if (major) {
        rect(.558,z+.015,.063,.041,'#111923')
        rect(.564,z+.021,.051,.029,'#bdd9e5')
        rect(.641,z+.015,.106,.04,'#444d50')
        for (let j = 0; j < 4; ++j) line(.652+j*.023,z+.02,.668+j*.023,z+.05,'#c39857',.012)
      }
    }
    ctx.restore()
  }
  for (let i = 0; i < 4; ++i) {
    const z = (i+.32)*length/4
    for (const side of [-1,1]) line(.026*side,z,0,z+.021,'#c6ccca',.006)
    rect(-.003,z+.063,.006,.078,'#b6bcb7')
  }
  // Streaks, dark tire marks and fine pitting are baked once, not generated
  // per frame. Scuffs are duplicated across the texture wrap.
  for (let i = 0; i < 4600; ++i) {
    const x = (random()-.5)*width, z = random()*length
    const dx = (random()-.5)*.048, dz = random()**4*.16
    const weight = .00075 + random()**6*.006
    const ink = random() < .73 ? '#10151924' : '#c4b69b20'
    line(x,z,x+dx,z+dz,ink,weight)
    if (z+dz>length) line(x,z-length,x+dx,z+dz-length,ink,weight)
  }
  const pixels = ctx.getImageData(0,0,W,H)
  const data = pixels.data
  for (let i = 0; i < data.length; i += 4) {
    const noise = (random()+random()-1)*28 - (random()<.045 ? random()*65 : 0)
    data[i] += noise
    data[i+1] += noise
    data[i+2] += noise
  }
  ctx.putImageData(pixels,0,0)
  const map = new T.CanvasTexture(surface)
  map.flipY = false
  map.colorSpace = T.SRGBColorSpace
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.anisotropy = Math.min(4,renderer.capabilities.getMaxAnisotropy())
  return map
}

function addFloor(renderer, scene, feet, ground) {
  const width = 2.56, length = 1.392
  const map = runwayTexture(renderer,width,length)
  const surface = new T.PlaneGeometry(14,14)
  const {position,uv} = surface.attributes
  for (let i = 0; i < position.count; ++i) {
    uv.setXY(i, position.getX(i)/width + .5, -position.getY(i)/length)
  }
  const metal = new T.MeshStandardMaterial({
    map, metalness: .35, roughness: .68, color: 0x9caab7, transparent: true
  })
  // Keep contact darkening local to the specific heel/toe that is loaded.
  // The key light handles the moving projected shadow of the whole mech.
  metal.onBeforeCompile = shader => {
    shader.uniforms.groundY = {value:ground}
    shader.uniforms.sole = {value:feet.map(pin => pin.world)}
    shader.vertexShader = 'varying vec2 floorXZ;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nfloorXZ = vec2(position.x,-position.y);'
    )
    shader.fragmentShader = `
      varying vec2 floorXZ;
      uniform float groundY;
      uniform vec3 sole[4];
      float occlusion(vec3 pos) {
        vec2 d = (floorXZ - pos.xz) / vec2(.158,.134);
        float lift = smoothstep(.002,.047,pos.y - groundY);
        return exp(-dot(d,d) * (1.65 - .8*lift)) * (.9 - .62*lift) * (1. - smoothstep(.05,.21,pos.y-groundY));
      }
    ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
      float ao = max(max(occlusion(sole[0]),occlusion(sole[1])),max(occlusion(sole[2]),occlusion(sole[3])));
      float clearance = min(min(sole[0].y,sole[1].y),min(sole[2].y,sole[3].y)) - groundY;
      ao = max(ao,(.27 - .21 * smoothstep(.02,.21,clearance)) * exp(-dot(floorXZ,floorXZ)*9.));
      outgoingLight *= 1. - ao;
      diffuseColor.a *= 1. - smoothstep(.85,3.25,length(floorXZ));
      #include <opaque_fragment>
    `)
  }
  const floor = new T.Mesh(surface,metal)
  floor.rotation.x = -Math.PI/2
  floor.position.y = ground
  floor.receiveShadow = true
  scene.add(floor)
  return { map, width, length }
}

function makeStudio(renderer) {
  const scene = new T.Scene()
  const env = new RoomEnvironment()
  const pmrem = new T.PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(env, .04).texture
  scene.environmentIntensity = .76
  env.dispose()
  pmrem.dispose()
  scene.add(new T.HemisphereLight(0xdcedff, 0xabb6cc, .52))
  for (const [x,y,z,color,intensity] of [
    [-3,5,4,0xffedd8,2.7], [2,3,-2,0xb2d5ff,3.15],
    [3,-1,3,0xd4e7ff,.64], [-4,-1,-2,0x8fc1fa,.84]
  ]) {
    const light = new T.DirectionalLight(color, intensity)
    light.position.set(x,y,z)
    if (y === 5) {
      light.castShadow = true
      light.shadow.mapSize.set(1024,1024)
      Object.assign(light.shadow.camera,{left:-1,right:1,top:1,bottom:-1,near:4,far:10})
      light.shadow.camera.updateProjectionMatrix()
      light.shadow.normalBias = .001
      light.shadow.bias = -.00018
      light.shadow.radius = 2.5
    }
    scene.add(light)
  }
  return scene
}

// Use the positions of the actual animated skin joints. Exclude socket bones
// and the root control. Line widths stay legible as the camera zooms.
function makeOverlay(bones, camera) {
  const ctx = overlay.getContext('2d')
  const joints = new Map()
  const edges = []
  for (const [name,bone] of bones) {
    if (/^(Root|Socket|CTRL|Anchor)/.test(name)) continue
    const piston = /^(Rod|Link|(Ankle)?(Cylinder|Piston))/.test(name)
    const limb = /^(Thigh|Shin|Ankle|Foot|Cylinder|Piston)/.test(name) ? 'leg' : 'hydro'
    joints.set(bone, { point: new T.Vector3(), piston, limb, side: name.at(-1) })
    if (/^(Ankle)?Cylinder/.test(name)) continue
    // Rear barrel and sliding shaft pivot independently on the leg. Show
    // the physical linkage, not the separate parents of the two pins.
    const parent = /^(Ankle)?Piston/.test(name) ? bones.get(name.replace('Piston','Cylinder')) : bone.parent
    edges.push([parent,bone])
  }
  const cyan = '#73efff', gold = '#ffd385', edge = '#061322'
  const mark = ({ point, piston }) => {
    ctx.beginPath()
    ctx.arc(point.x, point.y, piston ? 5 : 3.5, 0, 2*Math.PI)
    ctx.fillStyle = piston ? gold : cyan
    ctx.strokeStyle = edge
    ctx.lineWidth = 2
    ctx.fill()
    ctx.stroke()
  }
  return (width, height, closeUp, side) => {
    ctx.clearRect(0, 0, width, height)
    for (const [bone,joint] of joints) {
      // In detail views, keep the far-side assembly out of the overlay.
      joint.visible = !closeUp || (joint.limb === closeUp && joint.side === side)
      if (!joint.visible) continue
      const { point } = joint
      point.setFromMatrixPosition(bone.matrixWorld).project(camera)
      point.x = (point.x + 1) * width / 2
      point.y = (1 - point.y) * height / 2
    }
    for (const [a,b] of edges) {
      const parent = joints.get(a), child = joints.get(b)
      if (!parent?.visible || !child.visible) continue
      ctx.beginPath()
      ctx.moveTo(parent.point.x, parent.point.y)
      ctx.lineTo(child.point.x, child.point.y)
      ctx.strokeStyle = edge
      ctx.lineWidth = 4
      ctx.stroke()
      ctx.strokeStyle = child.piston && parent.piston ? gold : cyan
      ctx.lineWidth = 2
      ctx.stroke()
    }
    for (const joint of joints.values()) if (joint.visible && !joint.piston) mark(joint)
    for (const joint of joints.values()) if (joint.visible && joint.piston) mark(joint)
  }
}

// Concatenate glTF clips at their root pivots. This uses the sampled root
// transforms rather than assuming either a zero bind pose or a straight path.
// Random-access sampling makes scrubbing identical to forward playback.
function makeSequence(model, root, animations, fps) {
  const mixer = new T.AnimationMixer(model)
  const actions = new Map(animations.map(clip => [clip.name, mixer.clipAction(clip)]))
  let active
  function sample(action, time) {
    if (active !== action) {
      active?.stop()
      active = action
      active.play()
    }
    // Zero delta samples the terminal key exactly, without wrapping.
    action.time = time
    mixer.update(0)
    root.updateMatrix()
  }
  root.updateMatrix()
  const bind = root.matrix.clone(), inverse = bind.clone().invert()
  const origin = new T.Vector3().setFromMatrixPosition(bind)
  const world = new T.Matrix4(), matrix = new T.Matrix4(), travel = new T.Vector3()
  const entries = []
  let duration, cycle, reverse, current
  function select(names) {
    entries.length = 0
    duration = 0
    current = null
    world.identity()
    cycle = new T.Matrix4()
    for (const name of names) {
      const action = actions.get(name)
      if (!action) throw Error('Missing clip ' + name)
      const length = action.getClip().duration
      const frames = Math.round(length * fps)
      sample(action,0)
      const base = cycle.clone().multiply(bind).multiply(root.matrix.clone().invert())
      entries.push({name, action, start:duration, frames, base})
      sample(action,length)
      cycle.copy(base).multiply(root.matrix).multiply(inverse)
      duration += frames
    }
    reverse = cycle.clone().invert()
    return duration
  }
  model.matrixAutoUpdate = false
  function pose(frame, onChange) {
    const index = entries.findLastIndex(entry => entry.start <= frame)
    const entry = entries[index]
    if (entry !== current) {
      current = entry
      onChange?.(entry.name, entries.length > 1 && entries[(index+1)%entries.length].name)
    }
    sample(entry.action,(frame-entry.start)/fps)
    model.matrix.multiplyMatrices(world,entry.base)
    matrix.multiplyMatrices(model.matrix,root.matrix)
    travel.setFromMatrixPosition(matrix).sub(origin)
    matrix.multiply(inverse)
    // Keep the depth buffer and shadow map near the origin. The camera
    // tracks horizontal translation exactly; floor UVs stay fixed in world
    // space. Leave yaw and height on the actual skeleton.
    model.matrix.elements[12] -= travel.x
    model.matrix.elements[14] -= travel.z
    model.matrixWorldNeedsUpdate = true
    model.updateMatrixWorld(true)
    return {travel, yaw:Math.atan2(matrix.elements[8],matrix.elements[10]), entry}
  }
  function advance(n) {
    const transform = n > 0 ? cycle : reverse
    for (let i=0;i<Math.abs(n);i++) world.multiply(transform)
  }
  return {select, pose, advance}
}

// Expose the film immediately, even while the full mesh is loading or if
// this browser cannot create a WebGL context.
function prepareFilm() {
  let controller
  // Pause the inspection at its exact sample. The film is only requested
  // after a click, and keeps its own playhead across close / reopen.
  const screen = $('screen'), movie = $('movie'), film = FILM_ASSET
  let resume = false, buffered
  async function showMovie() {
    if (!screen.open) {
      resume = controller?.playing() ?? true
      controller?.play(false)
      screen.showModal()
    }
    $('retryFilm').hidden = true
    try {
      if (!buffered) {
        buffered = download(film,'载入样片',$('loadingFilm')).then(data => {
          movie.src = URL.createObjectURL(new Blob([data],{type:'video/mp4'}))
          $('buffer').hidden = true
          movie.hidden = false
        })
      }
      await buffered
      if (screen.open) await movie.play()
    } catch (error) {
      // Native controls remain usable if browser autoplay is disabled.
      if (error.name === 'NotAllowedError' || error.name === 'AbortError') return
      buffered = undefined
      movie.hidden = true
      $('retryFilm').hidden = $('buffer').hidden = false
      $('loadingFilm').textContent = '样片载入失败'
    }
  }
  if (film) {
    $('film').hidden = false
    $('film').onclick = $('retryFilm').onclick = showMovie
    $('closeFilm').onclick = () => screen.close()
    screen.onclose = () => {
      movie.pause()
      controller?.play(resume)
    }
  }
  return player => {
    controller = player
    if (screen.open) controller.play(false)
  }
}

async function start({fps,init,change,tick,effect,jumpClearance,ground=-.501,footX=[.18,-.162],footZ=[-.15,.027],cameraViews={},armHydraulics=true}, connectFilm) {
  const renderer = new T.WebGLRenderer({ canvas, antialias:true, alpha:true })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.04
  const bytes = await download(asset,'载入模型',$('message'))
  $('message').textContent = '准备骨骼与贴图…'
  const { scene:model, animations } = await new GLTFLoader().parseAsync(bytes.buffer, '')
  const scene = makeStudio(renderer)
  scene.add(model)
  const bones = new Map()
  let skin
  model.traverse(node => {
    // GLTFLoader sanitizes periods in node names for AnimationMixer.
    if (node.isBone) bones.set(node.name.replace(/[._]/g, ''), node)
    if (node.isSkinnedMesh) {
      skin = node.skeleton
      node.frustumCulled = false
      node.castShadow = true
    }
  })
  const left = bones.get('FootL'), right = bones.get('FootR')
  const root = bones.get('Root')
  if (!skin || !root || !left || !right) throw Error('Incomplete mechanical skeleton')
  const sequence = makeSequence(model,root,animations,fps)
  const updateEffect = effect?.({scene,model,bones,skin,refresh})
  // Initialize the pin references once. Switching clips must not redefine them.
  sequence.select([animations[0].name])
  sequence.pose(0)
  // Track front and rear sole centers through the inverse bind, including
  // the slight roll at touchdown and lift-off. Use the same pins for shadows.
  const feet = [left,right].flatMap(bone => {
    const inverse = skin.boneInverses[skin.bones.indexOf(bone)]
    const x = footX[bone === left ? 0 : 1]
    return footZ.map(z => ({
      bone, local: new T.Vector3(x,ground,z).applyMatrix4(inverse), world: new T.Vector3()
    }))
  })
  // Distances use the exported pin centers. Normalize to the first frame
  // because the asset has no calibrated scale in meters.
  const trackers = {}
  const pairs = [['hydro','Link','Rod'], ['leg','Cylinder','Piston']]
  if (bones.has('AnkleCylinderL')) {
    pairs.push(['ankle','AnkleCylinder','AnklePiston'])
    const leg = document.querySelector('[data-view="leg"]')
    leg.textContent = '膝缸'
    const ankle = leg.cloneNode(false)
    ankle.dataset.view = 'ankle'
    ankle.textContent = '踝缸'
    leg.after(ankle)
  }
  for (const [key, from, to] of pairs) {
    if (!armHydraulics && key === 'hydro') continue
    trackers[key] = {}
    for (const side of ['L','R']) {
      const a = bones.get(from+side), b = bones.get(to+side)
      if (!a || !b) throw Error('Missing linkage '+key+side)
      const base = a.getWorldPosition(new T.Vector3()).distanceTo(b.getWorldPosition(new T.Vector3()))
      if (!base) throw Error('Zero length linkage '+key+side)
      trackers[key][side] = {a,b,base}
    }
  }
  const floor = addFloor(renderer,scene,feet,ground)
  const camera = new T.PerspectiveCamera(22,1,.015,26)
  const controls = new OrbitControls(camera,canvas)
  const drawOverlay = makeOverlay(bones,camera)
  controls.minDistance = .7
  controls.maxDistance = 6.5
  controls.rotateSpeed = .72
  controls.zoomToCursor = true
  const presets = {
    home: [2.62,.875,2.14], side: [3.45,.24,.02], back: [0,.57,-3.4],
    follow: [0,.88,-1.74], hydro: [3,.28,1.6], leg: [1.8,.3,-3], ankle: [3,.35,1.7], ...cameraViews
  }
  const buttons = document.querySelectorAll('[data-view]')
  let view, width, height, frames, names, time = 0, lastFrame = -1, stamp = 0, queued = 0
  let yaw = 0, rise = 0
  const up = new T.Vector3(0,1,0)
  let speed = 1, playing = true, side = 'L', ready = false

  function refresh() {
    if (!queued && !document.hidden) queued = requestAnimationFrame(render)
  }

  // Track the housing and pin midpoint in world space, retaining orbit and pan.
  const focus = new T.Vector3(), delta = new T.Vector3(), end = new T.Vector3()
  function linkage() {
    const {a,b,base} = trackers[view][side]
    delta.setFromMatrixPosition(a.matrixWorld)
    end.setFromMatrixPosition(b.matrixWorld)
    const change = Math.round((delta.distanceTo(end) / base - 1) * 1000) / 10
    const label = (change > 0 ? '+' : '') + change.toFixed(1) + '%'
    if ($('extension').textContent !== label) $('extension').textContent = label
    return delta.lerp(end,.5)
  }
  function preset(key) {
    view = key
    for (const b of buttons) b.setAttribute('aria-pressed', b.dataset.view === key)
    $('stroke').hidden = !trackers[view]
    for (const b of document.querySelectorAll('[data-side]')) b.setAttribute('aria-pressed', b.dataset.side === side)
    if (trackers[view]) controls.target.copy(focus.copy(linkage()))
    // Center the swept barrel envelope, including both traverse extremes.
    else if (view === 'home') controls.target.set(-.028,-.006,-.018)
    else if (view === 'side') controls.target.set(.01,0,.03)
    else if (view === 'follow') controls.target.set(.01,.035,.04)
    else controls.target.set(.017,0,-.067)
    camera.position.set(...presets[key])
    if (trackers[view] && side === 'R') camera.position.x *= -1
    if (view === 'follow' || trackers[view]) camera.position.applyAxisAngle(up,yaw)
    if (!trackers[view]) controls.target.y += rise
    camera.position.add(controls.target)
    camera.zoom = view === 'hydro' ? 4.7 : view === 'ankle' ? 3.5 : view === 'leg' ? 2.7 : view === 'follow' ? .46 : 1
    camera.updateProjectionMatrix()
    controls.update()
    refresh()
  }
  function move(frame) {
    sequence.advance(Math.floor(frame/frames))
    time = T.MathUtils.euclideanModulo(frame,frames)
  }
  function select(list) {
    names = list
    frames = sequence.select(names)
    timeline.max = frames - 1
    timeline.value = 0
    $('elapsed').textContent = '0.00'
    $('number').textContent = '01'
    $('duration').textContent = (frames/fps).toFixed(2)
    lastFrame = -1
    time = 0
    play(true)
  }
  function render(now) {
    queued = 0
    if (playing && stamp) move(time + (now - stamp) * speed * fps / 1000)
    stamp = now
    const {travel,yaw:heading,entry} = sequence.pose(time,change)
    updateEffect?.(entry,time-entry.start)
    floor.map.offset.set(travel.x / floor.width,travel.z / floor.length)
    for (const pin of feet) pin.world.copy(pin.local).applyMatrix4(pin.bone.matrixWorld)
    if (trackers[view]) {
      const motion = linkage().sub(focus)
      camera.position.add(motion)
      controls.target.add(motion)
      focus.add(motion)
    } else {
      const lift = travel.y * .72
      camera.position.y += lift - rise
      controls.target.y += lift - rise
    }
    rise = travel.y * .72
    if ((view === 'follow' || trackers[view]) && yaw !== heading) {
      camera.position.sub(controls.target).applyAxisAngle(up,heading - yaw).add(controls.target)
      camera.lookAt(controls.target)
    }
    yaw = heading
    const frame = Math.floor(time)
    if (frame !== lastFrame) {
      lastFrame = frame
      timeline.value = frame
      timeline.setAttribute('aria-valuetext','第 '+(frame+1)+' 帧')
      $('elapsed').textContent = (frame/fps).toFixed(2)
      $('number').textContent = String(frame - entry.start + 1).padStart(2,'0')
      tick?.(frame - entry.start,entry.frames)
    }
    renderer.render(scene,camera)
    if (!overlay.hidden) drawOverlay(width,height,trackers[view] && (view === 'ankle' ? 'leg' : view),side)
    if (!ready) {
      ready = true
      for (const item of document.querySelectorAll('button,input')) item.disabled = false
      $('status').hidden = $('poster').hidden = true
      $('hint').hidden = false
    }
    if (playing) refresh()
  }

  function resize() {
    width = Math.max(1,stage.clientWidth)
    height = Math.max(1,stage.clientHeight)
    const ratio = Math.min(window.devicePixelRatio,2,Math.sqrt(1950000/(width*height)))
    renderer.setPixelRatio(ratio)
    renderer.setSize(width,height,false)
    overlay.width = Math.round(width * ratio)
    overlay.height = Math.round(height * ratio)
    overlay.getContext('2d').setTransform(ratio,0,0,ratio,0,0)
    const headroom = height > 280 && width <= 840 ? 78 : 22
    const span = Math.max((jumpClearance ? 1.42 : 1.28)/Math.max(1,height-headroom), 1.16/width)
    camera.aspect = width/height
    camera.fov = T.MathUtils.radToDeg(2*Math.atan(span*height/(2*3.45)))
    camera.updateProjectionMatrix()
    refresh()
  }
  function play(on) {
    playing = on
    stamp = 0
    $('play').setAttribute('aria-label', on ? '暂停' : '播放')
    refresh()
  }
  function seek(frame) {
    move(frame)
    timeline.value = Math.floor(time)
    play(false)
  }
  function speedControl(slow) {
    speed = slow ? .25 : 1
    $('slow').setAttribute('aria-pressed',slow)
  }

  buttons.forEach(b => b.onclick = () => preset(b.dataset.view))
  for (const b of document.querySelectorAll('[data-side]')) b.onclick = () => {
    side = b.dataset.side
    preset(view)
  }
  $('reset').onclick = () => {
    side = 'L'
    select(names)
    speedControl(false)
    preset('home')
    play(true)
  }
  $('play').onclick = () => playing ? seek(Number(timeline.value)) : play(true)
  $('prev').onclick = () => seek(Number(timeline.value)-1)
  $('next').onclick = () => seek(Number(timeline.value)+1)
  $('slow').onclick = () => speedControl(speed === 1)
  timeline.oninput = () => seek(Number(timeline.value))
  $('bones').onclick = () => {
    $('legend').hidden = overlay.hidden = !overlay.hidden
    $('bones').setAttribute('aria-pressed',!overlay.hidden)
    refresh()
  }
  const file = URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}))
  $('save').onclick = () => {
    const a = document.createElement('a')
    a.href = file
    a.download = asset.filename
    a.click()
  }
  window.addEventListener('keydown',e => {
    if ($('screen').open || $('workspace')?.inert || e.ctrlKey || e.metaKey || e.altKey) return
    const button = {Space:'play',ArrowLeft:'prev',ArrowRight:'next',KeyR:'reset',KeyB:'bones'}[e.code]
    if (!button) return
    e.preventDefault()
    $(button).click()
  })
  document.addEventListener('visibilitychange', () => {
    stamp = 0
    if (!document.hidden) refresh()
  })
  controls.addEventListener('change', refresh)
  new ResizeObserver(resize).observe(stage)
  init(select)
  connectFilm({play,playing:() => playing})
  resize()
  preset('home')
}
function failure(message) {
  $('message').textContent = message
  $('retry').hidden = $('status').hidden = false
  $('retry').onclick = () => location.reload()
}
canvas.addEventListener('webglcontextlost', () => failure('3D 预览已中断'))
export function preview(config) {
  start(config,prepareFilm()).catch(error => {
    console.error(error)
    failure('无法载入 3D 预览')
  })
}
