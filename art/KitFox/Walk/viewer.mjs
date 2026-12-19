// Regenerate with node art/KitFox/Walk/viewer.mjs after exporting KitFox-Walk.glb.
import { build } from 'esbuild'
import { readFileSync, writeFileSync, appendFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'

const dir=fileURLToPath(new URL('.',import.meta.url))
const dep=name=>readFileSync(resolve(dir,'../../../node_modules',name))
const titleFont=dep('@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2').toString('base64')
const licenses='meshoptimizer. Copyright (C) 2016-2024, by Arseny Kapoulkine. MIT License (terms below).\n'+
  ['three','@fontsource/barlow-condensed'].map(name=>dep(name+'/LICENSE').toString()).join('\n').replaceAll('--','- -')

const script=String.raw`
import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

const $=id=>document.getElementById(id)
const canvas=$('surface'), status=$('status'), timeline=$('timeline')
const views=[[0.82,0.238,1],[0,0.045,1],[1,0.045,0],[-1,0.045,0],[0,0.045,-1]]
const fps=30

function unpack(){
  const source=$('model')
  const text=source.textContent.trim()
  source.remove()
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(text).buffer
  // Keep the fallback decoder's intermediate strings small.
  const bytes=new Uint8Array(3*text.length/4-(text.endsWith('==')?2:text.endsWith('=')?1:0))
  for(let offset=0;offset<text.length;offset+=65536){
    const block=atob(text.slice(offset,offset+65536))
    for(let i=0;i<block.length;i++)bytes[(offset*3/4)+i]=block.charCodeAt(i)
  }
  return bytes.buffer
}

async function main(){
  const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'})
  renderer.toneMapping=T.ACESFilmicToneMapping
  renderer.toneMappingExposure=1.03
  renderer.setClearColor(0,0)
  const scene=new T.Scene()
  const gltf=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(unpack(),'')
  const model=gltf.scene
  scene.add(model)
  model.traverse(node=>{
    if(node.isMesh&&!node.geometry.getAttribute('normal')){
      node.geometry.computeVertexNormals()
      node.material.flatShading=false
      node.material.needsUpdate=true
    }
  })
  const travel=model.getObjectByName('Travel')
  const feet=['Foot_L','Foot_R'].map(name=>model.getObjectByName(name))
  const clip=gltf.animations.find(c=>c.tracks.some(t=>t.name==='Travel.position'))
  if(!travel||!clip||!feet.every(Boolean))throw Error('The embedded animation is missing a required node.')
  const rootTrack=clip.tracks.find(t=>t.name==='Travel.position')
  const stride=rootTrack.values[rootTrack.values.length-1]-rootTrack.values[2]
  const mixer=new T.AnimationMixer(model)
  mixer.clipAction(clip).play()
  const duration=clip.duration, count=Math.round(duration*fps)
  const wrap=n=>T.MathUtils.euclideanModulo(n,duration)
  timeline.max=count-1
  $('count').textContent=count
  $('duration').textContent=duration.toFixed(2)+' s'
  $('ticks').style.backgroundSize=(100/(count-1))+'% 100%'

  const generator=new T.PMREMGenerator(renderer)
  const room=new RoomEnvironment()
  function environment(){
    scene.environment=generator.fromScene(room,0.04).texture
    scene.environmentIntensity=0.76
  }
  environment()
  scene.add(new T.HemisphereLight(0xdbeaff,0xa89587,0.62))
  function light(x,y,z,color,intensity){
    const source=new T.DirectionalLight(color,intensity)
    source.position.set(x,y,z)
    scene.add(source)
  }
  light(-3,5,4,0xfff2e6,2.05)
  light(2,3,-2,0xb2d5ff,3.15)
  light(3,-1,3,0xd4e7ff,0.64)
  light(-4,-1,-2,0x8fc1fa,0.84)

  // Ground grid repeats by exactly one stride across a loop, including manual seeks.
  const footPos=[new T.Vector3(),new T.Vector3()]
  const floorUniforms={
    displacement:{value:0},cell:{value:stride/Math.max(1,Math.round(stride))},
    footA:{value:footPos[0]},footB:{value:footPos[1]},base:{value:0}
  }
  const floor=new T.Mesh(new T.PlaneGeometry(48,48),new T.ShaderMaterial({
    vertexShader:$('groundVertex').textContent,fragmentShader:$('groundFragment').textContent,
    uniforms:floorUniforms,transparent:true,depthWrite:false,toneMapped:false
  }))
  floor.rotation.x=-Math.PI/2
  floor.position.y=-0.015
  scene.add(floor)

  const camera=new T.OrthographicCamera(-1,1,1,-1,0.05,200)
  const controls=new OrbitControls(camera,canvas)
  controls.minZoom=0.5
  controls.maxZoom=5
  controls.rotateSpeed=0.66
  controls.zoomSpeed=1.1
  controls.screenSpacePanning=true
  controls.enableDamping=false
  let selected=-1,playing=!matchMedia('(prefers-reduced-motion:reduce)').matches
  let time=0,lastTick=0,pending=0,lastFrame=-1,dirty=true
  const speed=$('speed')
  const pad=n=>String(n).padStart(2,'0')

  function pose(){
    // Preserve the mixer's previous value if the playhead lands on the same key.
    travel.position.z=floorUniforms.displacement.value
    mixer.setTime(time)
    floorUniforms.displacement.value=travel.position.z
    travel.position.z=0
    for(let i=0;i<2;i++)feet[i].getWorldPosition(footPos[i])
    const frame=Math.min(count-1,Math.floor(time*fps+0.00001))
    if(frame!==lastFrame){
      lastFrame=frame
      timeline.value=frame
      timeline.style.setProperty('--played',(100*frame/(count-1))+'%')
      timeline.setAttribute('aria-valuetext','第 '+(frame+1)+' 帧')
      $('frame').textContent=pad(frame+1)
    }
  }
  pose()
  floorUniforms.base.value=Math.min(footPos[0].y,footPos[1].y)
  function schedule(){
    if(!pending&&!document.hidden)pending=requestAnimationFrame(draw)
  }
  function refresh(){dirty=true;schedule()}
  function draw(stamp){
    pending=0
    if(playing){
      // Advancing by wall time lets slower graphics cards skip frames without slowing the walk.
      if(lastTick)time=wrap(time+Math.max(0,stamp-lastTick)*0.001*Number(speed.value))
      lastTick=stamp
      pose()
    }
    if(dirty||playing){
      renderer.render(scene,camera)
      dirty=false
      if(!status.hidden)status.hidden=true
    }
    if(playing)schedule()
  }
  function resize(){
    const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight)
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.8,Math.sqrt(2800000/(w*h))))
    renderer.setSize(w,h,false)
    // Fixed framing keeps the camera out of the gait. No per-frame vertex or box scans.
    const unit=Math.max(9.62/h,8.8/w)
    Object.assign(camera,{left:-w*unit/2,right:w*unit/2,bottom:-h*unit/2,top:h*unit/2})
    camera.updateProjectionMatrix()
    refresh()
  }
  function markSelected(i){
    selected=i
    document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.view===i)))
  }
  function view(i){
    controls.target.set(0,3.87,0)
    camera.position.set(...views[i]).setLength(32).add(controls.target)
    camera.zoom=1
    camera.updateProjectionMatrix()
    controls.update()
    markSelected(i)
    refresh()
  }
  function setPlay(on){
    if(playing&&!on&&lastFrame>=0){
      // Keep the paused pose identical to the same frame selected on the scrubber.
      time=lastFrame/fps
      pose()
      refresh()
    }
    playing=on
    lastTick=0
    $('play').title=playing?'暂停 (空格)':'播放 (空格)'
    $('play').setAttribute('aria-label',playing?'暂停':'播放')
    $('play').classList.toggle('paused',!playing)
    if(on)schedule()
  }
  function seek(frame){
    if(playing)setPlay(false)
    time=wrap(frame/fps)
    pose()
    refresh()
  }
  function fullscreen(){
    if(!document.fullscreenEnabled)return
    const mode=document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
    mode.catch(()=>{$('screen').hidden=true})
  }
  if(!document.fullscreenEnabled)$('screen').hidden=true
  document.addEventListener('fullscreenchange',()=>{
    $('screen').title=document.fullscreenElement?'退出全屏 (F)':'全屏 (F)'
    $('screen').setAttribute('aria-label',$('screen').title)
    $('screen').setAttribute('aria-pressed',String(!!document.fullscreenElement))
    resize()
  })
  $('screen').addEventListener('click',fullscreen)
  $('play').addEventListener('click',()=>setPlay(!playing))
  $('prev').addEventListener('click',()=>seek(lastFrame-1))
  $('next').addEventListener('click',()=>seek(lastFrame+1))
  timeline.addEventListener('pointerdown',()=>setPlay(false))
  timeline.addEventListener('input',()=>seek(+timeline.value))
  speed.addEventListener('change',()=>{lastTick=0;canvas.focus({preventScroll:true})})
  document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>view(+b.dataset.view)))
  canvas.addEventListener('dblclick',()=>view(0))
  controls.addEventListener('change',()=>{
    if(selected>=0){
      const offset=camera.position.clone().sub(controls.target).normalize()
      if(offset.dot(new T.Vector3(...views[selected]).normalize())<0.999995)markSelected(-1)
    }
    refresh()
  })
  window.addEventListener('keydown',event=>{
    if(event.metaKey||event.ctrlKey||event.altKey||event.target===speed)return
    if(event.code==='Space'){event.preventDefault();if(!event.repeat)setPlay(!playing)}
    if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
      event.preventDefault()
      seek(lastFrame+(event.key==='ArrowLeft'?-1:1))
    }
    if(event.target===timeline)return
    if(event.key==='Home'||event.key==='0')view(0)
    if(['1','2','3','4','5'].includes(event.key))view(+event.key-1)
    if(event.code==='KeyF'&&!event.repeat)fullscreen()
  })
  document.addEventListener('visibilitychange',()=>{lastTick=0;if(!document.hidden)refresh()})
  window.addEventListener('resize',resize)
  new ResizeObserver(resize).observe(canvas)
  canvas.addEventListener('webglcontextrestored',()=>{environment();lastTick=0;refresh()})
  resize()
  view(0)
  setPlay(playing)
}
main().catch(error=>{
  status.hidden=false
  status.textContent='无法显示模型。请使用支持 WebGL 2 的 Edge 或 Chrome 浏览器。'
  console.error(error)
})
`

const page=String.raw`<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline' 'wasm-unsafe-eval';style-src 'unsafe-inline';font-src data:;img-src data: blob:;connect-src data: blob:">
<title>KIT FOX · 废土版行走循环</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M2 3 9 7H15L22 3 20 14 12 22 4 14ZM5 12 10 14 12 19 14 14 19 12' stroke='%23ffab58' stroke-width='1.6' fill='none'/%3E%3C/svg%3E">
<style>
@font-face{font-family:BC;src:url(data:font/woff2;base64,__TITLE_FONT__) format('woff2');font-weight:700}
:root{color-scheme:dark;--accent:#ffab58;--type:#f3f4ef;--muted:#a1b4c0;--line:#b4dbef2b;--margin:clamp(15px,3.4vw,80px)}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(ellipse 76% 86% at 50% 47%,#3c4852,#1d2934 54%,#0e151e 95%);height:100vh;height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr) auto;color:var(--type);font:14px/1.4 "Microsoft YaHei UI","PingFang SC",sans-serif;overflow:hidden;user-select:none}
header,footer{position:relative;display:flex;align-items:center;justify-content:space-between;margin:0 var(--margin);gap:1rem}
header{padding:clamp(12px,2.3vh,32px) 0;border-bottom:1px solid var(--line)}
h1{font:700 clamp(26px,2.75vw,40px)/1 BC,sans-serif;margin:0;letter-spacing:.027em}
.title,.tools,.hint,nav{display:flex;align-items:center}
.title{gap:clamp(11px,1.3vw,26px)}
.title>span{color:var(--accent);display:flex;align-items:center;gap:10px;font:600 13px/1 Consolas,monospace;letter-spacing:.08em;border-right:1px solid #b4dbef49;padding-right:clamp(11px,1.3vw,26px)}
.title svg{width:24px;height:24px}
.title small{white-space:nowrap;font-size:12px;letter-spacing:.12em;color:var(--muted)}
svg{width:19px;height:19px;fill:none;stroke:currentColor;stroke-linecap:round;stroke-linejoin:round;stroke-width:1.6;pointer-events:none}
.tools{gap:9px}
button{appearance:none;background:none;border:1px solid transparent;border-radius:6px;display:inline-flex;gap:8px;align-items:center;justify-content:center;color:#d0dee4;font:inherit;white-space:nowrap;cursor:pointer;min-height:38px;padding:0 15px;touch-action:manipulation}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button:disabled{color:#607482;cursor:initial}
button:enabled:hover{color:white;background:#bfe8ff16}
button[hidden],[hidden]{display:none!important}
button[aria-pressed=true]{color:var(--accent);border-color:#ffab585c;background:#f3924514}
.tools>button{border-color:var(--line);font-size:13px}
#screen{padding:0;width:39px}
main{position:relative;min-height:0;isolation:isolate}
#surface{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none}
#surface:active{cursor:grabbing}
#status{position:absolute;inset:40% 8% auto;display:grid;place-content:center;text-align:center;color:var(--muted)}

nav{gap:4px}
nav button{min-width:58px;min-height:33px;padding:0 13px;font-size:13px}
.tools{gap:24px}
.title{white-space:nowrap}
#surface:focus{outline:none}
#screen{min-height:34px}
footer{border-top:1px solid var(--line);padding:clamp(14px,2.75vh,35px) 0;display:grid;grid-template-columns:auto minmax(80px,1fr) auto auto;gap:clamp(14px,2.4vw,40px)}
.transport{display:flex;align-items:center;gap:5px}
.transport button{width:38px;min-height:38px;padding:0;border-radius:50%}
.transport svg{width:18px;fill:currentColor;stroke-width:1}
#play{background:var(--accent);color:#151919;width:42px;height:42px}
#play:hover{background:#ffc17e}
#play:not(.paused) .playIcon,#play.paused .pauseIcon{display:none}
.playIcon{transform:translateX(1px)}
.track{position:relative;display:flex;align-items:center;min-width:0}
#ticks{position:absolute;inset:calc(50% - 8px) 7px auto;height:16px;pointer-events:none;background-image:linear-gradient(90deg,#90a3b449 1px,transparent 1px)}
#timeline{position:relative;appearance:none;cursor:pointer;background:none;margin:0;width:100%;height:36px;touch-action:none}
#timeline::-webkit-slider-runnable-track{background:linear-gradient(to right,var(--accent) var(--played),#506273 var(--played));height:4px;border-radius:4px}
#timeline::-webkit-slider-thumb{appearance:none;background:var(--accent);margin-top:-5px;height:14px;width:14px;border-radius:50%;box-shadow:0 0 0 3px #151f29}
#timeline::-moz-range-track{background:#506273;height:4px;border-radius:4px}
#timeline::-moz-range-progress{background:var(--accent);height:4px}
#timeline::-moz-range-thumb{background:var(--accent);height:14px;width:14px;border-radius:50%;border:none}
.readout{display:flex;align-items:center;gap:7px;white-space:nowrap;font:14px Consolas,monospace;color:#bdcbd7}
#frame{color:var(--accent);font-weight:600}
.metadata{display:flex;align-items:center;gap:11px;color:var(--muted);font:12px Consolas,monospace}
.metadata i{width:3px;height:3px;border-radius:50%;background:#8395a4}
#speed{appearance:auto;background:#15212b;border:1px solid #8cabc345;color:var(--type);border-radius:6px;padding:7px 10px;font:14px Consolas,monospace;cursor:pointer}
#speed:focus-visible,#timeline:focus-visible{outline:2px solid var(--accent);outline-offset:4px}
.details{position:absolute;top:2.8vh;left:var(--margin);display:flex;gap:11px;align-items:center;pointer-events:none}
.details>span{color:#d5e0e6;font-size:13px}
.details>span:before{content:'';display:inline-block;vertical-align:1px;background:var(--accent);border-radius:50%;width:7px;height:7px;margin-right:9px}
.hint{position:absolute;top:2.8vh;right:var(--margin);color:var(--muted);gap:7px;font-size:12px;pointer-events:none}
.hint svg{width:15px;height:17px}
@media(max-width:910px){
  nav button{min-width:49px;padding:0 9px}
  .title small,.hint{display:none}
  .tools{gap:12px}
  .details{top:1.7vh}
}
@media(max-width:730px){
  header{display:grid;grid-template-columns:1fr auto;gap:9px;padding:11px 0}
  .title{gap:10px}
  .title svg{width:20px;height:20px}
  .title>span{padding-right:9px;gap:7px;font-size:12px}
  .title small{display:inline;font-size:11px}
  .tools{display:contents}
  nav{grid-row:2;grid-column:1/-1;justify-content:space-between}
  nav button{flex:1;min-width:0;padding:0;font-size:12px}
  #screen{width:36px;min-height:32px}
  .details{top:10px;gap:8px}
  .details>span,.metadata{font-size:11px}
  footer{grid-template-columns:auto 1fr auto;gap:0 10px;padding:7px 0 13px}
  .track{grid-column:1/-1;grid-row:1}
  .transport{gap:3px}
  .transport button{width:34px;min-height:34px}
  #play{width:38px;height:38px}
  #speed{padding:6px 5px;font-size:12px}
  .readout{justify-self:center;font-size:12px;gap:4px}
}
@media(max-height:560px){
  header,footer{padding:6px 0}
  h1{font-size:23px}
  .details,.hint{display:none}
  nav button{min-height:29px}
  #play{width:34px;height:34px}
}
@media(max-height:560px) and (min-width:530px) and (max-width:730px){
  header{display:flex}
  .title small,.title>span{display:none}
  .tools{display:flex;gap:8px}
  nav button{min-width:48px}
  footer{grid-template-columns:auto minmax(75px,1fr) auto auto}
  .track{grid-column:2}
}
</style>
<body>
<header>
  <div class="title"><span><svg viewBox="0 0 24 24"><path d="M2 3 9 7H15L22 3 20 14 12 22 4 14ZM5 12 10 14 12 19 14 14 19 12"/></svg>Hi3D</span><h1>KIT FOX</h1><small>废土版</small></div>
  <div class="tools">
    <nav aria-label="视角">
      <button data-view="0" title="初始视角 (1)">复位</button>
      <button data-view="1" title="正面 (2)">正面</button>
      <button data-view="2" title="机甲自身左侧 (3)">左侧</button>
      <button data-view="3" title="机甲自身右侧 (4)">右侧</button>
      <button data-view="4" title="背面 (5)">背面</button>
    </nav>
    <button id="screen" title="全屏 (F)" aria-label="全屏" aria-pressed="false"><svg viewBox="0 0 24 24"><path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg></button>
  </div>
</header>
<main>
 <canvas id="surface" tabindex="0" aria-label="行走动画，可拖动旋转，滚轮缩放，右键拖动平移，双击复位"></canvas>
 <div class="details"><span>行走循环</span><div class="metadata">30 FPS<i></i><span id="duration">2.00 s</span></div></div>
 <div class="hint"><svg viewBox="0 0 24 24"><rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 6v4"/></svg>拖动旋转 · 滚轮缩放</div>
 <div id="status" role="status">正在载入模型与动画…</div>
</main>
<footer>
  <div class="transport">
   <button id="prev" title="上一帧 (←)" aria-label="上一帧"><svg viewBox="0 0 24 24"><path d="M5 5h1v14H5zM19 5 8 12l11 7z"/></svg></button>
   <button id="play" title="暂停 (空格)" aria-label="暂停"><svg class="pauseIcon" viewBox="0 0 24 24"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg><svg class="playIcon" viewBox="0 0 24 24"><path d="M5 4 19 12 5 20Z"/></svg></button>
   <button id="next" title="下一帧 (→)" aria-label="下一帧"><svg viewBox="0 0 24 24"><path d="M18 5h1v14h-1zM5 5l11 7L5 19z"/></svg></button>
  </div>
  <div class="track"><div id="ticks"></div><input type="range" id="timeline" min="0" max="59" step="1" value="0" aria-label="逐帧查看行走循环"></div>
  <div class="readout"><span id="frame">01</span>/<span id="count">60</span> 帧</div>
  <select id="speed" title="播放速度" aria-label="播放速度">
    <option value="0.25">0.25×</option><option value="0.5">0.5×</option><option value="0.75">0.75×</option><option value="1" selected>1×</option><option value="1.5">1.5×</option><option value="2">2×</option>
  </select>
</footer>
<script id="groundVertex" type="x-shader/x-vertex">
varying vec2 ground;
void main(){
  vec4 world=modelMatrix*vec4(position,1.);
  ground=world.xz;
  gl_Position=projectionMatrix*viewMatrix*world;
}
</script>
<script id="groundFragment" type="x-shader/x-fragment">
uniform float displacement;
uniform float cell;
uniform float base;
uniform vec3 footA;
uniform vec3 footB;
varying vec2 ground;
float contact(vec3 pos){
  float lift=smoothstep(.04,.54,pos.y-base);
  vec2 d=(ground-pos.xz-vec2(0.,.17))/vec2(.93,1.42);
  return exp(-dot(d,d)*(1.85-.92*lift))*(.83-.56*lift);
}
void main(){
  vec2 p=(ground+vec2(0.,displacement))/cell;
  vec2 aa=max(fwidth(p),vec2(.0001));
  vec2 line=1.-smoothstep(vec2(.0),aa*1.05,abs(fract(p-.5)-.5));
  float fade=1.-smoothstep(3.,12.,length(ground));
  float grid=max(line.x,line.y)*fade*.16;
  float ticks=(1.-smoothstep(.06,.085,abs(abs(ground.x)-3.72)))*line.y*fade*.77;
  float shade=max(contact(footA),contact(footB));
  shade=max(shade,.26*exp(-dot(ground,ground)*.13));
  float opacity=shade+(grid+ticks)*(1.-shade);
  vec3 col=(vec3(.55,.66,.73)*grid+vec3(1.,.62,.27)*ticks)*(1.-shade);
  gl_FragColor=vec4(col/max(opacity,.0001),opacity);
}
</script>
<script id="model" type="application/octet-stream">__GLB__</script>
<script>__SCRIPT__</script>
</body></html>`

const result=await build({
  stdin:{contents:script,resolveDir:dir,sourcefile:'walk-viewer.js'},
  write:false,bundle:true,minify:true,format:'iife',platform:'browser',target:'es2021',legalComments:'inline'
})
const [before,after]=page.replace('__TITLE_FONT__',titleFont)
  .replace('__SCRIPT__',()=>result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')).split('__GLB__')
const glb=readFileSync(resolve(dir,'KitFox-Walk.glb'))
const target=resolve(dir,'Inspect.html')
writeFileSync(target,before)
appendFileSync(target,glb.toString('base64'))
appendFileSync(target,after+'\n<!--\n'+licenses+'\n-->\n')
console.log('Built '+target)

