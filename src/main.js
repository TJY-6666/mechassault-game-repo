import * as T from 'three'
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js'
import {loadModels} from './mech.js'
import {Hangar} from './hangar.js'
import {Sound} from './sound.js'
import {Battle} from './battle.js'
import {Input} from './input.js'
import {UI,$} from './ui.js'
import {drawHUD} from './hud.js'
import {clamp} from './data.js'
const key='riftguard.local.1'
const cfg={mech:0,coop:false,rival:2,mission:0,theme:0,difficulty:1,sensitivity:1,quality:1,muted:false,shake:true,cleared:[],best:0}
try{Object.assign(cfg,JSON.parse(localStorage.getItem(key)||'{}'))}catch{}
function save(){try{localStorage.setItem(key,JSON.stringify(cfg))}catch{}}
const sound=new Sound()
let renderer,ui,hangar,input,env,mode='loading',battle=null,menuTime=0,prev=0,drag=null,dirty=true
const canvas=$('world'),hud=$('hud')
const ctx=hud.getContext('2d')
function resize(){
 dirty=true
 const w=innerWidth,h=innerHeight
 const ratio=Math.min(devicePixelRatio,[.79,1.25,2][cfg.quality],Math.sqrt([1080000,2304000,4608000][cfg.quality]/w/h))
 renderer.shadowMap.enabled=cfg.quality!==0
 renderer.setPixelRatio(ratio);renderer.setSize(w,h,false)
 hangar.resize(w,h)
 const d=Math.min(2,devicePixelRatio)
 hud.width=w*d;hud.height=h*d;ctx.setTransform(d,0,0,d,0,0)
 if(battle){
  battle.players.forEach(u=>{u.camera.aspect=(battle.split?w/2:w)/h;u.camera.updateProjectionMatrix()})
 }
}
function pause(){
 if(mode!=='battle'||battle.result)return
 mode='pause';input.release();sound.setMode('pause');ui.show('pause',battle);canvas.classList.remove('play')
}
function start(){
 mode='battle';document.activeElement?.blur();ui.hide();$('hangar').hidden=true;canvas.classList.add('play');input.lock()
 sound.setMode('battle');sound.play('deploy')
 battle?.dispose();battle=new Battle(env,sound,{...cfg})
 resize();prev=performance.now()
}
function home(){
 mode='menu';sound.setMode('menu');input.release();canvas.classList.remove('play')
 ui.hide();battle?.dispose();battle=null
 $('hangar').hidden=false;ctx.clearRect(0,0,innerWidth,innerHeight)
 hangar.select(cfg.mech);ui.refresh();resize()
}
function end(){
 mode='result';input.release();canvas.classList.remove('play')
 if(battle.result.won&&cfg.mission<6&&!cfg.cleared.includes(cfg.mission))cfg.cleared.push(cfg.mission)
 if(cfg.mission===6)cfg.best=Math.max(cfg.best,battle.wave)
 save();sound.setMode(battle.result.won?'win':'lose')
 ui.show('result',battle)
}
function action(go,i){
 sound.unlock()
 if(!['mute','deploy','next'].includes(go))sound.play('click',.6)
 if(go==='home')home()
 if(go==='close'){
  if(mode==='pause'&&ui.panel==='pause')go='resume'
  else if(mode==='pause')ui.show('pause',battle)
  else if(mode==='menu')ui.hide()
 }
 if(go==='resume'){
  mode='battle';ui.hide();input.lock();canvas.classList.add('play');sound.setMode('battle');prev=performance.now()
 }
 if(go==='next'){cfg.mission++;go='deploy'}
 if(go==='deploy')start()
 if(go==='mech'){cfg.mech=i;hangar.select(i)}
 if(['missions','controls','settings','gear'].includes(go))ui.show(go,battle)
 if(['mission','rival','theme','coop','difficulty','quality','audio','shake','mute'].includes(go)){
  if(go==='mute'||go==='audio'){cfg.muted=go==='mute'?!cfg.muted:!i;sound.mute(cfg.muted)}
  else if(go==='shake'){cfg.shake=!!i;if(battle)battle.opts.shake=cfg.shake}
  else cfg[go]=i
  if(go==='quality')resize()
  if(ui.panel)ui.show(ui.panel,battle)
 }
 if(go==='fullscreen'){
  if(document.fullscreenElement)document.exitFullscreen().catch(()=>{})
  else document.documentElement.requestFullscreen?.().catch(()=>{})
 }
 if(mode==='menu')ui.refresh()
 save()
}
function renderBattle(){
 const w=innerWidth,h=innerHeight,ww=battle.split?Math.floor(w/2):w
 ctx.clearRect(0,0,w,h)
 if(battle.split)renderer.setScissorTest(true)
 battle.players.forEach((u,i)=>{
  const c=u.camera
  if(c.aspect!==ww/h){c.aspect=ww/h;c.updateProjectionMatrix()}
  renderer.setViewport(i*ww,0,ww,h)
  if(battle.split)renderer.setScissor(i*ww,0,ww,h)
  renderer.render(battle.scene,c)
  ctx.save();ctx.translate(i*ww,0);ctx.beginPath();ctx.rect(0,0,ww,h);ctx.clip();drawHUD(ctx,battle,u,ww,h);ctx.restore()
 })
 if(battle.split){renderer.setScissorTest(false);ctx.fillStyle='#10151a';ctx.fillRect(ww-2,0,4,h)}
 renderer.setViewport(0,0,w,h)
}
function loop(now){
 if(mode==='menu'&&!dirty&&now-prev<1000/45){requestAnimationFrame(loop);return}
 const dt=clamp((now-prev)*.001,.0001,.06)
 prev=now
 if(mode==='menu'){
  menuTime+=dt;hangar.tick(dt,menuTime);renderer.render(hangar.scene,hangar.camera)
 }else if(mode==='battle'){
  const controls=input.read(dt,battle.split)
  if(mode==='battle'){
   const steps=Math.ceil(dt*60)
   for(const c of controls){c.dx/=steps;c.dy/=steps}
   for(let i=0;i<steps;i++){
    battle.tick(dt/steps,controls)
    for(const c of controls){c.cycle=0;c.dash=c.special=false}
   }
   renderBattle()
   if(battle.result&&battle.t>battle.result.time+1.25)end()
  }
 }else if(battle&&dirty)renderBattle()
 dirty=false
 sound.tick(dt,battle?clamp(battle.bots.length*.26+(battle.players[0].hurt>0?.4:0)+(battle.split?.62:0)):0)
 requestAnimationFrame(loop)
}
async function init(){
 renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'})
 renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
 const gen=new T.PMREMGenerator(renderer),room=new RoomEnvironment()
 env=gen.fromScene(room,.04).texture;gen.dispose();room.dispose()
 sound.mute(cfg.muted)
 await loadModels()
 hangar=new Hangar(env)
 input=new Input(canvas,pause,()=>mode==='battle'&&!battle?.result,()=>cfg.sensitivity)
 ui=new UI(cfg,hangar.portraits(renderer),action)
 window.addEventListener('resize',resize)
 window.addEventListener('keydown',e=>{
  if(e.repeat||e.ctrlKey||e.metaKey||e.altKey)return
  if(e.code==='KeyM')action('mute')
  if(e.code==='KeyF')action('fullscreen')
  if(e.code==='Escape'&&mode!=='battle'&&mode!=='result'&&ui.panel&&ui.panel!=='pause')action('close')
  if(mode==='menu'&&!ui.panel&&document.activeElement.tagName!=='INPUT'){
   if(e.code==='ArrowLeft'||e.code==='ArrowRight'){e.preventDefault();action('mech',(cfg.mech+(e.code==='ArrowRight'?1:3))%4)}
   if(e.code==='Enter'&&document.activeElement.tagName!=='BUTTON')action('deploy')
  }
 })
 document.body.addEventListener('input',e=>{if(e.target.id==='sensitivity'){cfg.sensitivity=+e.target.value;$('sens').textContent=cfg.sensitivity.toFixed(1);save()}})
 document.body.addEventListener('pointerover',e=>{if(e.target.closest('button'))sound.play('hover',.44)})
 canvas.addEventListener('pointerdown',e=>{
  if(mode==='menu'&&!ui.panel){drag=e.clientX;canvas.setPointerCapture(e.pointerId)}
 })
 canvas.addEventListener('pointermove',e=>{if(drag!==null){hangar.target+=(e.clientX-drag)*.009;drag=e.clientX}})
 canvas.addEventListener('lostpointercapture',()=>drag=null)
 home();$('loader').hidden=true
 if(__QA__)window.inspectGame={get battle(){return battle},get mode(){return mode},cfg,input,renderer,hangar,action}
 requestAnimationFrame(loop)
}
init().catch(err=>{console.error(err);$('status').textContent='Unable to start. Open this file in Edge or Chrome with WebGL 2 available. '+err.message})

