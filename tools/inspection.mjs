// Build the static inspection pages from local assets only.
// No server or network connection is needed to view the result.
import { build } from 'esbuild'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'

export async function buildInspection(moduleURL, { name, subtitle, file, meshopt = false, references = false, mechanical = false, hosted = null }) {
const dir = fileURLToPath(new URL('.', moduleURL))
const chunkSize=4000000
const bytes=readFileSync(resolve(dir,file))
const dependency = name => readFileSync(resolve(dir, '../../../node_modules', name))
const titleFont = dependency('@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2').toString('base64')
const licenses = (meshopt ? 'meshoptimizer. Copyright (C) 2016-2024, by Arseny Kapoulkine. MIT License (terms below).\n' : '') + ['three', '@fontsource/barlow-condensed']
  .map(name => dependency(name + '/LICENSE').toString()).join('\n').replaceAll('--', '- -')

const script = String.raw`
import * as T from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
${meshopt ? "import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'" : ''}

${mechanical ? readFileSync(resolve(dir,'modes.js'),'utf8') : ''}
async function download(){
  const data=new Uint8Array(${bytes.length})
  let index=0,received=0
  async function worker(){
    while(index*${chunkSize}<data.length){
      const n=index++, offset=n*${chunkSize}
      const response=await fetch('uller-'+n+'.bin')
      if(!response.ok)throw Error('HTTP '+response.status)
      const piece=new Uint8Array(await response.arrayBuffer())
      if(piece.length!==Math.min(${chunkSize},data.length-offset))throw Error('Incomplete download')
      data.set(piece,offset)
      received+=piece.length
      status.textContent=received===data.length?'正在载入 8K 贴图…':'正在载入 Uller · '+Math.round(received*100/data.length)+'%'
    }
  }
  await Promise.all(Array.from({length:4},worker))
  return data
}
const $ = id => document.getElementById(id)
const canvas = $('surface'), status = $('status')
const views = [[${mechanical ? '0.60' : references ? '-0.60' : '0.57'},0.21,1],[0,0,1],[1,0,0],[-1,0,0],[0,0,-1],[0,1,0.000001]]

// Project just the ground-level faces to make a soft contact patch.
// This stays outside the model and its projected bounds.
function contactShadow(points,indices,size){
  const side=Math.max(size.x,size.z)*1.42
  const floor=-size.y/2
  const cut=floor+size.y*0.065
  const make=()=>{
    const c=document.createElement('canvas')
    c.width=c.height=512
    return c.getContext('2d')
  }
  const mask=make(), shade=make()
  const toUV=value=>256+value*512/side
  for(let n=0; n<points.length; n++){
    const xyz=points[n], index=indices[n]
    const length=index?index.length:xyz.length/3
    for(let i=0;i<length;i+=3){
      const a=3*(index?index[i]:i)
      const b=3*(index?index[i+1]:i+1)
      const c=3*(index?index[i+2]:i+2)
      if(Math.max(xyz[a+1],xyz[b+1],xyz[c+1])>cut)continue
      mask.beginPath()
      mask.moveTo(toUV(xyz[a]),toUV(xyz[a+2]))
      mask.lineTo(toUV(xyz[b]),toUV(xyz[b+2]))
      mask.lineTo(toUV(xyz[c]),toUV(xyz[c+2]))
      mask.fill()
    }
  }
  for(const [radius,opacity] of [[30,0.62],[7,0.67]]){
    shade.filter='blur('+radius+'px)'
    shade.globalAlpha=opacity
    shade.drawImage(mask.canvas,0,0)
  }
  const mat=new T.MeshBasicMaterial({
    map:new T.CanvasTexture(shade.canvas),transparent:true,depthWrite:false,toneMapped:false
  })
  const plane=new T.Mesh(new T.PlaneGeometry(side,side),mat)
  plane.rotation.x=-Math.PI/2
  plane.position.y=floor-size.y*0.0002
  return plane
}

async function main(){
  const renderer = new T.WebGLRenderer({canvas, antialias:true, alpha:true})
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.04
  renderer.setClearColor(0,0)

  const scene = new T.Scene()
  const payload = $('asset')
  const data = ${hosted ? 'await download()' : 'null'} ?? (Uint8Array.fromBase64
    ? Uint8Array.fromBase64(payload.textContent)
    : Uint8Array.from(atob(payload.textContent), c => c.charCodeAt(0)))
  payload.remove()
  const gltf = await new GLTFLoader()${meshopt ? '.setMeshoptDecoder(MeshoptDecoder)' : ''}.parseAsync(data.buffer, '')
  const model = gltf.scene
  model.traverse(node=>{
    if(!node.isMesh)return
    if(!node.geometry.getAttribute("normal")){
      node.geometry.computeVertexNormals()
      node.material.flatShading=false
      node.material.needsUpdate=true
    }
  })
  const bounds = new T.Box3().setFromObject(model,true)
  if(bounds.isEmpty()) throw Error('模型为空')
  const center = bounds.getCenter(new T.Vector3())
  const size = bounds.getSize(new T.Vector3())
  const span = size.length()
  const pivot = new T.Group()
  pivot.add(model)
  pivot.position.copy(center).negate()
  scene.add(pivot)
  pivot.updateMatrixWorld(true)
  const points = [], indices = []
  const p = new T.Vector3()
  model.traverse(node => {
    if(!node.isMesh)return
    const attr = node.geometry.attributes.position
    const xyz = new Float32Array(3*attr.count)
    for(let i=0; i<attr.count; i++){
      p.fromBufferAttribute(attr,i).applyMatrix4(node.matrixWorld).toArray(xyz,3*i)
    }
    points.push(xyz)
    indices.push(node.geometry.index?.array)
  })
  let mode=0
  if(${mechanical})installModes(model,id=>{
    mode=id
    pivot.updateMatrixWorld(true)
    let j=0
    model.traverse(node=>{
      if(!node.isMesh)return
      const attr=node.geometry.attributes.position, xyz=points[j++]
      for(let i=0;i<attr.count;i++)
        p.fromBufferAttribute(attr,i).applyMatrix4(node.matrixWorld).toArray(xyz,3*i)
    })
    camera.position.sub(controls.target)
    controls.target.set(0,0,0)
    camera.zoom=1
    controls.update()
    requestDraw()
  })
  const shadow=contactShadow(points,indices,size)
  scene.add(shadow)

  const generator = new T.PMREMGenerator(renderer)
  const room = new RoomEnvironment()
  const installLighting = () => {
    scene.environment = generator.fromScene(room,0.035).texture
    scene.environmentIntensity = 0.72
  }
  installLighting()
  scene.add(new T.HemisphereLight(0xdcedff,0xabb6cc,0.72))
  function light(x,y,z,color,intensity){
    const source = new T.DirectionalLight(color,intensity)
    source.position.set(x,y,z)
    scene.add(source)
  }
  light(-3,5,4,0xfff2e6,2.05)
  light(2,3,-2,0xb2d5ff,3.15)
  light(3,-1,3,0xd4e7ff,0.64)
  light(-4,-1,-2,0x8fc1fa,0.84)

  const camera = new T.OrthographicCamera(-1,1,1,-1,0.01*span,20*span)
  camera.position.set(0,0,3*span)
  const controls = new OrbitControls(camera,canvas)
  controls.minZoom = 0.5
  controls.maxZoom = 8
  controls.rotateSpeed = 0.72
  controls.zoomSpeed = 1.2
  controls.screenSpacePanning = true
  controls.enableDamping = false
  const backing = new T.MeshBasicMaterial({color:0x19212b, polygonOffset:true, polygonOffsetFactor:1.35, polygonOffsetUnits:2.2, toneMapped:false})
  const lines = new T.MeshBasicMaterial({color:${references ? '0x95d3ff' : '0xffba75'}, wireframe:true, opacity:0.72, transparent:true, toneMapped:false})
  const neutral = new T.MeshStandardMaterial({color:0x787f88,metalness:0.12,roughness:0.56})
  let clay=false, comparing=false
  let width=1,height=1,wire=false,pending=false,orientation=0
  const right = new T.Vector3(), up = new T.Vector3()

  // Measure actual projected vertices rather than the opening view's bounding box.
  // Pan and zoom remain independent of the automatic fit when orbiting.
  function fit(){
    camera.updateMatrixWorld()
    right.setFromMatrixColumn(camera.matrixWorld,0)
    up.setFromMatrixColumn(camera.matrixWorld,1)
    let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity
    for(const xyz of points){
      for(let i=0, step=xyz.length>1500000?12:3; i<xyz.length; i+=step){
        const x=xyz[i],y=xyz[i+1],z=xyz[i+2]
        const u=x*right.x+y*right.y+z*right.z
        const v=x*up.x+y*up.y+z*up.z
        if(u<x0)x0=u
        if(u>x1)x1=u
        if(v<y0)y0=v
        if(v>y1)y1=v
      }
    }
    const cx=(x0+x1)/2, cy=(y0+y1)/2
    const unit=Math.max((x1-x0)/(width*0.9),(y1-y0)/(height*0.91))
    const halfX=width*unit/2, halfY=height*unit/2
    Object.assign(camera,{left:cx-halfX,right:cx+halfX,bottom:cy-halfY,top:cy+halfY})
    camera.updateProjectionMatrix()
  }
  function draw(){
    pending=false
    fit()
    shadow.visible=mode===0&&!wire&&!clay&&up.y<0.99998
    shadow.material.opacity=0.9*T.MathUtils.smoothstep(up.y,0.08,0.9)
    if(wire){
      // Render a depth-only-looking opaque surface first to conceal edges on the reverse.
      scene.overrideMaterial=backing
      renderer.render(scene,camera)
      renderer.autoClear=false
      scene.overrideMaterial=lines
      renderer.render(scene,camera)
      scene.overrideMaterial=null
      renderer.autoClear=true
    }else{
      scene.overrideMaterial=clay?neutral:null
      renderer.render(scene,camera)
      scene.overrideMaterial=null
    }
    $('scale').textContent=Math.round(camera.zoom*100)+'%'
    $('smaller').disabled=camera.zoom<=controls.minZoom
    $('larger').disabled=camera.zoom>=controls.maxZoom
    status.hidden=true
  }
  function requestDraw(){
    if(!pending){pending=true;requestAnimationFrame(draw)}
  }
  function resize(){
    width=Math.max(1,canvas.clientWidth)
    height=Math.max(1,canvas.clientHeight)
    renderer.setPixelRatio(Math.min(Math.max(1.25,devicePixelRatio),2.5,Math.sqrt(5300000/width/height)))
    renderer.setSize(width,height,false)
    requestDraw()
  }
  function markSelected(id){
    orientation=id
    document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed', String(+b.dataset.view===id)))
  }
  function setCompare(active){
    comparing=active
    document.querySelector('main').classList.toggle('split', active)
    $('compare').setAttribute('aria-pressed',String(active))
    resize()
  }
  function compare(){
    if($('compare').hidden)return
    setCompare(!comparing)
    if(comparing)view(orientation>=1&&orientation<=4 ? orientation : 1)
  }
  function view(id){
    if(comparing && (id===0 || id===5))setCompare(false)
    if(comparing){
      const picture = $('reference')
      picture.src = $('ref'+id).textContent
      picture.alt = ['','正面','机体左侧','机体右侧','背面'][id]+'参考图'
      // Center the silhouette in the two side references, which have asymmetric margins.
      picture.style.transform='translateX('+[0,0,8,-8,0][id]+'%)'
    }
    controls.target.set(0,0,0)
    camera.position.set(...views[id]).setLength(3*span)
    camera.zoom=1
    controls.update()
    markSelected(id)
    requestDraw()
  }
  function zoom(factor){
    camera.zoom=T.MathUtils.clamp(camera.zoom*factor,controls.minZoom,controls.maxZoom)
    controls.update()
    requestDraw()
  }
  function material(mode){
    if(mode==='wire'){
      wire=!wire
      clay=false
    }else{
      clay=!clay
      wire=false
    }
    $('clay').setAttribute('aria-pressed',String(clay))
    $('wire').setAttribute('aria-pressed',String(wire))
    requestDraw()
  }
  function fullscreen(){
    const mode = document.fullscreenElement
      ? document.exitFullscreen() : document.documentElement.requestFullscreen()
    mode.catch(()=>{ $('screen').hidden=true })
  }
  function syncScreenButton(){
    const active=!!document.fullscreenElement
    $('screen').setAttribute('aria-pressed',String(active))
    $('screen').title=active?'退出全屏 (F)':'全屏 (F)'
    $('screen').setAttribute('aria-label',$('screen').title)
    resize()
  }
  if(!document.fullscreenEnabled) $('screen').hidden=true
  document.addEventListener('fullscreenchange',syncScreenButton)
  $('screen').addEventListener('click',fullscreen)
  $('wire').addEventListener('click',()=>material('wire'))
  $('clay').addEventListener('click',()=>material('clay'))
  $('compare').addEventListener('click',compare)
  $('smaller').addEventListener('click',()=>zoom(1/1.23))
  $('larger').addEventListener('click',()=>zoom(1.23))
  $('scale').addEventListener('click',()=>{
    camera.position.sub(controls.target)
    controls.target.set(0,0,0)
    zoom(1/camera.zoom)
  })
  document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>view(+b.dataset.view)))
  canvas.addEventListener('dblclick',()=>view(0))
  controls.addEventListener('change',()=>{
    if(orientation>=0){
      const offset=camera.position.clone().sub(controls.target).normalize()
      const saved=new T.Vector3(...views[orientation]).normalize()
      if(offset.dot(saved)<0.999995)markSelected(-1)
    }
    requestDraw()
  })
  window.addEventListener('keydown',event=>{
    if(event.ctrlKey||event.metaKey||event.altKey)return
    if(event.key==='0'||event.key==='Home')view(0)
    if(['1','2','3','4','5','6'].includes(event.key))view(+event.key-1)
    if(event.key==='+'||event.key==='=')zoom(1.23)
    if(event.key==='-')zoom(1/1.23)
    if(event.code==='KeyW'&&!event.repeat)material('wire')
    if(event.code==='KeyC'&&!event.repeat)material('clay')
    if(event.code==='KeyR'&&!event.repeat)compare()
    if(event.code==='KeyF'&&!event.repeat&&document.fullscreenEnabled)fullscreen()
  })
  window.addEventListener('resize',resize)
  new ResizeObserver(resize).observe(canvas)
  canvas.addEventListener('webglcontextrestored',()=>{installLighting();requestDraw()})
  resize()
  view(0)
}
main().catch(error=>{
  status.hidden=false
  status.textContent='无法显示模型，请刷新重试，并检查 WebGL 2 支持。'
  console.error(error)
})
`

const page = String.raw`<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline' 'wasm-unsafe-eval';style-src 'unsafe-inline';font-src data:;img-src 'self' data: blob:;connect-src 'self' data: blob:">
<title>Hi3D / ${name.toUpperCase()} · ${subtitle}</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M2 3 9 7H15L22 3 20 14 12 22 4 14ZM5 12 10 14 12 19 14 14 19 12' stroke='%23ffab58' stroke-width='1.6' fill='none'/%3E%3C/svg%3E">
<style>
@font-face{font-family:BC;src:url(data:font/woff2;base64,__TITLE_FONT__) format('woff2');font-weight:700}
:root{color-scheme:dark;--accent:#ffab58;--type:#f3f4ef;--muted:#a1b4c0;--line:#b4dbef2b;--margin:clamp(15px,3.4vw,80px)}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(ellipse 76% 86% at 54% 43%,#34404b,#1a2530 54%,#0e141b 95%);height:100vh;height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr) auto;color:var(--type);font:14px/1.4 "Microsoft YaHei UI","PingFang SC",sans-serif;overflow:hidden;user-select:none}
body:before{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(90deg,#aad7e809 1px,transparent 1px),linear-gradient(#aad7e809 1px,transparent 1px);background-size:48px 48px;background-position:50% 50%;mask-image:radial-gradient(ellipse,#0002 25%,#000)}
header,footer{position:relative;display:flex;align-items:center;justify-content:space-between;margin:0 var(--margin);gap:1rem}
header{padding:clamp(16px,3.3vh,48px) 0 clamp(14px,2.3vh,30px);border-bottom:1px solid var(--line)}
h1{font:700 clamp(26px,3vw,46px)/1 BC,sans-serif;margin:0;letter-spacing:.027em}
.title,.tools,.zoom,.hint,nav{display:flex;align-items:center}
.title{gap:clamp(11px,1.3vw,26px)}
.title>span{color:var(--accent);display:flex;align-items:center;gap:10px;font:600 13px/1 Consolas,monospace;letter-spacing:.08em;border-right:1px solid #b4dbef49;padding-right:clamp(11px,1.3vw,26px)}
.title svg{width:24px;height:24px}
.title small{font-size:12px;letter-spacing:.15em;color:var(--muted)}
svg{width:19px;height:19px;fill:none;stroke:currentColor;stroke-linecap:round;stroke-linejoin:round;stroke-width:1.6;pointer-events:none}
.tools{gap:9px}
button{appearance:none;background:none;border:1px solid transparent;border-radius:6px;display:inline-flex;gap:8px;align-items:center;justify-content:center;color:#d0dee4;font:inherit;white-space:nowrap;cursor:pointer;min-height:38px;padding:0 15px;touch-action:manipulation}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button:disabled{color:#607482;cursor:initial}
button:enabled:hover{color:white;background:#bfe8ff16}
button[hidden],[hidden]{display:none!important}
button[aria-pressed=true]{color:var(--accent);border-color:#ffab585c;background:#f3924514}
.tools>button{border-color:var(--line);font-size:13px}
#screen,.zoom button:not(#scale){padding:0;width:39px}
main{position:relative;min-height:0;isolation:isolate}
#surface{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none}
#surface:active{cursor:grabbing}
#status{position:absolute;inset:40% 8% auto;display:grid;place-content:center;text-align:center;color:var(--muted)}
footer{border-top:1px solid var(--line);padding:clamp(13px,2.4vh,30px) 0 clamp(16px,3vh,46px);display:grid;grid-template-columns:1fr auto 1fr;gap:10px}
nav{gap:4px;background:#08141dbf;padding:5px;border:1px solid var(--line);border-radius:9px}
nav button{font-weight:500;font-size:14px;min-width:clamp(60px,5.4vw,108px);padding:0 13px}
nav button[aria-pressed=true]{color:#0a1c22;background:var(--accent);font-weight:600}
nav button[aria-pressed=true]:hover{background:#ffc385;color:#0a1c22}
.zoom{justify-self:end;gap:2px}
.zoom button{padding:0 7px}
.zoom svg{width:16px}
#scale{font:600 14px/1 Consolas,monospace;min-width:58px}
.hint{gap:8px;white-space:nowrap;color:var(--muted);font-size:12px}
.hint svg{width:17px}
.hint i{display:block;width:3px;height:3px;border-radius:50%;background:#7792a1}
.hint.touch{display:none}
@media(pointer:coarse){.hint.touch{display:flex}.hint.desktop{display:none}}
@media(max-width:940px){footer{grid-template-columns:auto 1fr}nav button{min-width:56px}}
@media(min-width:651px) and (max-width:940px){.hint.desktop,.hint.touch{display:none}}
@media(max-width:650px){
  header{padding:18px 0;gap:7px}
  .title{gap:9px}
  .title>span{padding-right:8px;gap:5px;font-size:11px}
  .title svg{width:16px}
  .title small{display:none}
  .tools{gap:4px}
  .tools button,#screen{padding:0;width:34px;min-height:34px}
  .tools span{display:none}
  h1{font-size:clamp(19px,5.6vw,26px)}
  nav{grid-column:1/-1;grid-row:2;width:100%;gap:1px}
  nav button{min-width:0;flex:1;padding:0 4px;font-size:13px}
  nav svg{display:none}
  .hint{display:flex;gap:5px;font-size:11px}
  .hint svg{display:none}
  .zoom button:not(#scale){width:28px}
  #scale{min-width:46px;padding:0 3px;font-size:12px}
  footer{row-gap:6px;padding:4px 0 15px}
}
@media(max-height:560px){
  header,footer{padding:6px 0}
  h1{font-size:23px}
  button{min-height:30px}
  nav{padding:3px}
}
#panel,#modelTag{display:none}
.split #panel{display:grid;place-items:center;position:absolute;inset:0 50% 0 0;background:#ebebed;overflow:hidden;container-type:size}
#reference{width:min(94.6cqh,94cqw)}
#panel span,#modelTag{position:absolute;top:10px;left:10px;padding:4px 9px;border-radius:4px;color:#e2f3ff;background:#102536dc;font-size:12px;pointer-events:none;z-index:1}
.split #modelTag{left:calc(50% + 10px);display:block}
.split #surface{left:50%;width:50%}
@media(max-width:820px){.title small{display:none}}
@media(max-aspect-ratio:1/1){
 .split #panel{inset:0 0 50%}
 .split #modelTag{left:10px;top:calc(50% + 10px)}
 .split #surface{left:0;top:50%;width:100%;height:50%}
}
@media(max-width:360px){.title>span{display:none}}
#modes{display:flex;gap:3px;background:#08141dbf;padding:3px;border:1px solid var(--line);border-radius:8px}
#modes button{min-height:32px;padding:0 13px;font-size:13px}
#modes button[aria-pressed=true]{background:var(--accent);color:#091726;font-weight:bold}
@media(max-width:1080px){header:has(#modes) small{display:none}}
@media(max-width:850px){
 header:has(#modes){flex-wrap:wrap;padding:8px 0;gap:7px}
 #modes{order:3;flex:1 0 100%}
 #modes button{flex:1;min-height:29px}
}
</style>
<body>
<header>
 <div class="title"><span><svg viewBox="0 0 24 24"><path d="M2 3 9 7H15L22 3 20 14 12 22 4 14ZM5 12 10 14 12 19 14 14 19 12"/></svg>Hi3D</span><h1>${name.toUpperCase()}</h1><small>${subtitle}</small></div>
 ${mechanical ? `<div id="modes" role="group" aria-label="模型状态">
  <button data-mode="0" aria-pressed="true" title="中立站姿 (A)">组装</button>
  <button data-mode="1" aria-pressed="false" title="展开机械部件 (E)">拆件</button>
  <button data-mode="2" aria-pressed="false" title="关节试转 (P)">试姿</button>
 </div>` : ''}
 <div class="tools">
   <button id="compare" ${references ? '' : 'hidden'} title="并排对照已通过的四视图 (R)" aria-label="参考图对照" aria-pressed="false"><svg viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M12 2v20M2 16l5-5 5 5"/></svg><span>对照</span></button>
   <button id="clay" title="切换无贴图灰模 (C)" aria-label="切换灰模" aria-pressed="false"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 3c-6 1-7 13 0 18M17 7l-2 1m4 3-5 2m4 2-4 2"/></svg><span>灰模</span></button>
   <button id="wire" title="切换线框 (W)" aria-label="切换线框" aria-pressed="false"><svg viewBox="0 0 24 24"><path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10M3 7l9 15 9-15"/></svg><span>线框</span></button>
   <button id="screen" title="全屏 (F)" aria-label="全屏" aria-pressed="false"><svg viewBox="0 0 24 24"><path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg></button>
 </div>
</header>
<main>
 <div id="panel"><img id="reference" alt=""><span>已通过的参考图</span></div>
 <span id="modelTag">${mechanical ? "拆件模型" : "Hi3D 模型"}</span>
 <canvas id="surface" aria-label="${name} 三维模型，可拖动旋转、滚轮缩放或右键拖动平移"></canvas>
 <div id="status" role="status">正在载入模型…</div>
</main>
<footer>
 <div class="hint desktop" title="右键拖动平移，双击模型复位"><svg viewBox="0 0 24 24"><rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 6v4"/></svg>拖动旋转<i></i>滚轮缩放</div>
 <div class="hint touch">滑动旋转 · 双指缩放</div>
 <nav aria-label="视角">
   <button data-view="0" title="复位至初始视角 (1)"><svg viewBox="0 0 24 24"><path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/></svg>复位</button>
   <button data-view="1" title="正视图 (2)">正面</button>
   <button data-view="2" title="机甲自身左侧 (3)">左侧</button>
   <button data-view="3" title="机甲自身右侧 (4)">右侧</button>
   <button data-view="4" title="后视图 (5)">背面</button>
   <button data-view="5" title="俯视图 (6)">俯视</button>
 </nav>
 <div class="zoom">
   <button id="smaller" title="缩小 (-)" aria-label="缩小"><svg viewBox="0 0 20 20"><path d="M3 10h14"/></svg></button>
   <button id="scale" aria-label="还原缩放" title="还原缩放">100%</button>
   <button id="larger" title="放大 (+)" aria-label="放大"><svg viewBox="0 0 20 20"><path d="M3 10h14M10 3v14"/></svg></button>
 </div>
</footer>
__REFERENCES__
<script id="asset" type="application/octet-stream">__ASSET__</script>
<script>__JAVASCRIPT__</script>
</body></html>`

const result = await build({
  stdin:{ contents:script, resolveDir:dir, sourcefile:'inspection.js' },
  write:false, bundle:true, minify:true, format:'iife', platform:'browser',
  target:'es2021', legalComments:'inline'
})
const target=hosted || dir
if(hosted){
  mkdirSync(target,{recursive:true})
  for(let i=0;i<bytes.length;i+=chunkSize){
    writeFileSync(resolve(target,'uller-'+(i/chunkSize)+'.bin'),bytes.subarray(i,i+chunkSize))
  }
}
const reference=side=>{
  const path=resolve(dir,mechanical?'../Hi3D':'.',side+'.png')
  const image=readFileSync(path)
  if(!hosted)return 'data:image/png;base64,'+image.toString('base64')
  writeFileSync(resolve(target,side+'.png'),image)
  return side+'.png'
}
const refs = references ? ['front','left','right','back'].map((side,i) =>
  `<script id="ref${i+1}" type="image/png">${reference(side)}</script>`).join('\n') : ''
const skin = references ? page.replaceAll('ffab58','8ecaff').replaceAll('f39245','70bfff').replaceAll('ffc385','b9deff') : page
const html = skin.replace('__TITLE_FONT__', titleFont)
  .replace('__REFERENCES__', () => refs)
  .replace('__ASSET__', () => hosted ? '' : bytes.toString('base64'))
  .replace('__JAVASCRIPT__', () => result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
writeFileSync(resolve(target, hosted?'index.html':'Inspect.html'), html+'\n<!--\n'+licenses+'\n-->\n')
console.log(name, hosted?'index.html':'Inspect.html', (Buffer.byteLength(html) / 1048576).toFixed(2), 'MiB')
}
