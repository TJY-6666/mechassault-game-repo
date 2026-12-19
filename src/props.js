import * as THREE from 'three';
import { DistrictGeometry as Parts } from './world.js';

const tau=Math.PI*2;
const graphite=0x22303d, blueSteel=0x435568, ivory=0xdbddd3, gold=0xffb73b;
const channel={ relay:0xff274b, beacon:0x328aff, zone:0x27f4e4, heal:0x49ff96, upgrade:0xffbd31 };
function hull(){
  return new THREE.MeshStandardMaterial({vertexColors:true,metalness:.32,roughness:.55});
}
function luminous(){
  return new THREE.MeshBasicMaterial({vertexColors:true,toneMapped:false});
}
function point(angle,radius,y) {
  return [Math.sin(angle)*radius,y,Math.cos(angle)*radius];
}

// Cylindrical light curtains with rising scan bands, so the direction of
// travel stays visible from any angle and in both split-screen viewports.
function curtain(tint,radius,height,opacity,flare=false) {
  const screen=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,side:THREE.DoubleSide,forceSinglePass:true,
    uniforms:{
      tint:{value:new THREE.Color(tint)}, sweep:{value:0},
      strength:{value:opacity}, beam:{value:flare?1:0}
    },
    vertexShader:`
      varying vec2 v;
      void main(){
        v=uv;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      uniform vec3 tint;
      uniform float strength, sweep, beam;
      varying vec2 v;
      void main(){
        float column=fract(v.x*48.);
        float seed=floor(v.x*48.);
        float phase=fract(sin(seed*73.1)*164.7);
        float wake=pow(fract(v.y*.91-sweep*(.27+phase*.19)+phase),12.);
        float spark=wake*(1.-smoothstep(.02,.09,abs(column-.5)));
        float wave=pow(fract(v.y*1.8-sweep*.72),32.);
        float value=mix(.36*exp(-v.y*7.)+spark*1.7+wave*.19,.5+wave*.8+spark,beam);
        gl_FragColor=vec4(tint,min(1.,(1.-v.y)*value*strength));
        #include <colorspace_fragment>
      }`
  });
  const shape=new THREE.CylinderGeometry(radius,radius,height,56,1,true);
  const mesh=new THREE.Mesh(shape,screen);
  mesh.position.y=height*.5+.04;
  return mesh;
}

function signalZone(group){
  const color=channel.zone;
  const marks=new Parts();
  for(let i=0;i<72;i++){
    const a=i*tau/72, b=(i+1)*tau/72;
    marks.link(point(a,8.91,.08),point(b,8.91,.08),.14,color,0);
    const major=i%6===0;
    marks.link(point(a,8.56,.085),point(a,major?7.78:8.27,.085),major?.15:.09,major?0xd5fffb:color,0);
    if(major){
      for(const sign of [-1,1])
        marks.link(point(a,6.98,.085),point(a+sign*.068,7.45,.085),.112,color,0);
    }
  }
  const rotor=new Parts();
  for(let i=0;i<24;i++) {
    if(i%6===5)continue;
    const a=i*tau/24, b=(i+1)*tau/24;
    rotor.link(point(a,1.65,.1),point(b,1.65,.1),.13,color,0);
  }
  const light=luminous();
  const hub=rotor.build(light,false,false);
  const wall=curtain(color,8.97,4.8,.83),pillar=curtain(color,.28,17,.82,true);
  group.add(marks.build(light,false,false),hub,wall,pillar);
  group.userData.tick=t=>{
    hub.rotation.y=t*.45;
    wall.material.uniforms.sweep.value=t;
    pillar.material.uniforms.sweep.value=t;
  };
}

export function tower(kind){
  const group=new THREE.Group();
  group.name='Objective '+kind;
  if(kind==='zone'){
    signalZone(group);
    return group;
  }
  const red=kind==='relay', tint=channel[kind], h=red?9:8;
  const frame=new Parts(), lit=new Parts(), corona=new Parts();
  const casing=red?0xa93036:0x397dc7;
  frame.tube(0,.25,0,2,.5,graphite,12,.97);
  frame.tube(0,.68,0,1.88,.46,blueSteel,12,.78);
  frame.tube(0,1.49,0,1.49,1.3,ivory,12);
  frame.tube(0,2.36,0,1.62,.58,casing,12,.88);
  frame.tube(0,2.82,0,1.4,.36,graphite,12,.84);
  frame.tube(0,3.11,0,1.08,.24,ivory,12);
  lit.tube(0,.59,0,1.97,.14,tint,12,1);
  lit.tube(0,2.63,0,1.45,.19,tint,12,1);
  lit.tube(0,(h-.9)/2,0,.55,h-3.75,tint,12);
  frame.tube(0,h-1.78,0,1.29,.64,casing,12,.96);
  frame.tube(0,h-1.35,0,1.22,.32,ivory,12,.86);
  lit.tube(0,h-1.11,0,1.1,.19,tint,12);
  frame.tube(0,h-.82,0,1.04,.4,graphite,12,.47);
  lit.tube(0,h-.5,0,.44,.35,red?0xffbf87:0x88efff,10,.5);
  for(let i=0;i<6;i++){
    const a=i*tau/6;
    frame.box(...point(a,1.59,1.41),.41,1.96,.54,graphite,0,0,a);
    frame.box(...point(a,1.64,1.42),.62,.68,.52,blueSteel,0,0,a);
    lit.box(...point(a,1.92,1.56),.4,.13,.06,gold,0,0,a);
    frame.link(point(a,1.34,2.9),point(a,1.13,h-1.45),.24,graphite,0);
    lit.link(point(a,1.42,3.3),point(a,1.29,h-1.82),.13,tint,0);
    const tip=red&&i%2===0?h-.95:h-.32;
    frame.link(point(a,.94,h-1.7),point(a,1.47,tip),.26,blueSteel,0);
    lit.link(point(a,1.47,tip),point(a,1.54,tip+.24),.21,tint,0);
    for(let j=0;j<5;j++){
      const u=a+j*tau/36;
      corona.link(point(u,1.91,0),point(u+tau/36,1.91,0),.11,tint,0);
    }
    corona.box(...point(a,1.91,0),.21,.42,.16,red?0xffada8:0xc4faff,0,0,a);
  }
  const light=luminous(),ring=corona.build(light,false,false);
  const glow=curtain(tint,1.73,h-.6,.72,true);
  group.add(frame.build(hull()),lit.build(light,false,false),ring,glow);
  group.userData.tick=t=>{
    ring.position.y=4.6+Math.sin(t*1.58)*.86;
    ring.rotation.y=t*(red?.98:-.74);
    glow.material.uniforms.sweep.value=t;
  };
  group.userData.tick(0);
  return group;
}

// Only the central badge faces the active camera. Its physical carrier and
// illumination remain fixed in world space.
function badge(kind){
  const tint=channel[kind], shape=new Parts();
  shape.link([0,0,-.075],[0,0,.04],.79,graphite,8);
  shape.link([0,0,.055],[0,0,.07],.64,0x101d29,8);
  for(let i=0;i<8;i++){
    const a=i*tau/8,b=a+tau/8;
    shape.link([.78*Math.sin(a),.78*Math.cos(a),.09],[.78*Math.sin(b),.78*Math.cos(b),.09],.066,tint,0);
  }
  if(kind==='heal'){
    shape.box(0,0,.12,.26,1.02,.08,tint);
    shape.box(0,0,.12,1.02,.26,.08,tint);
  }else{
    for(const y of [-.29,0,.29]){
      for(const sign of [-1,1])shape.link([0,y+.1,.12],[.36*sign,y-.095,.12],.13,tint,0);
    }
  }
  const mat=luminous();
  mat.onBeforeCompile=s=>{
    s.vertexShader=s.vertexShader.replace('#include <project_vertex>',`
      vec4 mvPosition=modelViewMatrix*vec4(0.,0.,0.,1.);
      mvPosition.xyz+=transformed;
      gl_Position=projectionMatrix*mvPosition;
    `);
  };
  return shape.build(mat,false,false);
}

export function pickup(kind){
  const group=new THREE.Group();
  group.name='Salvage '+kind;
  const tint=channel[kind], icon=badge(kind), cradle=new Parts();
  for(let i=0;i<20;i++){
    cradle.link(point(i*tau/20,.77,.09),point((i+1)*tau/20,.77,.09),.075,tint,0);
    if(i%5===0)cradle.tube(...point(i*tau/20,.68,.25),.042,.39,tint,5);
  }
  const light=curtain(tint,.73,2.55,1);
  group.add(cradle.build(luminous(),false,false),icon,light);
  group.userData.tick=t=>{
    icon.position.y=1.57+Math.sin(t*2.85)*.16;
    light.material.uniforms.sweep.value=t;
  };
  group.userData.tick(0);
  return group;
}
