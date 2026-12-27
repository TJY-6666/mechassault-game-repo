import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import plates from '../../tmp/summoner-reference/Summoner-Plates.glb'
import lod0 from '../../tmp/summoner-reference/Summoner-Plates-LOD0.glb'
import lod1 from '../../tmp/summoner-reference/Summoner-Plates-LOD1.glb'
import lod2 from '../../tmp/summoner-reference/Summoner-Plates-LOD2.glb'
import lod3 from '../../tmp/summoner-reference/Summoner-Plates-LOD3.glb'
import stats from '../../tmp/summoner-reference/plate-lods.json'
import ramMaster from '../../tmp/summoner-reference/Summoner-Rams-Master.glb'
import ram0 from '../../tmp/summoner-reference/Summoner-Rams-LOD0.glb'
import ram1 from '../../tmp/summoner-reference/Summoner-Rams-LOD1.glb'
import ram2 from '../../tmp/summoner-reference/Summoner-Rams-LOD2.glb'
import ram3 from '../../tmp/summoner-reference/Summoner-Rams-LOD3.glb'
import rams from '../../tmp/summoner-reference/ram-fit.json'
import axes from '../../tmp/summoner-reference/axes.bin'
import {clips,names,fps,drives} from '../../tmp/summoner-reference/points.json'
import points from '../../tmp/summoner-reference/points.bin'
const rotations=new Float32Array(axes.buffer,axes.byteOffset,axes.byteLength/4)
const samples=new Float32Array(points.buffer,points.byteOffset,points.byteLength/4)
const el=id=>document.getElementById(id)
const canvas=document.querySelector('canvas')
if(location.protocol==='file:')document.querySelector('header a').href='Summoner-Views.html'
const scene=new T.Scene()
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
const camera=new T.OrthographicCamera(-1,1,1,-1,.01,15)
const controls=new OrbitControls(camera,canvas)
controls.enablePan=false
controls.minZoom=.55
controls.maxZoom=18
controls.maxPolarAngle=Math.PI*.61
function size() {
  const w=canvas.clientWidth,h=canvas.clientHeight
  const height=Math.max(1.55,1.14*h/w)
  camera.top=height/2
  camera.bottom=-height/2
  camera.left=-height*w/h/2
  camera.right=-camera.left
  camera.updateProjectionMatrix()
  renderer.setSize(w,h,false)
}
new ResizeObserver(size).observe(canvas)
size()
const views=[[-1.85,.86,3],[0,.22,3],[-3,.17,0],[0,.22,-3],[3,.17,0]]
let guideReady=false
const buttons=[...document.querySelectorAll('nav button')]
buttons.forEach((btn,i)=>btn.onclick=()=>{
  el('detail').value=''
  if(guideReady)inspection()
  controls.target.set(0,.04,0)
  camera.position.set(...views[i])
  camera.zoom=1
  camera.updateProjectionMatrix()
  controls.update()
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)))
})
buttons[0].click()
controls.addEventListener('start',()=>buttons.forEach(b=>b.removeAttribute('aria-pressed')))
scene.add(new T.HemisphereLight(0xf3fdff,0x959996,2.1))
for(const [x,y,z,power] of [[3,4,2,2.55],[-2,2,-3,2.1],[-1,.85,3,2.1]]){
  const light=new T.DirectionalLight(0xffffff,power)
  light.position.set(x,y,z)
  scene.add(light)
}
const guide=new T.Group()
scene.add(guide)
const grid=new T.GridHelper(5,50,0x42676f,0x2c4549)
grid.position.y=-.503
guide.add(grid)
const color={body:0x88a5b3,metal:0xdde8e3,socket:0xffb24e,hydraulic:0x50e7db,fixed:0x456477}
const materials={}
for(const [key,value] of Object.entries(color)){
  materials[key]=new T.MeshStandardMaterial({color:value,roughness:.39,metalness:.26})
}
const V=()=>new T.Vector3()
const poses=Object.fromEntries(names.map(name=>[name,V()]))
const updates=[]
const sphere=new T.SphereGeometry(1,20,14)
const rod=new T.CylinderGeometry(1,1,1,16)
const unit=new T.Vector3(0,1,0)
function object(geometry,mat) {
  const mesh=new T.Mesh(geometry,materials[mat])
  guide.add(mesh)
  return mesh
}
function link(a,b,r=.012,mat='body',length){
  const part=object(rod,mat),u=poses[a],v=poses[b],axis=V()
  if(!u||!v)throw new Error('缺少骨骼 '+a+' '+b)
  updates.push(()=>{
    axis.subVectors(v,u)
    const span=length??axis.length()
    part.scale.set(r,span,r)
    part.quaternion.setFromUnitVectors(unit,axis.normalize())
    part.position.copy(u).addScaledVector(axis,span/2)
  })
}
function joint(key,r=.022,mat='metal'){
  const part=object(sphere,mat)
  part.scale.setScalar(r)
  updates.push(()=>part.position.copy(poses[key]))
}
link('Pelvis','Chassis',.039)
link('Chassis','Tower',.021)
link('Chassis','Roof',.018)
link('Chassis','Engine',.018)
joint('Chassis',.052)
joint('Pelvis',.045)
joint('Roof',.035)
joint('Engine')
joint('Tower',.031)
// Keep the end of the guide behind the 66 px floors, inside the 98 px drum.
link('Tower','Socket.Bank05',.021,'fixed',.120)
const sides=['.L','.R']
const standing=clips.find(c=>c.key==='Idle').start
const read=(key,index)=>V().fromArray(samples,(names.length*index+names.indexOf(key))*3)
const lengths=[]
for (const s of sides){
  const pin='UpperPin'+s, end='LowerPin'+s
  const original=read(pin,standing).distanceTo(read(end,standing))
  lengths.push(original)
  for(const [a,b] of [['Thigh','Pelvis'],['Shoulder','Chassis'],['Jet','Engine']]){
    link(a+s,b,.018)
  }
  for(const [a,b,r] of [['Shoulder','Pod',.018],['Thigh','Shin',.024],['Shin','Foot',.020],
    ['Thigh','UpperPin',.007],['Shin','LowerPin',.007],['Jet','Socket.Thruster',.015]]){
    link(a+s,b+s,r)
  }
  joint('Socket.Thruster'+s,.016,'socket')
  for(const k of ['Thigh','Foot','Shin','Pod','Shoulder'])joint(k+s,.029)
  for(const label of s==='.L'?['MuzzleHigh']:['MuzzleHigh','MuzzleLow']){
    link('Pod'+s,label+s,.012)
    link(label+s,'Socket.'+label+s,.012,'fixed',.036)
  }
  const foot=i=>'Sole'+i+s
  for(const [i,j] of [[0,1],[1,3],[3,2],[2,0]]){
    link(foot(i),foot(j),.006)
    link('Foot'+s,foot(i),.004,'fixed')
    joint(foot(i),.008)
  }
}
const detail=el('detail')
const lod=el('lod')
let fitted=[]
const hydraulic=()=>detail.value.startsWith('Ram.')?detail.value.slice(-2):''
const cut=el('cut'), plane=new T.Plane(), focus=V(), normal=V(), direction=V()
const inSection=()=>cut.getAttribute('aria-pressed')==='true'
function updateSection(){
  const side=hydraulic()
  if(!side||!inSection())return
  // Cut only the casing. Rotate the plane around the actual moving rod,
  // so the piston stays visible when orbiting to the other side.
  direction.subVectors(poses['LowerPin'+side],poses['UpperPin'+side]).normalize()
  camera.getWorldDirection(normal)
  normal.addScaledVector(direction,-normal.dot(direction))
  if(normal.lengthSq()<1e-7)normal.set(1,0,0).projectOnPlane(direction)
  plane.setFromNormalAndCoplanarPoint(normal.normalize(),focus)
}
function inspection(){
  const s=hydraulic()
  guide.visible=!s
  el('gauge').hidden=cut.hidden=!s
  renderer.localClippingEnabled=!!s&&inSection()
  for(const item of fitted){
    item.part.visible=!s||(item.isRam&&item.anchor.endsWith(s))
  }
}
cut.onclick=()=>{
  cut.setAttribute('aria-pressed',String(!inSection()))
  inspection()
}
const matrix=new T.Matrix4()
function positionParts(offset){
  for(const {part,channel,anchor} of fitted){
    const k=(offset*drives.length+channel)*9, r=rotations
    matrix.set(r[k],r[k+1],r[k+2],0,r[k+3],r[k+4],r[k+5],0,r[k+6],r[k+7],r[k+8],0,0,0,0,1)
    part.position.copy(poses[anchor])
    part.quaternion.setFromRotationMatrix(matrix)
  }
  if(detail.value){
    const s=hydraulic()
    const target=s?focus.lerpVectors(poses['UpperPin'+s],poses['LowerPin'+s],.5):poses[detail.value]
    if(s){
      const span=poses['UpperPin'+s].distanceTo(poses['LowerPin'+s])*rams.scale
      const t=rams.levels[lod.selectedIndex].travel[s]
      const overlap=t.barrel+t.rod-span
      const fraction=overlap/t.boreDepth
      el('fill').style.width=(100*fraction)+'%'
      el('depth').textContent=(100*fraction).toFixed(1)+'%'
      el('reserve').textContent=(100*(1-fraction)).toFixed(1)+'%'
    }
    camera.position.sub(controls.target).add(target)
    controls.target.copy(target)
  }
}
const loader=new GLTFLoader()
const models=[plates,lod0,lod1,lod2,lod3]
const linkage=[ramMaster,ram0,ram1,ram2,ram3]
async function loadLevel(data,index) {
  const assembly=new T.Group()
  const parts=[]
  let triangles=0
  for(const isRam of [false,true]){
    const file=isRam?linkage[index]:data
    const {scene:loaded}=await loader.parseAsync(file.slice().buffer,'')
    if(loaded.children.length!==(isRam?8:3))throw new Error('试装件数量不符')
    let count=0
    for(const part of loaded.children){
      const anchor=(isRam?'':'Socket.')+part.userData.anchor
      const drive=part.userData.drive,channel=drives.indexOf(drive)
      if(!poses[anchor]||channel<0)throw new Error('试装件与联动轴不匹配')
      if(drive.startsWith('Cylinder.')){
        part.material=part.material.clone()
        part.material.clippingPlanes=[plane]
        part.material.side=T.DoubleSide
      }
      parts.push({part,channel,anchor,isRam})
      part.traverse(child=>{if(child.isMesh)count+=child.geometry.index.count/3})
    }
    const expected=isRam?rams.levels[index].triangles:(index===0?stats.sourceTriangles:stats.levels[index-1].triangles)
    if(count!==expected)throw new Error('试装件面数与报告不符')
    triangles+=count
    assembly.add(loaded)
  }
  assembly.visible=false
  return {assembly,parts,triangles}
}
Promise.all(models.map(loadLevel)).then(levels=>{
  for(const [i,{assembly,triangles}] of levels.entries()){
    scene.add(assembly)
    lod.add(new Option((i===0?'高模':'LOD'+(i-1))+' · '+triangles.toLocaleString('en-US')+' 面',String(i)))
  }
  lod.onchange=()=>{
    const current=levels[lod.selectedIndex]
    for(const level of levels)level.assembly.visible=level===current
    fitted=current.parts
    inspection()
    positionParts(active.start+frame)
  }
  lod.onchange()
  guideReady=true
  detail.disabled=lod.disabled=false
  if(location.hash==='#hydraulics'){
    select.value='Heavy Landing'
    select.onchange()
    detail.value='Ram.L'
    detail.onchange()
    el('speed').value='0.5×'
  }
}).catch(error=>{
  console.error(error)
  el('controls').textContent='试装件读取失败，请重新打开预览。'
})
detail.onchange=()=>{
  if(!detail.value){buttons[0].click();return}
  buttons.forEach(b=>b.removeAttribute('aria-pressed'))
  inspection()
  const s=hydraulic()
  positionParts(active.start+frame)
  camera.position.copy(controls.target).add(s?new T.Vector3(s==='.L'?2.85:-2.85,.16,1.25):new T.Vector3(-1.2,.67,3))
  camera.zoom=Math.min(13,Math.min(camera.top-camera.bottom,camera.right-camera.left)/(s ? .367 : detail.value==='Socket.Bank05' ? .27 : .227))
  camera.updateProjectionMatrix()
  controls.update()
}
const select=el('clip'),scrub=el('scrub'),play=el('play')
clips.forEach(c=>select.add(new Option(c.label,c.key)))
let active,frame=0,playing=true,seconds=0
function draw(i) {
  frame=i
  const offset=active.start+i
  const {x,z}=read('Root',offset)
  grid.position.x=-x%1
  grid.position.z=-z%1
  names.forEach((key,k)=>{
    const p=poses[key].fromArray(samples,3*(offset*names.length+k))
    p.x-=x
    p.z-=z
  })
  for (const update of updates)update()
  positionParts(offset)
  const stretch=sides.map((s,k)=>(100*poses['UpperPin'+s].distanceTo(poses['LowerPin'+s])/lengths[k]).toFixed(1)+'%')
  el('report').textContent='液压销距　左 '+stretch[0]+'　右 '+stretch[1]
  el('frame').textContent=String(i).padStart(4,'0')+' / '+String(active.frames).padStart(4,'0')+' F'
  scrub.value=i
}
function setPlay(v){playing=v;play.textContent=v?'暂停':'播放'}
select.onchange=()=>{
  active=clips.find(c=>c.key===select.value)
  scrub.max=active.frames
  seconds=0
  draw(0)
}
select.value='Walk In Place'
select.onchange()
play.onclick=()=>setPlay(!playing)
function step(i){setPlay(false);draw(Math.min(active.frames,Math.max(0,i)))}
scrub.oninput=()=>step(Number(scrub.value))
el('prev').onclick=()=>step(frame-1)
el('next').onclick=()=>step(frame+1)
window.addEventListener('keydown',e=>{
  if(e.target.matches('select,input')||e.ctrlKey||e.metaKey||e.altKey)return
  if(e.key==='ArrowLeft')step(frame-1)
  else if(e.key==='ArrowRight')step(frame+1)
  else if(e.code==='Space'&&!e.target.matches('button'))setPlay(!playing)
  else return
  e.preventDefault()
})
let last=performance.now()
function animate(now){
  if(playing){
    seconds+=Math.min(0.1,(now-last)/1000)*fps*parseFloat(el('speed').value)
    if(seconds>=1){
      draw((frame+Math.floor(seconds))%active.frames)
      seconds%=1
    }
  }
  last=now
  updateSection()
  renderer.render(scene,camera)
  requestAnimationFrame(animate)
}
requestAnimationFrame(animate)
