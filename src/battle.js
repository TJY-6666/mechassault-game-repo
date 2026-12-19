import * as T from 'three'
import {chassis,systems,operation,clamp,damp,angle,TAU} from './data.js'
import {makeRig,pose,glow,radial,disposeTree} from './mech.js'
import {FX} from './fx.js'
import {createWorld} from './world.js'
import {Nav} from './nav.js'
import {tower,pickup} from './props.js'
const V=T.Vector3,up=new V(0,1,0)
const random=n=>(Math.random()-.5)*n*2
const forward=yaw=>new V(-Math.sin(yaw),0,-Math.cos(yaw))
const right=yaw=>new V(Math.cos(yaw),0,-Math.sin(yaw))
const dir=(yaw,pitch)=>forward(yaw).multiplyScalar(Math.cos(pitch)).setY(Math.sin(pitch))
const from=(x,z,y=0)=>new V(x,y,z)
const idRange=(v)=>Math.max(0,v)
const flat=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
const point=u=>u.p.clone().addScaledVector(up,u.h*.55)
const bearing=d=>Math.atan2(-d.x,-d.z)
const visible=u=>u.hp>0&&!(u.spec==='cloak'&&u.active>0)
const hitBox=(a,n,b,k=0)=>{
 let near=0,far=Infinity
 for(const axis of ['x','z','y']){
  const q=axis==='x'?b.x-b.w/2:axis==='z'?b.z-b.d/2:0
  const end=axis==='x'?b.x+b.w/2:axis==='z'?b.z+b.d/2:b.h
  if(Math.abs(n[axis])<1e-7){if(a[axis]<q-k||a[axis]>end+k)return Infinity;continue}
  const one=(q-k-a[axis])/n[axis],two=(end+k-a[axis])/n[axis]
  near=Math.max(near,Math.min(one,two));far=Math.min(far,Math.max(one,two))
  if(near>far)return Infinity
 }
 return near
}
const machines=[...chassis,
 {id:'mote',hp:168,cool:20,speed:21,kit:['pulse','burst','pulse']},
 {id:'sentry',hp:296,cool:16,speed:0,kit:['lance','volley','burst']}]
const levels=[.62,1,1.48]
export class Battle{
 constructor(env,sound,opts){
  this.sound=sound;this.opts=opts
  const op=this.op=operation(opts.mission,opts.theme),kind=op.kind
  this.scene=new T.Scene()
  this.scene.environment=env;this.scene.environmentIntensity=op.theme===2?.42:.73
  this.world=createWorld(this.scene,op.theme)
  this.blocks=this.world.blocks
  this.nav=new Nav(this.blocks)
  this.fx=new FX(this.scene)
  this.players=[];this.bots=[];this.targets=[];this.drops=[];this.shots=[];this.rings=[];this.dead=[]
  this.wave=0;this.t=0;this.kills=0;this.score=0;this.captures=0;this.reinforce=10;this.nextWave=0;this.duel=kind==='duel';this.mult=levels[opts.difficulty]
  this.coop=!!opts.coop&&!this.duel;this.split=this.coop||this.duel
  this.result=null;this.toast='';this.noticeTime=0;this.round=1;this.wins=[0,0]
  this.players.push(this.spawn(opts.mech,0,78,0))
  if(this.coop){this.players[0].p.x=-3.5;this.players.push(this.spawn(opts.rival,3.5,78,1))}
  if(this.duel)this.players.push(this.spawn(opts.rival,0,-78,1))
  if(kind==='raid'||kind==='boss'){
   this.structure('relay',-64,-60);this.structure('relay',64,-60)
   if(kind==='raid')this.structure('relay',0,0)
   this.patrol(kind==='boss'?[1,0,3]:[0,1],true)
   this.spawn(5,-55,-47);this.spawn(5,56,-47)
  }else if(kind==='capture'){
   this.structure('zone',-62,34);this.structure('zone',64,-60)
   this.patrol([1,0,4],true)
   this.spawn(4,-55,16);this.spawn(5,55,-52)
  }else if(kind==='defend'){
   this.structure('beacon',0,0);this.players.forEach(u=>u.p.z=27);this.waveStart()
  }else if(kind==='hunt'){
   this.spawn(2,-64,-60,-1,1.22,'Warden I')
   this.spawn(3,64,-60,-1,1.22,'Warden II')
   this.patrol([0,4],true)
   this.spawn(5,0,-30)
  }else if(this.duel){
   this.drop(from(-62,34),'heal');this.drop(from(62,34),'heal');this.drop(from(0,0),'upgrade')
  }else this.waveStart()
  this.alert(op.name,2.3)
  this.players.forEach(p=>{this.camera(p);p.rig.root.position.copy(p.p);p.rig.root.rotation.y=p.yaw})
 }
 alert(text,time=1.6){this.toast=text;this.noticeTime=time}
 spawn(idx,x,z,player=-1,scale=1,label=''){
  const bot=player<0,enemy=bot||player===1&&this.duel
  const rig=makeRig(idx,enemy,!!label),c=machines[idx]
  const place=this.nav.free(x,z,scale*2),p=from(place.x,place.z)
  if(idx===4)p.y=8.4
  const hp=bot?Math.round((label?label==='Crown'?980:480:c.hp*.385)*(this.opts.difficulty===0?.83:1)*(this.coop?1.48:1)*(this.op.kind==='survival'?Math.min(2,.92+this.wave*.075):1)):c.hp
  const u={idx,c,player,bot,label,rig,p,scale,team:enemy?1:0,h:rig.height*scale,hp,maxHp:hp,vel:new V(),yaw:enemy?Math.PI:0,pitch:-.078,air:false,vy:0,jet:1,jetting:false,stun:0,heat:0,hot:false,active:0,abilityCD:0,spec:c.ability,dash:0,dashCD:0,boost:new V(),slot:0,cd:[0,0,0],rank:[1,1,1],sequence:0,walk:0,lean:0,side:1,brain:0,rethink:0,attack:1.75+Math.random(),pulse:5,shake:0,hit:0,hurt:0,damageYaw:0,lock:null,focus:false,aim:new V(),hurtTime:0,spawnGrace:bot?0:1.4,smoker:0}
  if(!bot)u.camera=new T.PerspectiveCamera(61,1,.12,650)
  const shade=new T.Mesh(new T.PlaneGeometry(5.8*scale,4.9*scale),new T.MeshBasicMaterial({map:radial('shadow'),depthWrite:false,transparent:true,opacity:.65,color:0x151019}))
  shade.rotation.x=-Math.PI/2;u.shade=shade
  const bubble=new T.Mesh(new T.IcosahedronGeometry(3.65*scale,2),new T.MeshBasicMaterial({transparent:true,wireframe:true,depthWrite:false,opacity:.21,blending:T.AdditiveBlending,color:0x6ceaff}))
  bubble.visible=false;u.bubble=bubble
  rig.root.position.copy(p);rig.root.scale.setScalar(scale);rig.root.rotation.y=u.yaw;this.scene.add(rig.root,shade,bubble)
  if(bot)this.bots.push(u)
  return u
 }
 structure(kind,x,z){
  const mesh=tower(kind),p=from(x,z)
  mesh.position.copy(p);this.scene.add(mesh)
  const hp=kind==='beacon'?720:kind==='zone'?1:180
  const o={p,x,z,h:kind==='beacon'?8:kind==='zone'?0:9,w:4,d:4,hp,maxHp:hp,mesh,kind,progress:0,team:kind==='beacon'?0:1}
  this.targets.push(o)
  if(kind!=='zone')this.blocks.push(o)
 }
 drop(p,kind){
  if(this.drops.length>22)disposeTree(this.drops.shift().mesh)
  const mesh=pickup(kind)
  mesh.position.set(p.x,0,p.z);this.scene.add(mesh)
  this.drops.push({mesh,p:mesh.position,kind,age:0})
 }
 waveStart(){
  const op=this.op
  this.wave++;this.nextWave=0
  const ids=op.kind==='survival'?Array.from({length:Math.min(7,2+Math.floor(this.wave/2))},(_,i)=>(i*3+this.wave)%4):op.waves[this.wave-1]
  if(op.kind==='survival'&&this.wave%2===0)ids.push(4)
  this.patrol(ids,this.wave===1&&op.kind!=='defend')
  this.alert('Wave  '+String(this.wave).padStart(2,'0'))
  if(this.wave>1)this.sound.play('objective',.65)
 }
 patrol(ids,opening=false){
  const sites=opening?[[0,29],[-6,-16],[42,-38],[-62,34]]:[[0,-84],[64,-60],[-64,-60],[-62,34],[62,34],[0,78],[90,0],[-90,0]]
  const player=this.players[0]
  if(!opening)sites.sort((a,b)=>flat(player.p,from(...b))-flat(player.p,from(...a)))
  ids.forEach((idx,i)=>{
   const [x,z]=sites[i%sites.length]
   const u=this.spawn(idx,x,z)
   u.attack=1.7+i*.82
  })
 }
 others(u){return u.team===0?(this.duel?[this.players[1]]:this.bots):this.duel?[this.players[0]]:this.players}
 wall(a,n,range,k=0){
  let hit=null
  for(const b of this.blocks)if(b.hp>0){
   const d=hitBox(a,n,b,k)
   if(d<range){hit=b;range=d}
  }
  return {hit,range}
 }
 ray(u,a,n,range,k=.1){
  const obstacle=this.wall(a,n,range)
  let hit=obstacle.hit;range=obstacle.range
  if(n.y<-.00001&&a.y/-n.y<range){range=a.y/-n.y;hit=null}
  for(const target of this.others(u)){
   if(target.hp<=0)continue
   for(const h of [.32,.69]){
    const d=target.p.clone().addScaledVector(up,target.h*h).sub(a),rad=target.scale*(target.idx>=4?1.47:h>.5?1.95:1.32)+k,b=d.dot(n),v=rad*rad-(d.lengthSq()-b*b)
    if(v<0||b+Math.sqrt(v)<0)continue
    const near=Math.max(0,b-Math.sqrt(v))
    if(near<range){range=near;hit=target}
   }
  }
  return {range,hit,p:a.clone().addScaledVector(n,range)}
 }
 sight(a,b){
  const d=b.clone().sub(a),range=d.length()
  return !this.wall(a,d.normalize(),range-.2).hit
 }
 camera(u){
  const c=u.camera,n=dir(u.yaw,u.pitch),origin=u.p.clone().addScaledVector(up,u.h+.51)
  const offset=n.clone().multiplyScalar(-(this.split?12.8:10.4)*u.h/4.9).addScaledVector(right(u.yaw),this.split?2.25:2.76)
  const d=offset.length();offset.normalize()
  const obstruction=this.wall(origin,offset,d,.25)
  const dist=Math.max(.3,obstruction.range-.16)
  c.position.copy(origin).addScaledVector(offset,dist)
  c.position.y=Math.max(1.05,c.position.y)
  u.rig.root.visible=u.hp>0&&dist>3.5
  if(u.shake>.001&&this.opts.shake)c.position.add(new V(random(u.shake),random(u.shake),random(u.shake)))
  c.rotation.set(u.pitch,u.yaw,0,'YXZ')
  c.updateMatrixWorld()
  return n
 }
 aim(u,input,dt){
  const n=this.camera(u),c=u.camera
  let candidate=null,weight=Infinity
  const proxies=u.team===0?this.targets.filter(o=>o.kind==='relay'):[]
  for(const v of [...this.others(u),...proxies]){
   if(!visible(v))continue
   const to=point(v).sub(c.position),d=to.length(),theta=Math.acos(clamp(n.dot(to.normalize()),-1,1))
   const max=input.focus?(u.lock===v?1.8:1.1):.042+Math.atan(1.5/d)
   if(theta>max)continue
   const score=theta*30+d*.055-(u.lock===v&&input.focus?40:0)
   if(score>=weight||this.wall(c.position,to,d-2.9).hit)continue
   weight=score;candidate=v
  }
  if(candidate&&input.focus){
   if(!u.focus||candidate!==u.lock)this.sound.play('lock',.5)
   const delta=point(candidate).sub(u.p).addScaledVector(up,-u.h-.51)
   const desired=bearing(delta)+Math.asin(clamp((this.split?2.25:2.76)/Math.max(3,Math.hypot(delta.x,delta.z)),-.85,.85))
   u.yaw+=angle(desired-u.yaw)*(1-Math.exp(-dt*15))
   u.pitch=damp(u.pitch,Math.atan2(delta.y,Math.hypot(delta.x,delta.z)),13,dt)
   this.camera(u)
  }
  u.focus=input.focus;u.lock=candidate
  const direction=dir(u.yaw,u.pitch)
  const ray=this.ray(u,c.position,direction,235)
  u.aim=candidate?point(candidate):ray.p
  if(candidate&&!candidate.kind&&['pulse','nova'].includes(u.c.kit[u.slot])){
   const speed=u.c.kit[u.slot]==='pulse'?158:65
   u.aim.addScaledVector(candidate.vel,clamp(flat(candidate.p,u.p)/speed,0,.83)*.74)
  }
 }
 special(u){
  if(u.abilityCD>0)return
  const s=systems[u.spec];u.active=s.duration;u.abilityCD=s.cd
  this.sound.play(u.spec,.88)
  if(u.spec==='surge'){u.hot=false;u.heat=0}
  this.fx.particle(u.p.clone().addScaledVector(up,.32),0x8beaff,1,.57,new V(0,1,0),'ring',5)
 }
 control(u,i,dt){
  if(u.hp<=0)return
  u.yaw-=i.dx;u.pitch=clamp(u.pitch-i.dy,-.91,.63)
  const v=forward(u.yaw).multiplyScalar(i.z).addScaledVector(right(u.yaw),i.x).clampLength(0,1)
  if(i.slot>=0||i.cycle){
   const prev=u.slot;u.slot=i.slot>=0?i.slot:(u.slot+i.cycle+3)%3
   if(prev!==u.slot)this.sound.play('click',.55)
  }
  if(i.special)this.special(u)
  if(i.dash&&u.dashCD<=0){
   u.boost.copy(v.lengthSq()>.1?v:forward(u.yaw)).normalize()
   u.rammed=null;u.dash=.235;u.dashCD=2.7;this.sound.play('dash')
  }
  u.walk=damp(u.walk,Math.abs(i.z)>.08?i.z:Math.abs(i.x)*.84,10,dt)
  u.lean=damp(u.lean,i.x,10,dt)
  const accel=1-Math.exp(-dt*(u.air?5:10))
  u.vel.lerp(v.multiplyScalar(u.c.speed),accel)
  if(u.dash>0)u.vel.copy(u.boost).multiplyScalar(39)
  const jets=i.jet&&u.jet>.005&&!u.hot&&!u.jetLock
  if(!i.jet||(!u.air&&u.jet>.35))u.jetLock=false
  // The thrusters share the cooling loop. Cooling and thrust are mutually exclusive.
  if(jets){
   if(!u.jetting){this.sound.play('jump',.76);u.vy=Math.max(u.vy,7)}
   u.vy=Math.min(11,u.vy+dt*21)
   u.jet=clamp(u.jet-dt/u.c.jets);if(u.jet<.006)u.jetLock=true
   this.addHeat(u,dt*13)
  }else{
   u.heat=Math.max(0,u.heat-dt*u.c.cool*(u.hot?1.7:1))
   if(u.hot&&u.heat<33){u.hot=false;this.sound.play('ready',.45)}
   u.vy=Math.max(-28,u.vy-28*dt)
   if(!u.air)u.jet=clamp(u.jet+dt*.53)
  }
  u.jetting=jets
  this.move(u,dt)
  this.aim(u,i,dt)
  this.animate(u,dt)
  if(i.fire)this.fire(u,u.aim,u.lock)
 }
 move(u,dt){
  const p=u.p,r=u.scale*1.42,old=p.y
  p.addScaledVector(u.vel,dt);p.y+=dt*u.vy
  p.x=clamp(p.x,-114,114);p.z=clamp(p.z,-114,114)
  let floor=0
  for(const b of this.blocks){
   if(b.hp<=0)continue
   const dx=p.x-b.x,dz=p.z-b.z,ex=b.w/2+r-Math.abs(dx),ez=b.d/2+r-Math.abs(dz)
   if(ex<=0||ez<=0)continue
   if(old>=b.h-.12){floor=Math.max(floor,b.h);continue}
   if(!u.bot&&u.dash>0&&u.rammed!==b){u.rammed=b;this.damage(b,85,u);this.fx.hit(point(u),0xffbe68);this.audio('impact',p)}
   if(ex<ez)p.x+=Math.sign(dx||1)*ex
   else p.z+=Math.sign(dz||1)*ez
  }
  for(const other of [...this.bots,...this.players]){
   if(u===other||other.hp<=0||Math.abs(other.p.y-p.y)>4)continue
   const d=flat(p,other.p),limit=(u.scale+other.scale)*1.68
   if(d<limit&&d>.001){
    if(!u.bot&&u.dash>0&&u.rammed!==other&&other.team!==u.team){
     u.rammed=other;this.damage(other,45+u.c.tons*.55,u)
     this.fx.hit(point(other),0xff9d37,1.45);this.audio('impact',p)
    }
    p.x+=(p.x-other.p.x)*(limit/d)/d;p.z+=(p.z-other.p.z)*(limit/d)/d}
  }
  if(p.y<=floor){
   if(u.air&&u.vy<-4){
    for(let i=0;i<7;i++)this.fx.smoke(p.clone().add(new V(random(1.5),.3,random(1.5))),1.3,true)
    this.audio('land',p);u.shake=.14
   }
   p.y=floor;u.vy=0;u.air=false
  }else u.air=true
  u.floor=floor
 }
 animate(u,dt){
  const r=u.rig
  r.root.position.copy(u.p)
  if(u.idx===5){r.root.rotation.y=0;r.parts.Hull.rotation.y=u.yaw}
  else r.root.rotation.y=u.yaw-u.lean*.48
  u.shade.position.set(u.p.x,(u.floor||0)+.085,u.p.z)
  u.shade.material.opacity=.7/(1+.13*(u.p.y-u.floor))
  u.bubble.visible=u.active>0&&u.spec!=='cloak'
  u.bubble.position.copy(point(u))
  u.bubble.rotation.y=this.t*.45
  u.bubble.material.color.set(u.spec==='fortify'?0x4bff91:u.spec==='surge'?0xac87ff:0x6aeaff)
  const step=pose(r,dt,this.t+u.idx*.32,u.walk,u.air?1:0,u.lean*.48,u.pitch,u.lean,!visible(u))
  if(step&&!u.air){
   this.audio('step',u.p,u.bot?.33:.7)
   const foot=r.socket(Math.sin(r.stride)>0?'FootR':'FootL');foot.y=u.p.y+.18
   this.fx.smoke(foot,.62,true)
  }
  if((u.jetting||u.dash>0)&&!u.bot){
   for(const side of ['L','R']){
    const pt=r.socket('Jet'+side)
    const trail=forward(u.yaw).multiplyScalar(-5).setY(u.jetting?-13:-3)
    this.fx.particle(pt,0x43bfff,1.3,.22,trail,'glow',.27)
    this.fx.particle(pt,0xeeffff,.76,.1,trail.clone(),'glow',.19)
   }
  }
  if(u.hp<u.maxHp*.42&&(u.smoker-=dt)<0){
   const p=point(u).addScaledVector(up,1.2)
   this.fx.smoke(p,1.05);u.smoker=.17
   if(u.hp<u.maxHp*.22)this.fx.hit(p,0xff842d,.42)
  }
 }

 audio(id,p,gain=1){
  const u=this.players[0],d=u.p.distanceTo(p)
  const pan=right(u.yaw).dot(p.clone().sub(u.p).normalize())*.72
  this.sound.play(id,gain*(this.split?.77:1/(1+.019*d)),this.split?0:pan)
 }
 addHeat(u,heat){
  if(u.active&&u.spec==='surge'||u.bot)return
  u.heat=clamp(u.heat+heat,0,100)
  if(u.heat>=100&&!u.hot){u.hot=true;this.sound.play('warn',.75)}
 }
 fire(u,aim,target){
  if(u.hot||u.cd[u.slot]>0)return
  if(u.spec==='cloak')u.active=0
  const name=u.c.kit[u.slot],def=systems[name],color=u.bot?0xff5437:def.color
  const rank=u.rank[u.slot]-1
  const force=def.dmg*(1+rank*.32)*(u.bot?(u.label?.39:.28)*this.mult:1)
  u.cd[u.slot]=def.cd*(1-rank*.065)
  this.addHeat(u,def.heat)
  this.audio(name,u.p,u.bot?.56:1)
  u.rig.kick=1;u.shake=Math.min(.093,def.heat*.003)
  const side=u.sequence++%2?'L':'R'
  const start=u.rig.socket((name==='volley'?'Pod':'Muzzle')+side)
  this.fx.particle(start,color,2.3,.12);this.fx.flash(start,color,36)
  const n=aim.clone().sub(start).normalize()
  if(name==='volley'||name==='pulse'||name==='nova'){
   const count=name==='volley'?4:1
   for(let i=0;i<count;i++){
    const src=count===1?start.clone():u.rig.socket(i%2?'PodR':'PodL')
    const drift=count===1?new V():new V((i%2?1:-1)*(.14+i*.039),.22+i*.057,0).applyAxisAngle(up,u.yaw)
    const heading=aim.clone().sub(src).normalize().add(drift).normalize()
    const speed=(name==='nova'?65:name==='pulse'?158:54)*(u.bot?.72:1)
    const blob=glow(color,name==='nova'?3.2:1.42,1)
    const core=new T.Mesh(this.fx.shapes.orb,new T.MeshBasicMaterial({color:0xfffbed,toneMapped:false}))
    core.scale.setScalar(name==='nova'?.35:.126)
    blob.position.copy(src);core.position.copy(src)
    this.scene.add(blob,core)
    this.shots.push({u,name,color,p:src,heading,speed,life:def.range/speed,force,blob,core,target:count===4?target:null,aim:aim.clone(),trail:0})
   }
  }else{
   const count=name==='burst'?4:1
   for(let i=0;i<count;i++){
    const v=n.clone()
    if(i>0)v.add(new V(random(.038),random(.026),random(.034))).normalize()
    const {hit,p}=this.ray(u,start,v,def.range,.16)
    if(name==='arc'){
     this.fx.zap(start,p,color)
     if(hit){
      const next=this.others(u).find(b=>b!==hit&&b.hp>0&&p.distanceTo(point(b))<24&&this.sight(p,point(b)))
      if(next){this.fx.zap(p,point(next),color);this.damage(next,force*.8,u)}
     }
    }else this.fx.beam(start,p,color,name==='lance'?.113:.041,name==='lance'?.22:.115)
    if(hit){this.fx.hit(p,color,count===1?1:.56);this.damage(hit,force,u)}
   }
  }
 }
 projectile(q,dt){
  const {u,p,heading:n,name,color}=q
  if(name==='volley'){
   const to=(q.target&&visible(q.target)?point(q.target):q.aim.clone()).sub(p)
   if(to.dot(n)>0)n.lerp(to.normalize(),Math.min(dt*6,1)).normalize()
  }
  const step=q.speed*dt
  const r=this.ray(u,p,n,step,name==='nova'?.52:.2)
  if(r.hit||r.range<step||(q.life-=dt)<=0){
   this.fx.hit(r.p,color,name==='nova'?2:1)
   if(r.hit)this.damage(r.hit,q.force,u)
   if(name==='volley'||name==='nova'){
    const big=name==='nova'
    this.fx.particle(r.p,color,big?6:3,.43,new V(),'glow',2.3)
    this.fx.particle(r.p,color,.65,.34,new V(),'ring',big?14:7)
    for(const o of [...this.others(u),...this.blocks]){
     if(o===r.hit||o.hp<=0)continue
     const v=o.rig?point(o):from(o.x,o.z,Math.min(o.h,r.p.y))
     const d=r.p.distanceTo(v)
     if(d<(big?10:4))this.damage(o,q.force*(big?.72:.42),u)
    }
   }
   this.audio('impact',r.p,.53)
   this.clearShot(q)
   return false
  }
  if((q.trail-=dt)<=0){
   this.fx.particle(p,color,name==='nova'?1.92:.86,name==='pulse'?.063:.19,new V(),'glow',.14)
   if(name==='volley')this.fx.particle(p,0xe7dcce,.53,.43,new V(0,.55,0),'smoke',1.7,.6)
   q.trail=name==='volley'?.034:0
  }
  if(name==='pulse')this.fx.beam(p,p.clone().addScaledVector(n,-2),color,.05,.045)
  p.copy(r.p);q.blob.position.copy(p);q.core.position.copy(p)
  return true
 }
 clearShot(q){q.core.removeFromParent();q.blob.removeFromParent();q.core.material.dispose();q.blob.material.dispose()}
 damage(o,dmg,u){
  if(o.hp<=0||o.team===u.team||o.spawnGrace>0)return
  if(o.active&&o.spec==='shield')dmg*=.1
  if(o.active&&o.spec==='fortify')dmg*=.5
  o.hp=Math.max(0,o.hp-dmg)
  if(!u.bot&&(o.rig||o.kind)){u.hit=.18;this.sound.play('hit',.38)}
  if(o.rig){
   o.hurt=.38;o.shake=.104;o.rig.flash=.63
   o.damageYaw=bearing(u.p.clone().sub(o.p))
   if(!o.bot&&o.hp<o.maxHp*.25&&this.t-o.hurtTime>5){this.sound.play('warn');o.hurtTime=this.t}
   if(o.hp>0)return
   o.shade.visible=false;o.bubble.visible=false
   this.fx.boom(point(o),o.label?1.8:1)
   this.audio('boom',o.p)
   if(o.bot){
    this.kills++;this.score+=o.label?1250:250
    this.dead.push({o,time:0})
    this.drop(o.p,this.kills%2?'upgrade':'heal')
   }else {o.rig.root.visible=false;o.active=0;o.reboot=30}
  }else if(o.hp<=0){
   const p=from(o.x,o.z,Math.min(4,o.h*.44))
   this.audio('break',p);this.fx.boom(p,1.63)
   this.dead.push({o,time:0});if(!u.bot)this.score+=o.kind?450:50
   if(o.kind==='relay'){this.drop(p,'heal');this.alert('Uplink offline');this.sound.play('objective')}
  }
 }
 think(u,dt){
  const pilot=this.coop?(this.players.filter(visible).sort((a,b)=>flat(a.p,u.p)-flat(b.p,u.p))[0]||this.players.find(p=>p.hp>0)||this.players[0]):this.players[0],beacon=this.targets.find(b=>b.kind==='beacon'&&b.hp>0)
  let tgt=beacon&&(!visible(pilot)||u.idx===1||flat(u.p,pilot.p)>35)?beacon:pilot
  const aim=point(tgt),center=point(u),d=aim.clone().sub(center),dist=d.length(),canSee=visible(tgt)
  const intended=bearing(d)
  u.yaw+=angle(intended-u.yaw)*(1-Math.exp(-dt*5))
  u.pitch=damp(u.pitch,Math.atan2(d.y,Math.hypot(d.x,d.z)),6,dt)
  if((u.brain-=dt)<=0){
   u.los=canSee&&!this.wall(center,d.clone().normalize(),dist-3.4).hit
   u.goal=this.nav.next(u.p.x,u.p.z,tgt.p.x,tgt.p.z,u.scale*1.75)
   u.brain=.29+Math.random()*.15
  }
  if((u.rethink-=dt)<=0){u.side=Math.random()>.5?1:-1;u.rethink=2+Math.random()*2}
  let move=new V(),run=u.c.speed*(u.label?.61:.49)
  if(dist>41||!u.los){
   const delta=from(u.goal.x,u.goal.z).sub(u.p).setY(0)
   if(delta.length()<1.35)u.brain=0
   run=Math.min(run,delta.length()/dt)
   move=delta.normalize()
  }else if(!tgt.kind){
   move=right(u.yaw).multiplyScalar(u.side*.73).addScaledVector(forward(u.yaw),dist<17?-.82:dist>34?.81:0)
  }
  u.vel.copy(move).multiplyScalar(run)
  u.walk=move.length()*.76;u.lean=move.dot(right(u.yaw))
  if(u.idx===4)u.p.y=8.7+Math.sin(this.t*1.7+u.p.z*.04)*1.7
  if(u.idx!==5)this.move(u,dt)
  else u.floor=0
  this.animate(u,dt)
  u.attack-=dt
  if(canSee&&u.attack<=0&&dist<136&&Math.abs(angle(intended-u.yaw))<.35){
   u.slot=(u.slot+1)%3
   if(systems[u.c.kit[u.slot]].range<dist-1)u.slot=(u.slot+1)%3
   const scatter=tgt.kind?.24:(.55+dist*.015)*(u.label?.65:1)
   aim.add(new V(random(scatter),random(scatter),random(scatter)))
   this.fire(u,aim,tgt)
   u.attack=(u.label?.88:1.65)+Math.random()*.73
  }
  if(u.label==='Crown'&&(u.pulse-=dt)<0){
   this.rings.push({p:u.p.clone(),r:0,u})
   this.alert('Shock wave   /   Jump',1.9);this.sound.play('warn');u.pulse=6
   this.fx.particle(u.p.clone().setY(.6),0xff6a1e,.01,6,new V(),'ring',16800,1)
  }
 }
 feedback(dt){
  for(const ring of this.rings){
   ring.r+=28*dt
   for(const u of this.players){
    const d=flat(u.p,ring.p),key=u.player?'done2':'done'
    if(!ring[key]&&Math.abs(ring.r-d)<2){
     if(u.p.y<1.65)this.damage(u,47*this.mult,ring.u)
     ring[key]=true
    }
   }
  }
  this.rings=this.rings.filter(r=>r.r<168)
  this.dead=this.dead.filter(d=>{
   const {o}=d,t=d.time+=dt
   if(o.rig){
    o.rig.root.rotation.x=-Math.min(1.32,t*t*2)
    o.rig.root.position.y=o.idx===4?Math.max(-1,o.p.y-10*t*t):o.p.y-Math.max(0,t-.7)*2
    if(t>1.5){disposeTree(o.rig.root);disposeTree(o.shade);disposeTree(o.bubble);return false}
   }else{
    o.mesh.position.y=-t*t*o.h
    o.mesh.rotation.z=t*.18
    if(t>1.13){o.mesh.visible=false;return false}
   }
   return true
  })
  this.fx.tick(dt);this.world.tick(dt,this.t)
  for(const o of this.targets)o.mesh.userData.tick?.(this.t)
  this.drops=this.drops.filter(d=>{
   d.age+=dt;d.mesh.userData.tick?.(this.t)
   for(const u of this.players)if(u.hp>0&&d.age>.34&&u.p.distanceTo(d.p)<4.8){
    if(d.kind==='heal'){
     u.hp=Math.min(u.maxHp,u.hp+u.maxHp*.32);u.heat=0;u.hot=false;this.alert('Hull repaired')
    }else{
     const s=u.rank[u.slot]<3?u.slot:u.rank.findIndex(q=>q<3)
     if(s>=0){
      u.rank[s]++;this.alert(systems[u.c.kit[s]].name+'   /   LV '+u.rank[s])
     }else{u.hp=Math.min(u.maxHp,u.hp+90);this.alert('Hull repaired')}
    }
    this.fx.particle(d.p.clone().setY(.5),d.kind==='heal'?0x3dff9a:0xffb64c,.7,.62,new V(0,3,0),'ring',5)
    this.sound.play('salvage');this.score+=100;disposeTree(d.mesh);return false
   }
   if(d.age>42&&!this.duel){disposeTree(d.mesh);return false}
   return true
  })
 }
 updateObjectives(dt){
  const type=this.op.kind
  if(this.duel){
   const out=this.players.findIndex(p=>p.hp<=0)
   if(out<0)return
   if(!this.reset){
    const winner=1-out
    this.wins[winner]++
    if(this.wins[winner]>=3){this.victor=winner+1;this.finish(true);return}
    this.alert('Player '+(winner+1)+' scores',2);this.reset=2.2;return
   }
   this.reset-=dt
   if(this.reset<=0){
    this.reset=0;this.round++
    this.shots.forEach(q=>this.clearShot(q));this.shots=[]
    this.players.forEach((p,i)=>{
     disposeTree(p.rig.root);disposeTree(p.shade);disposeTree(p.bubble)
     this.players[i]=this.spawn(p.idx,0,i?-78:78,i)
    })
    this.alert('Round '+this.round)
   }
   return
  }
  if(this.players.every(u=>u.hp<=0)){this.finish(false,this.coop?'Both pilots down':'Hull breached');return}
  if(this.coop){
   for(const p of this.players)if(p.hp<=0){
    const mate=this.players[1-p.player]
    p.reboot-=dt*(flat(mate.p,p.p)<9?10:1)
    if(p.reboot<=0){
     p.hp=Math.ceil(p.maxHp*.55);p.spawnGrace=3;p.heat=0;p.hot=false;p.air=true;p.vy=0
     p.shade.visible=true;p.rig.root.visible=true;p.jet=1;p.vel.set(0,0,0)
     this.audio('ready',p.p);this.alert('Pilot '+(p.player+1)+' online')
    }
   }
  }
  if(type==='defend'&&this.targets[0].hp<=0){this.finish(false,'Beacon destroyed');return}
  if(type==='raid'||type==='boss'||type==='capture'){
   if(type==='capture'){
    for(const o of this.targets){
     if(!o.hp||!this.players.some(u=>u.hp>0&&flat(o.p,u.p)<=9))continue
     o.progress+=dt/6
     if(o.progress>=1){
      o.hp=0;this.captures++;o.mesh.visible=false
      this.alert('Signal recovered');this.sound.play('objective');this.drop(o.p,'heal')
     }
    }
   }
   if(this.targets.every(o=>!o.hp)){
    if(type!=='boss'){this.finish(true);return}
    if(!this.crown){
     // The two grid relays powered the fixed defenses.
     for(const sentry of this.bots.filter(o=>o.idx===5))this.damage(sentry,sentry.hp,this.players[0])
     this.bots=this.bots.filter(o=>o.hp>0)
     for(const u of this.players)if(u.hp>0){
      u.hp=Math.min(u.maxHp,u.hp+u.maxHp*.3);u.heat=0;u.hot=false
     }
     this.crown=this.spawn(2,0,-84,-1,1.52,'Crown')
     this.alert('Grid offline  /  Jump Crown’s rings',3);this.sound.play('warn')
    }else if(this.crown.hp<=0)this.finish(true)
   }else if((this.reinforce-=dt)<=0&&this.bots.length<4){
    this.patrol([Math.floor(Math.random()*5)])
    this.reinforce=12
   }
  }else if(type==='hunt'){
   if(!this.bots.some(u=>u.label))this.finish(true)
  }else if(this.bots.length===0){
   if(this.op.waves&&this.wave>=this.op.waves.length){this.finish(true);return}
   if(!this.nextWave){this.nextWave=this.t+4.2;this.alert('Sector clear  /  Collect salvage',2.3)}
   if(this.t>=this.nextWave){
    for(const u of this.players)if(u.hp>0)u.hp=Math.min(u.maxHp,u.hp+u.maxHp*.18)
    this.waveStart()
   }
  }
 }
 finish(won,reason=''){
  if(!this.result)this.result={won,reason,time:this.t,score:this.score+(won?500:0),kills:this.kills,wave:this.wave}
 }
 tick(dt,inputs){
  this.t+=dt;this.noticeTime-=dt
  if(!this.result&&!this.reset){
   for(const u of [...this.players,...this.bots]){
    for(const k of ['spawnGrace','hit','hurt','dash','dashCD','active','abilityCD'])u[k]=idRange(u[k]-dt)
    u.shake=damp(u.shake,0,13,dt)
    if(u.active&&u.spec==='fortify')u.hp=Math.min(u.maxHp,u.hp+u.maxHp*.05*dt)
    u.cd=u.cd.map(cd=>idRange(cd-dt))
   }
   this.players.forEach((u,i)=>this.control(u,inputs[i],dt))
   this.bots.forEach(u=>{if(u.hp>0)this.think(u,dt)})
   this.shots=this.shots.filter(q=>this.projectile(q,dt))
   this.bots=this.bots.filter(o=>o.hp>0)
  }
  this.feedback(dt)
  if(!this.result)this.updateObjectives(dt)
 }
 dispose(){this.world.dispose();disposeTree(this.scene);Object.values(this.fx.shapes).forEach(g=>g.dispose())}
}


