import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import mote from './models/mote.glb'
import sentry from './models/sentry.glb'
import rook from './models/rook.glb'
import kite from './models/kite.glb'
import anvil from './models/anvil.glb'
import vesper from './models/vesper.glb'
import {chassis,clamp,damp} from './data.js'
const models = []
const textureCache = {}
export function radial(kind='glow'){
 if(textureCache[kind])return textureCache[kind]
 const c=document.createElement('canvas'); c.width=c.height=128
 const ctx=c.getContext('2d'), g=ctx.createRadialGradient(64,64,0,64,64,64)
 const a=kind==='shadow'?[.98,.96,.77,.31,0]:kind==='smoke'?[.86,.8,.6,.2,0]:[1,.55,.20,.055,0]
 a.forEach((x,i)=>g.addColorStop([0,.18,.44,.72,1][i],'rgba(255,255,255,'+x+')'))
 ctx.fillStyle=g;ctx.fillRect(0,0,128,128)
 const tex=new T.CanvasTexture(c);tex.userData.keep=true
 return textureCache[kind]=tex
}
export function glow(color,size,opacity=.65,type='glow'){
 const s=new T.Sprite(new T.SpriteMaterial({map:radial(type),color,transparent:true,blending:type==='glow'?T.AdditiveBlending:T.NormalBlending,opacity,depthWrite:false,toneMapped:false}))
 s.scale.setScalar(size);return s
}
export async function loadModels(){
 const loader=new GLTFLoader()
 await Promise.all([rook,kite,anvil,vesper,mote,sentry].map(async(bytes,i)=>{
  const gltf=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
  const object=gltf.scene
  object.traverse(n=>{if(n.isMesh){
    n.castShadow=n.receiveShadow=true;n.geometry.userData.keep=true
    n.material.envMapIntensity=.55
  }})
  models[i]=object
 }))
}
export function makeRig(i,enemy=false,boss=false){
 const root=new T.Group(),obj=models[i].clone()
 root.add(obj)
 const mats=new Map(),parts={}
 obj.traverse(n=>{
  if(n.name)parts[n.name]=n
  if(!n.isMesh)return
  if(!mats.has(n.material)){
   const m=n.material.clone()
   if(enemy&&i<4){
    if(/shell/i.test(m.name))m.color.set(boss?0xffb577:0xbc5e58)
    if(/trim/i.test(m.name))m.color.set(boss?0xffbe35:0xd02b21)
    if(/glow/i.test(m.name)){m.emissive.set(0xff2008);m.color.set(0xff3020)}
   }
   m.userData.base=m.emissive.clone()
   mats.set(n.material,m)
  }
  n.material=mats.get(n.material)
 })
 if(i<4)for(const k of ['Hull','HipL','HipR','KneeL','KneeR','FootL','FootR','ArmL','ArmR']){
  if(!parts[k])throw Error('Missing joint '+k+' / '+chassis[i].id)
  parts[k].userData.start=parts[k].position.clone()
 }
 const bounds=new T.Box3().setFromObject(obj)
 const height=bounds.max.y
 const rig={model:i,root,obj,parts,height,mats:[...mats.values()],stride:0,step:0,blend:0,kick:0,flash:0}
 rig.socket=(key)=>parts[key].getWorldPosition(new T.Vector3())
 return rig
}
export function pose(r,dt,t,move=0,air=0,torso=0,pitch=0,strafe=0,cloaked=false){
 const p=r.parts
 if(r.model>=4){
  p.Hull.rotation.x=r.model===5?pitch*.55:Math.sin(t*2.3)*.055
  if(r.model===4){
   let sign=1
   for(const k of ['RotorFL','RotorFR','RotorBR','RotorBL']){p[k].rotation.y+=dt*31*sign;sign*=-1}
  }
  for(const mat of r.mats){mat.emissive.copy(mat.userData.base);mat.emissive.r+=r.flash}
  r.flash=Math.max(0,r.flash-dt*9)
  return false
 }
 r.blend=damp(r.blend,Math.abs(move),12,dt)
 r.stride+=dt*move*6.8
 const m=r.blend*(1-air),a=Math.sin(r.stride),b=Math.cos(r.stride)
 p.Hull.position.y=p.Hull.userData.start.y+Math.sin(t*1.9)*.026-(1-Math.abs(b))*.13*m+.04*air
 p.Hull.rotation.set(-.058*m+pitch*.33,torso+.035*m*a,-.04*m*b+strafe*.06,'YXZ')
 let stepped=false
 for(const side of ['L','R']){
  const d=side==='L'?1:-1, lift=Math.max(0,-b*d)*m
  const thigh=a*d*.41*m+lift*.45+air*(.36+d*.24)+.065
  const shin=-.15-lift*.78-air*(.75+d*.16)
  p['Hip'+side].rotation.set(thigh,0,-.042*d-strafe*.08)
  p['Knee'+side].rotation.x=shin
  p['Foot'+side].rotation.x=-thigh-shin-lift*.23
  const arm=p['Arm'+side]
  arm.rotation.set(Math.sin(t*1.9+d)*.014 +pitch*.67-.046*m*a*d+.14*r.kick,0,-.035*d)
  arm.position.z=arm.userData.start.z+.15*r.kick
 }
 r.kick=damp(r.kick,0,12,dt)
 const step=Math.floor(r.stride/Math.PI+.45)
 if(step!==r.step&&m>.38)stepped=true
 r.step=step
 if(r.flash>0||r.wasFlash||cloaked!==r.cloak){
  for(const mat of r.mats){
   mat.emissive.copy(mat.userData.base)
   
   if(r.flash>0){mat.emissive.r+=r.flash;mat.emissive.g+=r.flash*.31;mat.emissive.b+=r.flash*.13}
   if(cloaked!==r.cloak){mat.transparent=cloaked;mat.opacity=cloaked?.19:1;mat.needsUpdate=true}
  }
  r.cloak=cloaked;r.wasFlash=r.flash>0;r.flash=Math.max(0,r.flash-dt*9)
 }
 return stepped
}
export function disposeTree(obj){
 const resources=new Set()
 obj.traverse(n=>{
  if(n.geometry&&!n.isSprite)resources.add(n.geometry)
  if(n.material)for(const m of [].concat(n.material)){
   resources.add(m);if(m.map)resources.add(m.map)
  }
  if(n.shadow)n.shadow.dispose()
 })
 resources.forEach(r=>{if(!r.userData?.keep)r.dispose()})
 obj.removeFromParent()
}


