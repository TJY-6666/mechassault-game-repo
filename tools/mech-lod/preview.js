import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const stats = ASSET_STATS
const $ = id => document.getElementById(id)
const stage = $('stage')
const canvas = $('view')
const status = $('status')
const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true })
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio))
renderer.toneMapping = T.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.04
const scene = new T.Scene()
const env = new RoomEnvironment()
const pmrem = new T.PMREMGenerator(renderer)
scene.environment = pmrem.fromScene(env, 0.04).texture
env.dispose()
pmrem.dispose()
scene.add(new T.HemisphereLight(0xdcedff, 0xabb6cc, 0.72))
for (const [x,y,z,color,intensity] of [
  [-3,5,4,0xfff2e6,2.05], [2,3,-2,0xb2d5ff,3.15],
  [3,-1,3,0xd4e7ff,0.64], [-4,-1,-2,0x8fc1fa,0.84]
]) {
  const light = new T.DirectionalLight(color, intensity)
  light.position.set(x,y,z)
  scene.add(light)
}
const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.01, 20)
camera.position.set(1.75,0.69,2.9)
const controls = new OrbitControls(camera, canvas)
controls.minZoom = 0.55
controls.maxZoom = 10
controls.zoomToCursor = true
controls.update()
controls.saveState()

const assets = new Map()
const files = new Map()
$('save').onclick = () => {
  const link = document.createElement('a')
  link.download = MECH_NAME+'-'+(current.key === 'Master' ? 'Mechanical' : current.key)+'.glb'
  link.href = files.get(current.key)
  link.click()
}
const loading = new Map()
const downloaded = new Map()
let requested = 'LOD0', selected = 'LOD0', split = false, collision = false, wire = false
let current, generation = 0, queued = false
const overlay = new T.MeshBasicMaterial({
  color: 0x59ffdb, transparent: true, opacity: 0.45, depthWrite: false,
  polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2
})

function targets() {
  return [requested, ...(split ? ['Master'] : []), ...(collision ? ['Collision'] : [])]
}

function progress() {
  const list = targets()
  const total = list.reduce((s,k) => s + stats[k].bytes, 0)
  const done = list.reduce((s,k) => s + (downloaded.get(k) || 0), 0)
  status.textContent = done === total ? '正在载入贴图…' : '加载模型 · '+Math.floor(done/total*100)+'%'
}

async function load(key) {
  const info = stats[key]
  const bytes = new Uint8Array(info.bytes)
  let offset = 0
  downloaded.set(key, 0)
  async function worker() {
    while (offset < info.bytes) {
      const start = offset
      offset += CHUNK_BYTES
      const result = await fetch(info.prefix+(start/CHUNK_BYTES)+'.bin')
      if (!result.ok) throw Error('HTTP '+result.status)
      const part = new Uint8Array(await result.arrayBuffer())
      if (part.length !== Math.min(CHUNK_BYTES, info.bytes-start)) throw Error('文件不完整')
      bytes.set(part,start)
      downloaded.set(key, downloaded.get(key)+part.length)
      if (targets().includes(key)) progress()
    }
  }
  const workers = await Promise.allSettled(Array.from({length:4}, worker))
  for (const task of workers) if (task.status === 'rejected') throw task.reason
  const object = (await new GLTFLoader().parseAsync(bytes.buffer, '')).scene
  if (key === 'Collision') object.traverse(child => {
    if (child.isMesh) child.material = overlay
  })
  object.visible = false
  files.set(key, URL.createObjectURL(new Blob([bytes], { type: 'model/gltf-binary' })))
  assets.set(key, object)
  scene.add(object)
}

function render() {
  queued = false
  if (!current) return
  const { key, pair, hull } = current
  const stack = pair && matchMedia('(max-width:600px)').matches
  const w = stage.clientWidth / (pair && !stack ? 2 : 1)
  const h = stage.clientHeight / (stack ? 2 : 1)
  if (w*h === 0) return
  const span = 0.62 * Math.max(1, h/w)
  Object.assign(camera,{ left:-span*w/h,right:span*w/h,bottom:-span,top:span })
  camera.updateProjectionMatrix()
  renderer.setScissorTest(true)
  function show(model,x,y,withHulls) {
    for (const [id, object] of assets) {
      object.visible = id === model || (withHulls && id === 'Collision')
      if (id === model) object.traverse(child => {
        if (child.isMesh) child.material.wireframe = wire
      })
    }
    renderer.setViewport(x,y,w,h)
    renderer.setScissor(x,y,w,h)
    renderer.render(scene,camera)
    return renderer.info.render.calls
  }
  if (pair) canvas.dataset.before = show('Master',0,stack ? h : 0,false)
  canvas.dataset.calls = show(key,pair && !stack ? w : 0,0,hull)
  canvas.dataset.model = key
  renderer.setScissorTest(false)
}
function refresh() {
  if (!queued) {
    queued = true
    requestAnimationFrame(render)
  }
}
function resize() {
  renderer.setSize(stage.clientWidth,stage.clientHeight,false)
  refresh()
}
new ResizeObserver(resize).observe(stage)
controls.addEventListener('change',refresh)
$('reset').onclick = () => controls.reset()
$('wire').onclick = () => {
  wire = !wire
  $('wire').setAttribute('aria-pressed',wire)
  refresh()
}
$('compare').onclick = () => {
  split = !split
  if (split) requested = selected
  update()
}
$('hull').onclick = () => {
  collision = !collision
  update()
}
const buttons = document.querySelectorAll('[data-key]')
for (const button of buttons) button.onclick = () => {
  requested = button.dataset.key
  if (requested === 'Master') split = false
  else selected = requested
  update()
}

async function update() {
  const id = ++generation
  for (const button of buttons) button.setAttribute('aria-pressed',button.dataset.key === requested)
  $('compare').setAttribute('aria-pressed',split)
  $('hull').setAttribute('aria-pressed',collision)
  $('save').disabled = true
  status.hidden = false
  progress()
  try {
    await Promise.all(targets().map(key => {
      if (!loading.has(key)) loading.set(key, load(key).catch(error => {
        loading.delete(key)
        downloaded.delete(key)
        throw error
      }))
      return loading.get(key)
    }))
    if (id !== generation) return
    current = { key: requested, pair: split, hull: collision }
    const info = stats[requested]
    const label = requested === 'Master' ? '高模' : requested
    const res = info.textures[0]
    $('after').textContent = label+' · '+info.triangles.toLocaleString('en-US')+' 面'
    $('detail').textContent = (res < 1024 ? res : res/1024+'K')+' 贴图 · '+info.materials+' 材质 · '+
      info.primitives+' 批次'+(info.meanIoU ? ' · 减面 '+((1-info.triangles/stats.Master.triangles)*100).toFixed(2)+'%' : '')
    $('before').hidden = !split
    $('after').hidden = false
    stage.classList.toggle('split',split)
    $('poster').hidden = true
    $('save').disabled = false
    status.hidden = true
    refresh()
  } catch (error) {
    console.error(error)
    if (id === generation) status.textContent = '载入失败，点击模型按钮重试'
  }
}
canvas.addEventListener('webglcontextlost', () => {
  status.hidden = false
  status.textContent = '显存不足，请刷新并选择较低精度'
})
resize()
update()
