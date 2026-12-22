import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const asset = RIG_ASSET
const $ = id => document.getElementById(id)
const canvas = $('view')
const overlay = $('overlay')
const stage = $('stage')
const timeline = $('timeline')
const fps = 30

async function download() {
  const bytes = new Uint8Array(asset.bytes)
  const embedded = $('inline').textContent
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
      $('message').textContent = '载入模型 · ' + Math.floor(received / bytes.length * 100) + '%'
    }
  }
  await Promise.all(Array.from({length: 4}, worker))
  return bytes
}

// A faint floor grid and contact shadows make foot clearance easier to inspect.
// Base the shadows on the moving feet, using the first pose as the grounded pose.
function addFloor(scene, feet) {
  const uniform = value => ({ value })
  const uniforms = {
    left: uniform(feet[0]), right: uniform(feet[1]),
    base: uniform(Math.min(feet[0].y, feet[1].y))
  }
  const floor = new T.Mesh(new T.PlaneGeometry(6, 6), new T.ShaderMaterial({
    uniforms, transparent: true, depthWrite: false, toneMapped: false,
    vertexShader: `
      varying vec2 ground;
      void main() {
        vec4 world = modelMatrix * vec4(position, 1.);
        ground = world.xz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }
    `,
    fragmentShader: `
      varying vec2 ground;
      uniform vec3 left, right;
      uniform float base;
      float shadow(vec3 foot) {
        float height = smoothstep(.002, .09, foot.y - base);
        vec2 d = (ground - foot.xz - vec2(0., .032)) / vec2(.127, .154);
        return exp(-dot(d, d) * (1.65 - height * .6)) * (.84 - .59 * height);
      }
      void main() {
        vec2 p = ground * 10.;
        vec2 aa = max(fwidth(p), vec2(.0001));
        vec2 line = 1. - smoothstep(vec2(0.), aa, abs(fract(p - .5) - .5));
        float fade = (1. - smoothstep(.25, 1., length(ground))) * (1. - smoothstep(.12, .5, max(aa.x, aa.y)));
        float grid = max(line.x, line.y) * .16 * fade;
        float shade = max(max(shadow(left), shadow(right)), .25 * exp(-dot(ground, ground) * 8.));
        float alpha = shade + grid * (1. - shade);
        gl_FragColor = vec4(vec3(.53, .7, .8) * grid * (1. - shade) / max(alpha, .0001), alpha);
      }
    `
  }))
  floor.rotation.x = -Math.PI / 2
  floor.position.y = -.501
  scene.add(floor)
}

function makeStudio(renderer) {
  const scene = new T.Scene()
  const env = new RoomEnvironment()
  const pmrem = new T.PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(env, .04).texture
  env.dispose()
  pmrem.dispose()
  scene.add(new T.HemisphereLight(0xdcedff, 0xabb6cc, .72))
  for (const [x,y,z,color,intensity] of [
    [-3,5,4,0xfff2e6,2.05], [2,3,-2,0xb2d5ff,3.15],
    [3,-1,3,0xd4e7ff,.64], [-4,-1,-2,0x8fc1fa,.84]
  ]) {
    const light = new T.DirectionalLight(color, intensity)
    light.position.set(x,y,z)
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
    const piston = /^(Rod|Link|Cylinder|Piston)/.test(name)
    const limb = /^(Thigh|Shin|Ankle|Foot|Cylinder|Piston)/.test(name) ? 'leg' : 'hydro'
    joints.set(bone, { point: new T.Vector3(), piston, limb, side: name.at(-1) })
    if (name.startsWith('Cylinder')) continue
    // Rear barrel and sliding shaft pivot independently on the leg. Show
    // the physical linkage, not the separate parents of the two pins.
    const parent = name.startsWith('Piston') ? bones.get('Cylinder'+name.at(-1)) : bone.parent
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

async function start() {
  const renderer = new T.WebGLRenderer({ canvas, antialias:true, alpha:true })
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.04
  const bytes = await download()
  $('message').textContent = '准备骨骼与贴图…'
  const { scene:model, animations } = await new GLTFLoader().parseAsync(bytes.buffer, '')
  const scene = makeStudio(renderer)
  scene.add(model)
  const bones = new Map()
  model.traverse(node => {
    // GLTFLoader sanitizes periods in node names for AnimationMixer.
    if (node.isBone) bones.set(node.name.replace(/[._]/g, ''), node)
    if (node.isSkinnedMesh) node.frustumCulled = false
  })
  const left = bones.get('FootL'), right = bones.get('FootR')
  const clip = animations[0]
  if (!clip || !left || !right) throw Error('Incomplete Uller rig')
  const mixer = new T.AnimationMixer(model)
  mixer.clipAction(clip).play()
  mixer.setTime(0)
  model.updateMatrixWorld()
  const feet = [left, right].map(b => b.getWorldPosition(new T.Vector3()))
  // Distances use the exported pin centers. Normalize to the first frame
  // because the Uller asset has no calibrated scale in meters.
  const trackers = { hydro: {}, leg: {} }
  for (const [key, from, to] of [['hydro','Link','Rod'], ['leg','Cylinder','Piston']]) {
    for (const side of ['L','R']) {
      const a = bones.get(from+side), b = bones.get(to+side)
      if (!a || !b) throw Error('Missing Uller linkage '+key+side)
      const base = a.getWorldPosition(new T.Vector3()).distanceTo(b.getWorldPosition(new T.Vector3()))
      if (!base) throw Error('Zero length Uller linkage '+key+side)
      trackers[key][side] = {a,b,base}
    }
  }
  addFloor(scene, feet)
  const camera = new T.OrthographicCamera(-1,1,1,-1,.01,20)
  const controls = new OrbitControls(camera,canvas)
  const drawOverlay = makeOverlay(bones,camera)
  controls.minZoom = .55
  controls.maxZoom = 14
  controls.rotateSpeed = .72
  controls.zoomToCursor = true
  const presets = {
    home: [1.75,.69,2.9], side: [3.2,.22,.03], back: [0,.45,-3.2], hydro: [3,.28,1.6], leg: [1.8,.3,-3]
  }
  const buttons = document.querySelectorAll('[data-view]')
  const phases = ['转腰抬臂', '液压联动', '屈膝下蹲', '抬脚落地']
  const frames = Math.round(clip.duration * fps)
  timeline.max = frames - 1
  $('duration').textContent = clip.duration.toFixed(2)
  let view, width, height, time = 0, lastFrame = -1, stamp = 0, queued = 0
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
    else if (view === 'home') controls.target.set(-.025,.01,-.002)
    else if (view === 'side') controls.target.set(.01,0,.03)
    else controls.target.set(.035,0,-.067)
    camera.position.set(...presets[key])
    if (trackers[view] && side === 'R') camera.position.x *= -1
    camera.position.add(controls.target)
    camera.zoom = view === 'hydro' ? 4.7 : view === 'leg' ? 2.7 : 1
    camera.updateProjectionMatrix()
    controls.update()
    refresh()
  }
  function render(now) {
    queued = 0
    if (playing && stamp) time = (time + (now - stamp) * speed * .001) % clip.duration
    stamp = now
    mixer.setTime(time)
    model.updateMatrixWorld()
    feet[0].setFromMatrixPosition(left.matrixWorld)
    feet[1].setFromMatrixPosition(right.matrixWorld)
    if (trackers[view]) {
      const motion = linkage().sub(focus)
      camera.position.add(motion)
      controls.target.add(motion)
      focus.add(motion)
    }
    const frame = Math.min(frames - 1, Math.floor(time*fps + .00001))
    if (frame !== lastFrame) {
      lastFrame = frame
      timeline.value = frame
      timeline.setAttribute('aria-valuetext','第 '+(frame+1)+' 帧')
      $('elapsed').textContent = (frame/fps).toFixed(2)
      $('phase').textContent = phases[Math.floor(time / 3)] || ''
    }
    renderer.render(scene,camera)
    if (!overlay.hidden) drawOverlay(width,height,trackers[view] && view,side)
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
    const ratio = Math.min(window.devicePixelRatio,2,Math.sqrt(2600000/(width*height)))
    renderer.setPixelRatio(ratio)
    renderer.setSize(width,height,false)
    overlay.width = Math.round(width * ratio)
    overlay.height = Math.round(height * ratio)
    overlay.getContext('2d').setTransform(ratio,0,0,ratio,0,0)
    const headroom = height > 280 && width <= 840 ? 78 : 22
    const span = Math.max(1.16/Math.max(1,height-headroom), 1.18/width)
    Object.assign(camera,{ left:-width*span/2, right:width*span/2, bottom:-height*span/2, top:height*span/2 })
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
    time = T.MathUtils.euclideanModulo(frame, frames) / fps
    play(false)
  }
  function speedControl(slow) {
    speed = slow ? .25 : 1
    $('slow').setAttribute('aria-pressed',slow)
  }

  buttons.forEach(b => b.onclick = () => {
    if (trackers[b.dataset.view] && playing) {
      time = b.dataset.view === 'hydro' ? 3 : 6
      stamp = 0
    }
    preset(b.dataset.view)
  })
  for (const b of document.querySelectorAll('[data-side]')) b.onclick = () => {
    side = b.dataset.side
    preset(view)
  }
  $('reset').onclick = () => {
    side = 'L'
    time = 0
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
    if (e.ctrlKey || e.metaKey || e.altKey) return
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
  resize()
  preset('home')
}
function failure(message) {
  $('message').textContent = message
  $('retry').hidden = $('status').hidden = false
  $('retry').onclick = () => location.reload()
}
canvas.addEventListener('webglcontextlost', () => failure('3D 预览已中断'))
start().catch(error => {
  console.error(error)
  failure('无法载入 3D 预览')
})
