import * as T from 'three'
import {glow,radial} from './mech.js'
import {TAU,clamp} from './data.js'
const V=T.Vector3
const up=new V(0,1,0),rng=(n)=>n*(Math.random()*2-1)
export class FX{
 constructor(scene){
  this.scene=scene;this.ps=[];this.pool={};this.chips=[]
  this.shapes={cube:new T.BoxGeometry(1,1,1),ring:new T.RingGeometry(.91,1,64),beam:new T.CylinderGeometry(.8,1,1,8),orb:new T.IcosahedronGeometry(1,1)}
  this.lights=[0,1,2].map(()=>{const l=new T.PointLight(0xff8c24,0,14);scene.add(l);return l})
  this.debris=new T.InstancedMesh(this.shapes.cube,new T.MeshStandardMaterial({color:0xffffff,roughness:.9,metalness:.2}),360)
  this.debris.frustumCulled=false;this.debris.count=0;this.debris.receiveShadow=true;scene.add(this.debris)
  this.tmp=new T.Object3D()
 }
 particle(p,color,size,life,v=new V(),type='glow',grow=1,opacity=1,gravity=0){
  if(this.ps.length>450)return
  const pool=this.pool[type] ||= []
  let m=pool.pop()
  if(!m){
   if(type==='glow'||type==='smoke')m=glow(color,size,opacity,type)
   else m=new T.Mesh(this.shapes[type],new T.MeshBasicMaterial({color,transparent:true,depthWrite:false,side:T.DoubleSide,toneMapped:false,blending:T.AdditiveBlending}))
   this.scene.add(m)
  }
  m.visible=true;m.material.color.set(color);m.material.opacity=opacity;m.position.copy(p)
  m.scale.setScalar(size)
  if(type==='ring')m.rotation.x=-Math.PI/2
  const part={m,v,life,time:0,opacity,size,grow,gravity,pool}
  this.ps.push(part)
  return part
 }
 flash(p,color,power){
  const l=this.lights.reduce((a,b)=>a.intensity<b.intensity?a:b)
  l.color.set(color);l.position.copy(p);l.intensity=power
 }
 beam(a,b,color,w=.075,life=.13){
  const dir=b.clone().sub(a),len=dir.length(),center=a.clone().lerp(b,.5)
  for(const i of [1,2.9]){
   const q=this.particle(center,i===1?0xfffaff:color,1,life,new V(),'beam',1,i===1?.96:.48)
   if(!q)continue
   q.m.scale.set(i*w,len,i*w)
   q.m.quaternion.setFromUnitVectors(up,dir.normalize())
   q.fixed=true
  }
 }
 zap(a,b,color){
  let start=a
  for(let i=1;i<=9;i++){
   let end=a.clone().lerp(b,i/9)
   if(i<9)end.add(new V(rng(.5),rng(.65),rng(.45)))
   this.beam(start,end,color,.085,.19);this.particle(end,color,1.3,.23)
   start=end
  }
 }
 hit(p,color,scale=1){
  this.particle(p,color,2.3*scale,.22,new V(),'glow',1.6)
  this.particle(p,0xffffff,1.05*scale,.12)
  for(let i=0;i<6*scale;i++)this.particle(p,i%2?color:0xffcb6e,(.18+Math.random()*.3)*scale,.24+Math.random()*.31,new V(rng(9),rng(7)+4,rng(9)),'glow',.05,1,-23)
 }
 smoke(p,s=1,dust=false){
  this.particle(p,dust?0xc9a88b:0x302e34,s,1+Math.random()*.87,new V(rng(1),Math.random()*2+1,rng(1)),'smoke',2.9,dust?.44:.65)
 }
 boom(p,k=1){
  this.flash(p,0xff7231,240*k)
  this.particle(p,0xffe6a9,7*k,.52,new V(0,4,0),'glow',2)
  this.particle(p,0xffb14f,1.1*k,.14,new V(),'orb',1.9,.73)
  this.particle(p,0xff8831,1.6*k,.64,new V(),'ring',7,.94)
  for(let i=0;i<16;i++){
   const v=new V(rng(4),Math.random()*7,rng(4)).multiplyScalar(k)
   this.particle(p,i%2?0xff5b12:0xffa825,(3+Math.random()*2)*k,.3+Math.random()*.6,v,'glow',1.68)
   this.smoke(p.clone().add(v.clone().multiplyScalar(.55)),k*(2+Math.random()*1.7))
  }
  this.hit(p,0xff9630,k*2)
  this.shatter(p,k)
 }
 shatter(p,k){
  for(let i=0;i<24*k&&this.chips.length<360;i++){
   const size=(Math.random()*.49+.08)*k
   this.chips.push({p:p.clone(),v:new V(rng(10),Math.random()*15,rng(10)),rot:new V(rng(5),rng(5),rng(5)),size,life:3+Math.random()*4,color:new T.Color([0x27282d,0x854732,0xd17436,0x5b5961,0x453c36][i%5])})
  }
 }
 tick(dt){
  for(const l of this.lights)l.intensity*=Math.exp(-dt*10)
  for(let i=this.ps.length-1;i>=0;i--){
   const a=this.ps[i],u=(a.time+=dt)/a.life
   if(u>=1){a.m.visible=false;a.pool.push(a.m);this.ps.splice(i,1);continue}
   a.m.position.addScaledVector(a.v,dt);a.v.y+=dt*a.gravity
   if(!a.fixed)a.m.scale.setScalar(a.size*(1+(a.grow-1)*u))
   a.m.material.opacity=a.opacity*(1-u*u)
  }
  const o=this.tmp
  for(let i=this.chips.length-1;i>=0;i--){
   const d=this.chips[i]
   if((d.life-=dt)<0){this.chips.splice(i,1);continue}
   d.p.addScaledVector(d.v,dt);d.v.y-=25*dt
   if(d.p.y<d.size*.38){d.p.y=d.size*.38;d.v.multiplyScalar(.58);d.v.y*=-.52}
  }
  this.chips.forEach((d,i)=>{
   o.position.copy(d.p);o.rotation.set(d.rot.x+d.p.y,d.rot.y,d.rot.z);o.scale.set(1,.64,.83).multiplyScalar(d.size*clamp(d.life*1.5));o.updateMatrix()
   this.debris.setMatrixAt(i,o.matrix);this.debris.setColorAt(i,d.color)
  })
  this.debris.count=this.chips.length;this.debris.instanceMatrix.needsUpdate=true
  if(this.debris.instanceColor)this.debris.instanceColor.needsUpdate=true
 }
}

