import * as T from 'three'
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import {glow,radial,makeRig,pose} from './mech.js'
import {clamp,damp,TAU} from './data.js'
const pi=Math.PI
function plateMap(){
 const cv=document.createElement('canvas');cv.width=cv.height=1024
 const c=cv.getContext('2d')
 c.fillStyle='#59626b';c.fillRect(0,0,1024,1024)
 for(let i=0;i<40000;i++){
  c.fillStyle=Math.random()>.5?'rgba(5,7,10,.16)':'rgba(245,250,255,.1)'
  c.fillRect(Math.random()*1024,Math.random()*1024,Math.random()*6+1,1.5)
 }
 for(let x=0;x<1024;x+=256)for(let y=0;y<1024;y+=512){
  c.strokeStyle='#2a3036';c.lineWidth=4;c.strokeRect(x,y,256,512)
  c.strokeStyle='#788087';c.lineWidth=2;c.strokeRect(x+4,y+4,248,504)
  for(const u of [x+14,x+242])for(const v of [y+14,y+498]){
   c.fillStyle='#252b30';c.fillRect(u-3,v-3,7,7)
  }
  c.fillStyle='#1e2328';for(let i=0;i<10;i++)c.fillRect(x+88,y+20+i*7,80,3)
 }
 const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(4,4);tex.anisotropy=4;return tex
}
function deckMap(){
 const cv=document.createElement('canvas');cv.width=cv.height=1536
 const c=cv.getContext('2d');c.translate(768,768)
 c.fillStyle='#56626a';c.fillRect(-768,-768,1536,1536)
 function ring(r,w,color,start=0,end=TAU){
  c.beginPath();c.arc(0,0,r,start,end);c.strokeStyle=color;c.lineWidth=w;c.stroke()
 }
 for(const x of [245,256,365,525,550,652,698,723,758]){ring(x,8,'#1b2128');ring(x-6,3,'#a1aaae')}
 for(let i=0;i<24;i++){
  c.rotate(TAU/24);c.fillStyle='#232932';c.fillRect(-3,255,6,508)
  c.fillStyle='#85929a';c.fillRect(-4,260,2,498)
  for(let j=-1;j<=1;j+=2){
   c.fillStyle='#101417';c.fillRect(22*j-5,713,10,10);c.fillRect(17*j-4,540,8,8)
   c.fillStyle='#efeee4';c.fillRect(45*j-4,638,8,12)
  }
  for(let j=-3;j<=3;j++){c.fillStyle='#19212a';c.fillRect(14*j-5,666,10,20)}
  ring(605,50,i%3?'#ff6825':'#e5e7de',.016,.244)
  if(i%3===0)for(let j=0;j<6;j++){c.rotate(.04);c.fillStyle='#242b32';c.transform(1,0,-.5,1,0,0);c.fillRect(294,577,12,55);c.setTransform(1,0,0,1,768,768);c.rotate(TAU/24*(i+1)+(j+1)*.04)}
  if(i%3===0)c.rotate(-.24)
 }
 for(let i=0;i<90000;i++){c.fillStyle=Math.random()>.5?'rgba(0,0,0,.15)':'rgba(238,245,255,.12)';c.fillRect(Math.random()*1536-768,Math.random()*1536-768,Math.random()*6+1,2)}
 const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;return tex
}
export class Hangar{
 constructor(environment){
  const s=this.scene=new T.Scene()
  this.camera=new T.PerspectiveCamera(34,1,.1,90)
  s.background=new T.Color(0x111820);s.fog=new T.FogExp2(0x253b4b,.032)
  s.environment=environment;s.environmentIntensity=.68
  s.add(new T.HemisphereLight(0xcbebff,0x9d826f,1.12))
  const key=new T.DirectionalLight(0xffedd6,3.1)
  key.position.set(-4,8,4);key.castShadow=true
  Object.assign(key.shadow.camera,{left:-5,right:5,top:6,bottom:-6,near:.2,far:22})
  key.shadow.mapSize.set(1536,1536);key.shadow.bias=-.00045;key.shadow.normalBias=.016
  s.add(key)
  const edge=new T.DirectionalLight(0xaceaff,4.5);edge.position.set(5,5,-4);s.add(edge)
  for(const [x,y,z,color,power] of [[-4,2,-2,0xff5d22,25],[3,3,-2,0x7fd5ff,36],[0,7,2,0xd6eeff,50]]){
   const l=new T.PointLight(color,power,10);l.position.set(x,y,z);s.add(l)
  }
  const groups=new Map()
  const box=(x,y,z,w,h,d,hex,angle=0,lit=false,roll=0)=>{
   const g=new T.BoxGeometry(w,h,d);g.rotateZ(roll);g.rotateY(angle);g.translate(x,y,z)
   const key=hex+(lit?'+':'-')
   if(!groups.has(key))groups.set(key,{geos:[],hex,lit})
   groups.get(key).geos.push(g)
  }
  const mesh=(geo,mat,x,y,z,rot=0)=>{
   const m=new T.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.x=rot;m.receiveShadow=true;s.add(m);return m
  }
  const metal=(color,metalness=.5,roughness=.53)=>new T.MeshStandardMaterial({color,metalness,roughness})
  const dark=0x172029,grey=0x303b44,steel=0x55616a,rust=0xc04d1b,amber=0xff6927,blue=0xbcefff
  const floorTex=plateMap(),deck=deckMap()
  mesh(new T.PlaneGeometry(55,55),new T.MeshStandardMaterial({map:floorTex,metalness:.62,roughness:.54}),0,-.41,0,-pi/2)
  mesh(new T.CylinderGeometry(4.16,4.32,.39,80),metal(dark),0,-.21,0)
  mesh(new T.CircleGeometry(4.12,100),new T.MeshStandardMaterial({map:deck,metalness:.57,roughness:.49,bumpMap:deck,bumpScale:.013}),0,.002,0,-pi/2)
  for(const [r,w,color] of [[4.08,.026,0xff742b],[4.28,.03,0xff5a18],[5.4,.02,0xffb17c],[7,.025,0x8ac2de]]){
   mesh(new T.RingGeometry(r,r+w,100),new T.MeshBasicMaterial({color,toneMapped:false}),0,r<4.1?.008:-.395,0,-pi/2)
  }
  for(let i=0;i<32;i++){
   const a=i*TAU/32;box(4.48*Math.sin(a),-.25,4.48*Math.cos(a),.79,.25,.6,grey,a)
   if(i%2===0)box(4.47*Math.sin(a),-.11,4.47*Math.cos(a),.57,.035,.07,blue,a,true)
  }
  for(const x of [-.8,.8]){
   const ao=mesh(new T.PlaneGeometry(3.15,2.7),new T.MeshBasicMaterial({map:radial('shadow'),transparent:true,color:0x070b11,opacity:.92,depthWrite:false}),x,.014,0,-pi/2)
   ao.renderOrder=1
  }
  // Ribbed hangar with suspended work lights, service balconies and conduit runs.
  box(0,7,-18,52,20,1,dark)
  for(let i=-7;i<=7;i++){
   const x=i*3.3
   box(x,6,-17.1,3.18,14,.45,grey)
   box(x,5,-16.55,.22,15,.6,steel)
   for(let j=0;j<13;j++)box(x+1.6,j*.94,-16.82,2.65,.079,.12,dark)
   for(let j=0;j<3;j++)box(x+1.45,3+j*.33,-16.48,1.7,.07,.16,j===1?blue:steel,0,j===1)
   if(i%2===0)box(x,8,-16.1,.13,5,.1,blue,0,true)
  }
  for(const sign of [-1,1]){
   for(let i=0;i<4;i++){
    const z=2-i*5.3,x=sign*(6.05+i*.43)
    box(x,5,z,1.45,11,1.45,dark)
    box(x,5,z+.65,1.04,10.5,.62,grey)
    for(const j of [-1,1]){
     box(x+.55*j,5,z+.99,.1,10.5,.23,steel)
     box(x-sign*.82,5,z+.28*j,.1,9,.12,j===1?rust:grey)
    }
    box(x,2.7,z+1.04,.78,3,.11,rust)
    box(x,3.3,z+1.12,.48,.15,.12,amber,0,true)
    box(x,6.8,z+.76,6,.92,.9,dark,0,false,sign*.78)
    box(x-sign*1.34,5.4,z+1.24,2.6,.08,.04,blue,0,true,sign*.78)
    for(let j=0;j<6;j++)box(x,1.25+j*.18,z+1.13,1,.07,.14,dark)
    for(let j=0;j<2;j++){
     const l=glow(j===0?0x73d9ff:0xff6127,j===0?4.4:2.8,j===0?.21:.48)
     l.position.set(x-sign*(j===0?1.3:0),j===0?5.4:3.3,z+1.36);s.add(l)
    }
   }
   for(let i=0;i<5;i++)box(sign*(7.6+i*.23),6.7-i*.14,-8,.16,.16,23,i===2?rust:steel)
   for(const z of [-5,-10,-15]){
    const x=sign*(3+(-z)*.15)
    box(x,3.9,z,1.08,9,1,dark)
    box(x,4.1,z+.5,.84,8,.15,grey)
    box(x,4.2,z+.6,.17,6,.11,blue,0,true)
    for(let k=0;k<7;k++)box(x,1+k*.96,z+.67,1.1,.1,.16,dark)
    box(x,1.1,z+.71,.8,.1,.1,amber,0,true)
    const l=glow(0x73b8ea,7,.23);l.position.set(x,4.6,z+.84);s.add(l)
   }
   for(let i=0;i<6;i++){
    const x=sign*(3+i*.83),z=-7-i%3
    box(x,.33,z,1.23,1.45,1.23,grey)
    box(x,.38,z+.65,.95,.85,.08,dark)
    for(const j of [-1,1])box(x+j*.49,.3,z+.7,.05,1.25,.06,rust)
   }
  }
  for(const z of [-8,-14]){
   for(const h of [2.7,7.35]){
    box(0,h,z,40,.45,1.1,dark)
    for(let j=0;j<3;j++)box(0,h+.27+j*.32,z+.52,40,.043,.05,j===2?rust:steel)
    for(let x=-19;x<=19;x+=1.4){
     box(x,h+.54,z+.48,.06,1,.05,steel)
     box(x,h,z+.57,1.1,.1,.08,grey)
     if(x%3<1&&x>0||x%3<-2)box(x,h-.25,z+.54,.83,.055,.08,amber,0,true)
    }
   }
  }
  for(let j=0;j<12;j++){
   const x=(Math.random()-.5)*22,z=-8-Math.random()*7
   const curve=new T.QuadraticBezierCurve3(new T.Vector3(x,10,z),new T.Vector3(x+.3,2+Math.random()*5,z+.2),new T.Vector3(x+2+Math.random()*5,9,z+.3))
   mesh(new T.TubeGeometry(curve,18,.025+Math.random()*.04,5,false),metal(0x0b1114),0,0,0)
  }
  for(const {geos,hex,lit} of groups.values()){
   const geo=mergeGeometries(geos);mesh(geo,lit?new T.MeshBasicMaterial({color:hex,toneMapped:false}):metal(hex,.62,.56),0,0,0)
   geos.forEach(g=>g.dispose())
  }
  this.smoke=[]
  for(let i=0;i<16;i++){
   const g=glow(i%3?0x97cbe9:0xe38a62,5,.17,'smoke')
   g.position.set((i%2?1:-1)*(2+Math.random()*6),.1+Math.random()*.5,-2-Math.random()*4)
   this.smoke.push(g);s.add(g)
  }
  for(const [x,y,z,r,o] of [[0,5,-8,16,.5],[-3,3,-4,7,.13],[3,7,-3,7,.3]]){
   const l=glow(0x87d9ff,r,o);l.position.set(x,y,z);s.add(l)
  }
  const sparks=new Float32Array(360*3)
  for(let i=0;i<sparks.length;i+=3){sparks[i]=(Math.random()-.5)*20;sparks[i+1]=Math.random()*10;sparks[i+2]=Math.random()*13-9}
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.BufferAttribute(sparks,3))
  this.dust=new T.Points(geo,new T.PointsMaterial({size:.042,map:radial(),color:0xffcf94,transparent:true,opacity:.8,blending:T.AdditiveBlending,depthWrite:false}));s.add(this.dust)
  this.rigs=[0,1,2,3].map(i=>{const r=makeRig(i);s.add(r.root);r.root.visible=false;return r})
  this.yaw=this.target=-.52;this.select(0)
  for(const r of this.rigs){
   for(const side of ['L','R']){
    const flare=glow([0x66dafa,0x31fdcb,0xffbd41,0xf975fe][r.model],.9,.5)
    flare.position.z=-.04;r.parts['Muzzle'+side].add(flare)
   }
  }
 }
 select(index){
  if(this.rig)this.rig.root.visible=false
  this.rig=this.rigs[index];this.rig.root.visible=true
  this.target=-.55;this.yaw=-.88
 }
 resize(w,h){
  this.w=w;this.h=h
  const c=this.camera
  c.aspect=w/h
  c.setViewOffset(w,h,-w*(w/h<1.3?.185:.157),h*.019,w,h)
 }
 tick(dt,t){
  const r=this.rig,c=this.camera
  this.yaw=damp(this.yaw,this.target,10,dt)
  r.root.rotation.y=pi+this.yaw+Math.sin(t*.38)*.032
  pose(r,dt,t,0,0,.075*Math.sin(t*.7))
  const scale=Math.max(1,1.37/c.aspect)
  c.position.set(.025*Math.cos(t*.5),2.84+Math.sin(t*.47)*.07,r.height*2.49*scale)
  c.lookAt(0,r.height*.5,0)
  this.dust.position.y=Math.sin(t*.21)*.73
  this.smoke.forEach((m,i)=>{m.material.rotation=t*.15+i*7;m.position.y=.33+.4*Math.sin(i+t*.5);m.material.opacity=.16+.08*Math.cos(t*.6+i*9)})
 }
 portraits(renderer){
  const sizes=renderer.getSize(new T.Vector2()),ratio=renderer.getPixelRatio()
  renderer.setPixelRatio(1);renderer.setSize(256,184,false)
  const c=new T.PerspectiveCamera(29,256/184,.1,50),s=new T.Scene()
  s.environment=this.scene.environment
  s.add(new T.HemisphereLight(0xe3f6ff,0xdfcabb,1.8))
  const key=new T.DirectionalLight(0xfff0de,3.5);key.position.set(-4,4,5);s.add(key)
  renderer.setClearColor(0,0)
  const urls=this.rigs.map(r=>{
   const obj=r.obj.clone();s.add(obj)
   obj.rotation.y=pi-.52
   c.position.set(0,r.height*.76,r.height*1.1);c.lookAt(0,r.height*.715,0)
   renderer.render(s,c);s.remove(obj)
   return renderer.domElement.toDataURL()
  })
  renderer.setPixelRatio(ratio);renderer.setSize(sizes.x,sizes.y,false)
  return urls
 }
}



