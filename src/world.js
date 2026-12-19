/**
 * Three original combat districts. The visible hull of each breakable structure
 * is one mesh, with the same footprint as its gameplay collider.
 */
import * as THREE from 'three';

const PI = Math.PI, TAU = PI * 2;
const {sin, cos, abs, sqrt, max, min, floor} = Math;
const vec = (x=0,y=0,z=0) => new THREE.Vector3(x,y,z);
function randomSource(seed) {
  return () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
}

const zones = [
  {
    skyTop:0x12588e, skyMid:0x35a9c2, horizon:0xffdbb0, fog:0xdeb08d,
    clouds:0xfff1cd, sun:0xffe4be, sunDir:[-.58,.65,-.58],
    sunPower:3.25, hemi:[0xc4edff,0xffb07d,1.55], density:.00458,
    land:0xb57d5c, cliff:0x914c34, cliffTop:0xd49568, range:0x68505a,
    road:0x5e5e5c, shoulder:0xa29585, ink:0xffbc4c, paint:0xffead2,
    structure:0x323e46, plate:0xb5b1a2, accent:0xe75d28, trace:0x65eeff, flare:0xff8722,
    glass:0x234150, ware:0x516c74, utility:0x836052
  },{
    skyTop:0x29466f, skyMid:0x618abc, horizon:0xf7f5e8, fog:0xb4cbdf,
    clouds:0xfffaff, sun:0xffefda, sunDir:[.62,.49,-.59],
    sunPower:2.65, hemi:[0xd1e1ff,0xa7c9e8,1.56], density:.00515,
    land:0xcedce4, cliff:0x485466, cliffTop:0xe1eef5, range:0x637c93,
    road:0x505c65, shoulder:0x96a7b6, ink:0xff9a42, paint:0xe7eef3,
    structure:0x2d3948, plate:0xc4d0d4, accent:0xb93e32, trace:0x86f7ff, flare:0xffb032,
    glass:0x1e2e49, ware:0x537491, utility:0x7b8689
  },{
    skyTop:0x04091b, skyMid:0x1e2351, horizon:0xb5759c, fog:0x575077,
    clouds:0x444266, sun:0x83baff, sunDir:[-.74,.54,.31],
    sunPower:1.78, hemi:[0x99b9ff,0x735d91,1.12], density:.0054,
    land:0x384053, cliff:0x1d2b3c, cliffTop:0x3c4356, range:0x171b31,
    road:0x344058, shoulder:0x60667a, ink:0xffad48, paint:0xb0ccd7,
    structure:0x262f47, plate:0x6d7485, accent:0x8e3359, trace:0x44ecff, flare:0xff5074,
    glass:0x122039, ware:0x374c69, utility:0x425371
  }
];

// Seamless value noise in progressively finer bands. Stored as linear data,
// shared by the cloud, rock, road and metal shaders.
function makeNoise() {
  const n = 512, rng = randomSource(1427), data = new Uint8Array(n*n*4);
  const smooth = x=>x*x*(3-2*x);
  for(let ch=0; ch<4; ++ch) {
    const s = [8,32,128,512][ch];
    const field = Float32Array.from({length:s*s}, rng);
    for(let y=0;y<n;y++) {
      const vy=y*s/n, row=floor(vy), v=smooth(vy-row), a=row*s,b=((row+1)%s)*s;
      for(let x=0;x<n;x++) {
        const vx=x*s/n,i=floor(vx),j=(i+1)%s,u=smooth(vx-i);
        const l=field[a+i]*(1-u)+field[a+j]*u, r=field[b+i]*(1-u)+field[b+j]*u;
        data[(y*n+x)*4+ch]=255*(l*(1-v)+r*v);
      }
    }
  }
  const map = new THREE.DataTexture(data,n,n);
  map.wrapS=map.wrapT=THREE.RepeatWrapping;
  map.minFilter=THREE.LinearMipmapLinearFilter;
  map.magFilter=THREE.LinearFilter;
  map.generateMipmaps=true;
  map.anisotropy=4;
  map.needsUpdate=true;
  return map;
}

function skyDome(zone,theme,noise,axis) {
  const uniforms={
    uWind:{value:0},
    uClouds:{value:noise},
    uSun:{value:axis}
  };
  for(const key of ['skyTop','skyMid','horizon','clouds','sun']) uniforms[key]={value:new THREE.Color(zone[key])};
  const material = new THREE.ShaderMaterial({
    side:THREE.BackSide, depthWrite:false,
    uniforms,
    defines:{DISTRICT:theme},
    vertexShader:`
      varying vec3 vRay;
      void main(){
        vRay=position;
        vec3 cameraSpace=mat3(viewMatrix)*position;
        gl_Position=(projectionMatrix*vec4(cameraSpace,1.0)).xyww;
      }`,
    fragmentShader:`
      uniform sampler2D uClouds;
      uniform float uWind;
      uniform vec3 skyTop,skyMid,horizon,clouds,sun,uSun;
      varying vec3 vRay;
      float field(vec2 p){
        vec4 a=texture2D(uClouds,p);
        vec4 b=texture2D(uClouds,mat2(1.3,-1.5,1.5,1.3)*p+0.31);
        return dot(a,vec4(0.36,0.14,0.065,0.015))+dot(b,vec4(0.26,0.12,0.04,0.0));
      }
      void main(){
        vec3 ray=normalize(vRay);
        float h=max(0.0,ray.y);
        float facing=max(0.0,dot(ray,uSun));
        vec3 col=mix(horizon,skyMid,smoothstep(-0.06,0.27,h));
        col=mix(col,skyTop,smoothstep(0.13,0.74,h));
        vec2 uv=ray.xz / (0.09+h) * vec2(0.062,0.105);
        float n=field(uv+vec2(uWind,0.0));
        float haze=field(uv*0.65-vec2(0.0,uWind));
        float bank=smoothstep(0.48,0.62,n*0.85+haze*0.15)*smoothstep(0.015,0.22,h);
        col=mix(col,clouds*mix(0.58,1.28,haze),bank*.84);
        col+=sun*(.135*pow(facing,8.0)+0.42*pow(facing,120.0)+1.7*pow(facing,850.0));
        col+=sun*7.0*smoothstep(.99931,.99958,facing);
        #if DISTRICT == 2
          vec3 moon=normalize(vec3(0.47,0.41,-1.0));
          float d=length(moon-ray);
          col+=vec3(0.17,0.34,0.69)*exp(-d*12.0);
          col+=vec3(.82,.88,1.0)*(1.-smoothstep(.066,.068,d))*(1.0-0.82*bank);
          vec2 px=floor(ray.xz / (0.5+h)*750.0);
          float s=fract(sin(dot(px,vec2(91.347,17.458)))*43758.54);
          col+=vec3(.4,.45,.55)*step(.9991,s)*smoothstep(.12,.6,h)*(1.0-bank);
        #endif
        gl_FragColor=vec4(col,1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  const mesh=new THREE.Mesh(new THREE.SphereGeometry(1,40,20),material);
  mesh.frustumCulled=false;
  mesh.renderOrder=990;
  return mesh;
}

// One lit draw per structure. The auxiliary UV encodes emissive intensity,
// so lit windows and running lights stay batched with their parent geometry.
function landscapeMaterial(noise,terrain=false) {
  const m = new THREE.MeshStandardMaterial({
    vertexColors:true, roughness:terrain ? .99 : .78, metalness:terrain ? 0 : .12
  });
  m.customProgramCacheKey=()=>terrain?'district-rock-3':'district-alloy-3';
  m.onBeforeCompile=shader=>{
    shader.uniforms.uWear={value:noise};
    const vars='varying vec3 vSurface; varying float vGlow; varying vec3 vFace;\n';
    shader.vertexShader=vars+shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\n vSurface = position; vGlow = uv.x; vFace=abs(normal);');
    shader.fragmentShader=vars+'uniform sampler2D uWear;\n'+shader.fragmentShader
      .replace('#include <color_fragment>',`
        #include <color_fragment>
        vec2 p=vec2(vSurface.x+0.37*vSurface.z, vSurface.y+0.5*vSurface.z);
        vec4 patina=texture2D(uWear,p/28.0);
        ${terrain?`
          float bands=texture2D(uWear,vec2((vSurface.x+vSurface.z)*.001,vSurface.y*.044+patina.r*.03)).r;
          diffuseColor.rgb*=0.34+dot(patina,vec4(.3,.2,.16,.07))+bands*.44;
          diffuseColor.rgb*=mix(.74,1.,smoothstep(-1.,25.,vSurface.y));
        `:`
          vec2 facade=vec2(vFace.x>.5?vSurface.z:vSurface.x, vSurface.y);
          vec4 streak=texture2D(uWear,facade*vec2(.12,.008));
          vec2 panel=vec2(1.55,.81);
          vec2 bars=abs(mod(facade+panel*.5,panel)-panel*.5);
          vec2 aa=clamp(fwidth(facade)*.44,.003,.09);
          vec2 seam=1.-smoothstep(vec2(.016)-aa,vec2(.016)+aa,bars);
          float pattern=max(seam.x,seam.y)*(1.-smoothstep(.024,.09,max(aa.x,aa.y)));
          float grime=smoothstep(.27,.91,streak.r*.7+streak.g*.3);
          diffuseColor.rgb*=.83+dot(patina,vec4(.23,.14,.12,.08))-.16*grime;
          diffuseColor.rgb*=1.-pattern*.38*(1.-vFace.y);
          diffuseColor.rgb*=mix(.58,1.,smoothstep(-.22,3.2,vSurface.y));
        `}
      `).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n totalEmissiveRadiance += vColor.rgb*vGlow;');
  };
  return m;
}

const colors=new Map();
function color(c){
  if(c?.isColor) return c;
  if(!colors.has(c)) colors.set(c,new THREE.Color(c));
  return colors.get(c);
}
const tint=(c,m)=>color(c).clone().multiplyScalar(m);
const box=new THREE.BoxGeometry(1,1,1);
const tubes=new Map();
const pt=vec(), nm=vec(), scale=vec(), origin=vec(), rotation=new THREE.Quaternion(), euler=new THREE.Euler();
const up=vec(0,1,0);
const matrix=new THREE.Matrix4(), nMatrix=new THREE.Matrix3();
const edgeA=vec(), edgeB=vec();
function cylinder(sides,top){
  const key=sides+'/'+top;
  if(!tubes.has(key)) tubes.set(key,new THREE.CylinderGeometry(top,1,1,sides,1));
  return tubes.get(key);
}
class Batch {
  p=[]; normal=[]; colors=[]; uv=[]; idx=[];
  put(g,x,y,z,w,h,d,c,lux=0,q=null) {
    origin.set(x,y,z);
    scale.set(w,h,d);
    if(!q) rotation.identity();
    matrix.compose(origin,q||rotation,scale);
    nMatrix.getNormalMatrix(matrix);
    const {position,normal}=g.attributes;
    const start=this.p.length/3, rgb=color(c);
    for(let i=0;i<position.count;i++) {
      pt.fromBufferAttribute(position,i).applyMatrix4(matrix);
      nm.fromBufferAttribute(normal,i).applyNormalMatrix(nMatrix);
      this.p.push(pt.x,pt.y,pt.z); this.normal.push(nm.x,nm.y,nm.z);
      this.colors.push(rgb.r,rgb.g,rgb.b); this.uv.push(lux,0);
    }
    for(const k of g.index.array) this.idx.push(k+start);
  }
  box(x,y,z,w,h,d,c,lux=0,rx=0,ry=0,rz=0) {
    this.put(box,x,y,z,w,h,d,c,lux,
      rx||ry||rz?rotation.setFromEuler(euler.set(rx,ry,rz,'YXZ')):null);
  }
  tube(x,y,z,r,h,c,n=10,top=1,lux=0){
    this.put(cylinder(n,top),x,y,z,r,h,r,c,lux);
  }
  link(a,b,r,c,sides=6,lux=0,top=1) {
    edgeA.set(...a); edgeB.set(...b);
    const length=edgeA.distanceTo(edgeB);
    rotation.setFromUnitVectors(up,edgeB.sub(edgeA).normalize());
    this.put(sides===0?box:cylinder(sides,top),(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2,r,length,r,c,lux,rotation);
  }
  face(a,b,c,t,d=null,lux=0){
    const start=this.p.length/3, rgb=color(t);
    edgeA.set(...b).sub(pt.set(...a)); edgeB.set(...c).sub(pt);
    nm.crossVectors(edgeA,edgeB).normalize();
    for(const v of d?[a,b,c,d]:[a,b,c]){
      this.p.push(...v); this.normal.push(nm.x,nm.y,nm.z);
      this.colors.push(rgb.r,rgb.g,rgb.b); this.uv.push(lux,0);
    }
    this.idx.push(start,start+1,start+2);
    if(d) this.idx.push(start,start+2,start+3);
  }
  build(material,cast=true,receive=true){
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));
    g.setAttribute('normal',new THREE.Float32BufferAttribute(this.normal,3));
    g.setAttribute('color',new THREE.Float32BufferAttribute(this.colors,3));
    g.setAttribute('uv',new THREE.Float32BufferAttribute(this.uv,2));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    const m=new THREE.Mesh(g,material);
    m.castShadow=cast;
    m.receiveShadow=receive;
    return m;
  }
}

// A small floor mask holds service aprons, contact shadows and light pools.
// Repaint only when the visible buildings change, including demolition.
function apronMask(){
  const n=512, scale=n/256, data=new Uint8Array(n*n*4);
  const map=new THREE.DataTexture(data,n,n);
  map.magFilter=map.minFilter=THREE.LinearFilter;
  let previous=0;
  function update(blocks){
    let live=0;
    for(let i=0;i<blocks.length;i++)if(blocks[i].mesh.visible)live|=1<<i;
    if(live===previous)return;
    previous=live;
    data.fill(0);
    for(const {x,z,w,d,mesh} of blocks){
      const left=floor((x-w/2+119)*scale),right=floor((x+w/2+137)*scale);
      const start=floor((z-d/2+119)*scale),end=floor((z+d/2+137)*scale);
      for(let j=start;j<=end;j++)for(let i=left;i<=right;i++){
        const u=abs((i+.5)/scale-128-x),v=abs((j+.5)/scale-128-z);
        const dx=u-w*.5,dz=v-d*.5;
        const edge=max(dx,dz,(dx+dz)*.7-.17);
        const offset=(i+j*n)*4;
        if(edge<1.52)data[offset]=255;
        if(edge>1.58&&edge<2.1)data[offset+1]=255;
        if(mesh.visible){
          data[offset+2]=max(data[offset+2],255*Math.exp(-max(edge,0)*1.06));
          const lamp=Math.exp(-.073*(u*u+dz*dz*.48));
          data[offset+3]=max(data[offset+3],lamp*255);
        }
      }
    }
    map.needsUpdate=true;
  }
  return {map,update};
}

// The rings and paved lanes use world coordinates. Analytic lines with
// derivative widths keep the markings clean at low grazing angles.
function groundSurface(zone,theme,noise,apron){
  const mat=new THREE.MeshStandardMaterial({roughness:theme===2 ? .42 : .94, metalness:theme===2 ? .16 : 0});
  mat.customProgramCacheKey=()=> 'district-ground-v4-'+theme;
  mat.onBeforeCompile=s=>{
    s.uniforms.grain={value:noise};
    s.uniforms.apron={value:apron};
    for(const k of ['land','road','shoulder','ink','paint']) s.uniforms['t_'+k]={value:color(zone[k])};
    s.vertexShader='varying vec2 vLot;\n'+s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vLot=position.xz;');
    s.fragmentShader=`
      varying vec2 vLot;
      uniform vec3 t_land,t_road,t_shoulder,t_ink,t_paint;
      uniform sampler2D grain;
      uniform sampler2D apron;
      float stripe(float x, float width){
        float aa=clamp(fwidth(x)*0.5,0.001,.9);
        return 1.-smoothstep(width-aa,width+aa,abs(x));
      }
      float repeatLine(float pos,float interval,float width){
        return stripe(mod(pos+interval*.5,interval)-interval*.5,width);
      }
    `+s.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 p=vLot;
      vec4 a=texture2D(grain,p/125.0);
      vec4 detail=texture2D(grain,p/14.);
      vec4 medium=texture2D(grain,p/51.+vec2(.07,.2));
      float roadX=min(abs(p.x),abs(abs(p.x)-62.)+2.);
      float roadZ=min(min(abs(p.y-34.),abs(p.y+60.)),abs(p.y+8.))+1.5;
      float edge=min(roadX,roadZ);
      float s=roadX<roadZ?p.y:p.x;
      float sand=dot(a,vec4(.33,.22,.16,.14))+dot(detail,vec4(.13,.08,.15,.18));
      float drift=dot(medium,vec4(.5,.25,.16,.09));
      float bare=smoothstep(.3,.82,drift);
      float asphalt=1.-smoothstep(7.6,7.8,edge);
      float curb=1.-smoothstep(8.8,9.3,edge);
      float pit=smoothstep(.78,.94,detail.z*.6+detail.w*.4);
      vec3 soil=t_land*(sand+.24+drift*.39-pit*.27);
      vec3 slab=t_road*(.59+dot(detail,vec4(.1,.2,.18,.21))+a.g*.14);
      float seam=max(repeatLine(p.x,4.,.019),repeatLine(p.y,4.,.019));
      float gutter=stripe(edge-7.98,.16);
      float grate=repeatLine(s,.2,.031);
      float splits=repeatLine(s,4.,.03);
      vec3 hard=mix(t_shoulder*(.85+detail.g*.3)*(1.0-.55*gutter-.28*gutter*grate-.45*splits),slab,asphalt);
      hard*=1.-seam*.25;
      float lanes=step(1.5,roadX-roadZ)+step(1.5,roadZ-roadX);
      float track=stripe(edge-3.1,.48)+stripe(edge-5.1,.48);
      hard*=1.-.16*track*lanes;
      float outside=stripe(edge-7.1,.105);
      float dashed=stripe(edge,.074)*repeatLine(s,7.5,2.1);
      float twin=stripe(edge-6.78,.047);
      float hatch=stripe(edge-6.23,.38)*repeatLine(s+edge,.88,.18)*repeatLine(s,34.,3.6);
      float block=repeatLine(s,12.,.22)*stripe(edge-7.28,.17);
      float clear=1.-smoothstep(113.,120.,max(abs(p.x),abs(p.y)));
      float worn=(.55+.44*detail.b)*clear;
      hard=mix(hard,t_paint,max(dashed,max(twin,block))*lanes*worn);
      hard=mix(hard,t_ink,max(outside,hatch)*lanes*worn);
      // The southern insertion pad has a segmented painted compass ring.
      vec2 pad=p-vec2(0.,78.);
      float radius=length(pad);
      float angle=atan(pad.y,pad.x);
      float rings=max(stripe(radius-10.,.1),stripe(radius-10.5,.06));
      float marks=repeatLine(angle,0.392699,.013)*stripe(radius-9.4,.49);
      float slabPad=1.-smoothstep(11.75,12.,radius);
      hard=mix(hard,mix(slab*(1.3-seam*.36),t_ink,max(rings,marks)*worn),slabPad);
      float erode=smoothstep(4.5,9.3,edge)*bare;
      float surf=max(slabPad,curb*clear*(1.0-erode));
      vec4 contact=texture2D(apron,p/256.+.5);
      vec3 foundation=mix(soil,slab*(1.26-.42*seam),contact.x);
      foundation=mix(foundation,t_ink*.68,contact.y*.74*worn);
      diffuseColor.rgb=mix(foundation,hard,surf);
      diffuseColor.rgb*=1.-.61*contact.z;
      ${theme===2?`
        float pools=1.0-smoothstep(0.,3.5,abs(edge-7.28));
        diffuseColor.rgb+=vec3(.022,.1,.14)*pools*lanes*detail.r;
        diffuseColor.rgb+=vec3(.09,.52,.59)*contact.w*(.65+detail.g*.5);
      `:''}
    `);
  };
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(660,660).rotateX(-PI/2),mat);
  floor.receiveShadow=true;
  return floor;
}

// x, z, footprint width/depth, height, family. 0 = relay mast, 1 = hangar,
// 2 = heat exchangers, 3 = cargo, 4 = apartment stack.
const plans=[
  [
    [-24,56,13,17,17,0], [28,56,17,15,11,1], [86,71,16,18,21,2], [-68,87,24,13,10,1],
    [50,94,13,12,18,0], [-16,18,10,12,4.6,3], [41,15,16,12,19,2], [-45,5,12,14,12,1],
    [-89,41,13,12,18,0], [92,18,17,20,10,1], [-83,-15,18,16,17,2], [68,-19,15,10,4.4,3],
    [23,-31,20,14,9,1], [-33,-34,14,18,22,0], [-88,-54,17,14,9,1], [90,-70,16,15,18,0],
    [43,-85,14,16,18,2], [-17,-85,12,19,10,1], [-60,-94,13,16,13,2], [17,96,9,16,4.8,3],
    [-68,58,12,10,4.3,3], [21,-99,10,12,13,0]
  ],[
    [23,60,12,20,18,0], [-36,76,21,13,9,1], [66,89,19,16,10,1], [-90,58,15,18,19,2],
    [-21,32,16,16,12,1], [41,28,12,10,4.5,3], [92,46,18,13,20,0], [-64,9,17,15,13,2],
    [22,-1,12,14,14,2], [-29,-7,15,9,4.3,3], [69,-8,14,18,10,1], [-86,-33,17,11,10,1],
    [43,-36,15,19,11,1], [-16,-34,10,12,17,0], [-53,-36,11,12,4.8,3], [93,-49,14,13,15,2],
    [-36,-77,18,15,12,1], [28,-74,13,14,4.6,3], [-72,-96,15,16,20,0], [72,-88,16,20,13,2],
    [13,-100,8,14,14,0]
  ],[
    [-29,57,18,20,33,4], [29,57,19,20,24,4], [-62,78,17,13,17,0], [83,87,18,17,31,4],
    [63,60,17,12,10,1], [-90,35,13,19,13,1], [18,28,11,10,4.7,3], [-29,13,16,17,10,1],
    [31,2,18,17,29,4], [-65,1,14,15,17,2], [89,13,18,18,35,4], [-94,-19,14,14,24,4],
    [62,-22,16,13,16,0], [-29,-31,18,20,26,4], [19,-32,14,12,4.4,3], [93,-51,15,14,4.8,3],
    [-89,-71,13,15,16,0], [-27,-80,18,17,31,4], [29,-82,18,19,14,1], [68,-92,18,17,29,4],
    [-62,-94,16,13,11,1], [-46,92,11,10,4.5,3]
  ]
];

function stencil(b,x,y,z,width,sign,value,zone){
  const glyphs=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg'];
  const strokes=[[0,1,1,0],[.5,.5,0,1],[.5,-.5,0,1],[0,-1,1,0],[-.5,-.5,0,1],[-.5,.5,0,1],[0,0,1,0]];
  b.box(x,y,z,.19,width*2.67,width*3.18,zone.structure);
  b.box(x+sign*.1,y,z-sign*width*1.37,.09,width*2.31,width*.21,zone.accent,.23);
  for(let i=0;i<2;i++){
    const digit=i?value%10:floor(value/10);
    for(const stroke of glyphs[digit]){
      const [u,v,w,h]=strokes[stroke.charCodeAt(0)-97];
      b.box(x+sign*.145,y+width*v,z-sign*width*(u+(i-.5)*1.37-.07),.055,
        width*(h+.15),width*(w+.15),zone.paint,.3);
    }
  }
}

function structure(w,d,h,type,zone,rand,night,number){
  const b=new Batch();
  const {structure:frame,accent,trace,glass,ware,utility,plate,flare,paint}=zone;
  const beacon=night?4:2.2;
  // Inset plinth and durable corner feet.
  b.box(0,.43,0,w,.86,d,frame);
  b.box(0,.88,0,w-.3,.15,d-.3,utility);
  const finish=tint(plate,.82+rand()*.28);
  if(type===3){
    // Offset modular storage cassettes.
    const rows=w>11?3:2, ww=w/rows;
    for(let i=0;i<rows;i++){
      const x=ww*(i-(rows-1)/2);
      const shell=i===0?accent:i===1?ware:plate;
      b.box(x,.45+h/2,0,ww-.18,h-.95,d-.3,shell);
      b.box(x,h-.15,0,ww-.08,.3,d-.04,frame);
      b.box(x,h-.06,0,ww-.65,.12,d-.6,shell);
      for(const sign of [-1,1]){
        b.box(x,.4+h/2,sign*(d/2-.12),ww-.55,h-1.45,.18,frame);
        b.box(x,.4+h/2,sign*(d/2-.01),ww-.8,h-1.72,.09,shell);
        b.box(x,h*.57,sign*(d/2+.055),.09,h-1.78,.064,utility);
        b.box(x,h-.56,sign*(d/2+.05),.91,.17,.08,zone.ink,.2);
      }
    }
    for(const sign of [-1,1])
      for(let i=-d/2+.45;i<d/2;i+=.86)
        b.box(sign*(w/2-.08),h/2+.4,i,.22,h-.97,.14,frame);
    return b;
  }
  if(type===2){
    // Heat recovery station. Vertical circulation tanks share a catwalk.
    b.box(0,h*.27,0,w-.4,h*.46,d-.4,ware);
    b.box(0,h*.5,0,w-.08,.35,d-.08,frame);
    const rad=min(w*.215,d*.28);
    for(const sign of [-1,1]){
      const x=w*.245*sign;
      b.tube(x,h*.69,0,rad,h*.42,finish,12);
      b.tube(x,h*.83,0,rad+.09,.86,accent,12);
      b.tube(x,h*.92,0,rad+.13,h*.09,frame,12,.86);
      b.tube(x,h*.974,0,rad*.81,h*.052,ware,12);
      b.tube(x,h*.993,0,rad*.65,.09,glass,12);
      b.tube(x,h*.89,0,rad+.1,.15,trace,12,1,beacon);
      for(const side of [-1,1]){
        let z=side*(d*.5-.52);
        for(let j=-1;j<=1;j++){
          let xx=x+j*.68;
          const tip=h*(.68+.025*j);
          b.tube(xx,tip*.5,z,.28,tip,utility,8);
          b.link([xx,tip,z],[xx,tip,0],.28,utility,8);
          b.tube(xx,tip-.62,z,.36,.24,accent,8);
        }
      }
      b.box(sign*w*.25,h*.28,0,w*.32,h*.4,d-.49,frame);
      for(const s of [-1,1]){
        b.box(sign*w*.26,h*.31,s*(d*.5-.13),w*.34,h*.36,.28,finish);
        b.box(sign*w*.26,h*.38,s*(d*.5+.03),w*.34,.51,.11,accent);
      }
      b.box(sign*(w/2-.08),h*.41,0,.21,.22,d*.74,trace,beacon);
      for(let i=-2;i<=2;i++)
        b.box(sign*(w/2-.1),h*.24,i*1.25,.24,h*.25,.61,frame);
    }
    return b;
  }
  const cap=type===0?h*.74:h-.82;
  b.box(0,(cap+.75)/2,0,w-.74,cap-.75,d-.74,finish);
  b.box(0,cap-.31,0,w-.33,.62,d-.33,frame);
  b.box(0,cap-.08,0,w,.16,d,finish);
  b.box(0,cap-.71,0,w-.41,.24,d-.41,accent);
  for(const sign of [-1,1]){
    // Window strips wrap both principal elevations.
    const rows=type===1?1:max(1,floor((cap-2.8)/3.2));
    for(let j=0;j<rows;j++){
      const y=cap-1.69-3.2*j;
      const lit=rand()<.45;
      b.box(0,y,sign*(d/2-.34),w-1.65,1.16,.17,glass);
      b.box(sign*(w/2-.34),y,0,.17,1.16,d-1.65,glass);
      b.box(w*.17,y+.34,sign*(d/2-.205),w*.39,.115,.065,lit?flare:trace,beacon*.56);
      b.box(sign*(w/2-.205),y+.34,d*.19,.065,.115,d*.28,lit?trace:flare,beacon*.55);
      if(night){
        for(let k=-2;k<=2;k++){
          if(rand()>.45)b.box(k*w*.14,y-.15,sign*(d/2-.217),w*.11,.58,.07,rand()>.55?trace:0xffcd90,rand()*1.2);
          if(rand()>.45)b.box(sign*(w/2-.217),y-.15,k*d*.14,.07,.58,d*.11,rand()>.55?trace:0xffcd90,rand()*1.2);
        }
      }
    }
    for(const col of [-1,1]){
      b.box(col*(w/2-.62),cap/2,sign*(d/2-.62),.83,cap,1.04,frame);
      b.box(col*(w/2-.62),cap*.69,sign*(d/2-.2),.91,cap*.45,.42,accent);
      b.box(col*(w/2-.62),cap*.29,sign*(d/2-.16),.4,.25,.38,zone.ink,.65);
      b.box(col*w*.26,cap*.51,sign*(d/2-.13),.23,cap*.9,.22,ware);
      b.box(sign*(w/2-.12),cap*.51,col*d*.24,.25,cap*.9,.3,ware);
    }
    if(type!==4) {
      const top=min(cap-2.53,5.27);
      b.box(0,top/2,sign*(d/2-.16),w*.45,top,.36,frame);
      b.box(0,top/2,sign*(d/2+.03),w*.37,top-.52,.12,ware);
      for(let k=.68;k<top-.45;k+=.55) b.box(0,k,sign*(d/2+.1),w*.37,.07,.06,frame);
      b.box(0,top-.15,sign*(d/2+.052),w*.38,.13,.08,trace,beacon);
      b.box(sign*(w/2-.21),2.55,0,.39,3.4,d*.37,frame);
      for(let k=0;k<6;k++) b.box(sign*(w/2-.016),1.18+k*.5,0,.25,.15,d*.32,utility);
      if(type===1&&cap>7.6)stencil(b,sign*(w/2-.16),5.38,0,.69,sign,number,zone);
      if(type===0)stencil(b,sign*(w/2-.09),cap*.64,0,1.09,sign,number,zone);
      for(const side of [-1,1]){
        const line=z=>[sign*(w/2-.15),z===1?1:cap-2.44,side*d*(z===1?.395:.272)];
        b.link(line(1),line(2),.37,frame,0);
        b.box(sign*(w/2-.31),1.33,side*d*.394,.64,1.69,.82,utility);
        b.box(sign*(w/2-.045),1.97,side*d*.394,.23,.35,.87,zone.ink,.12);
        b.box(side*w*.332,2.78,sign*(d/2-.18),.43,4.1,.55,ware);
        b.box(side*w*.332,4.68,sign*(d/2+.02),.51,.24,.32,flare,beacon*.8);
      }
    }else{
      b.box(0,1.8,sign*(d/2-.12),w*.42,2.92,.33,glass);
      b.box(0,3.25,sign*(d/2-.5),w*.47,.39,1.5,frame);
      b.box(0,3.25,sign*(d/2+.29),w*.41,.1,.11,trace,beacon);
      b.box(sign*(w/2-.08),cap*.58,-d*.22,.26,cap*.73,.3,flare,beacon);
      b.box(-w*.38,cap*.58,sign*(d/2-.08),.26,cap*.73,.26,trace,beacon);
      stencil(b,sign*(w/2-.12),2.39,0,1.12,sign,number,zone);
    }
    b.box(0,cap+.22,sign*(d/2-.36),w-.45,.47,.34,ware);
    b.box(sign*(w/2-.36),cap+.22,0,.34,.47,d-.45,ware);
    b.box(w*.28*sign,cap+.37,d*.22,2.4,.74,3.5,utility);
    b.box(w*.28*sign,cap+.74,d*.22,2.01,.12,2.95,glass);
  }
  if(type===0){
    // Twin uplink masts and their rotating joint housings.
    b.box(0,cap+.45,0,w*.55,.9,d*.47,ware);
    for(const sign of [-1,1]){
      const x=w*.14*sign, dh=h-cap-(sign>0?0:.85);
      b.tube(x,cap+dh*.48,0,.44,dh*.96,frame,8,.49);
      b.tube(x,cap+dh*.48,0,.51,.34,accent,8);
      b.tube(x,cap+dh*.96,0,.22,.29,flare,8,1,beacon*1.3);
      b.box(x,cap+dh*.62,0,.49,.25,2.45,finish);
      b.box(x,cap+dh*.79,0,.42,.14,1.84,finish);
    }
  }
  return b;
}

function outcrop(b,x,z,rx,rz,h,base,top,rng,ice) {
  const count=6+floor(rng()*5), points=[];
  for(let i=0;i<count;i++){
    const a=(i+rng()*.31)*TAU/count,r=.73+rng()*.27;
    points.push([sin(a)*r*rx, cos(a)*r*rz, rng()*.07-.035]);
  }
  const layers=ice?[[0,1],[.47,.62],[.7,.41],[.76,.38],[.98,.09]]
    : [[0,1],[.26,.89],[.34,.73],[.68,.68],[.77,.57],[.87,.61],[.95,.57],[1,.46]];
  const dx=(rng()-.5)*rx*.48, dz=(rng()-.5)*rz*.48;
  let prev;
  for(let k=0;k<layers.length;k++){
    const [u,r]=layers[k];
    const curr=points.map(([px,pz,dh])=>[x+px*r+dx*u,h*(u+dh)-1,z+pz*r+dz*u]);
    if(prev){
      for(let i=0;i<count;i++){
        const j=(i+1)%count;
        const c=ice?(k>2?top:base):(k===5?top:k===2?tint(top,.77):base);
        b.face(prev[i],prev[j],curr[j],tint(c,.71+rng()*.36),curr[i]);
      }
    }
    prev=curr;
  }
  for(let i=0;i<count;i++) b.face(prev[i],prev[(i+1)%count],[x+dx,h-1+max(.2,h*.035),z+dz],top);
}

function mountains(zone,theme,rng,material){
  const ice=theme===1,b=new Batch();
  // Broken mountain ridges behind the nearer buttes.
  for(let i=0;i<29;i++){
    const a=TAU*i/29,dist=226+rng()*57;
    outcrop(b,sin(a)*dist,cos(a)*dist,48+rng()*61,48+rng()*60,
      59+rng()*(ice?113:58),zone.range,ice?zone.cliffTop:zone.cliff,rng,true);
  }
  for(const side of [-1,1]){
    for(let i=-5;i<=5;i++){
      for(let axis=0;axis<2;axis++){
        const r=15+rng()*30, k=side*(129+r+rng()*21);
        const s=i*30+rng()*18;
        const opening=axis===1&&abs(s)<60;
        outcrop(b,axis===0?k:s,axis===0?s:k,r,r*(.87+rng()*.45),
          (opening?.47:1)*(25+rng()*(ice?68:53)),zone.cliff,zone.cliffTop,rng,ice);
      }
    }
  }
  return b.build(material,false);
}

function cityBackdrop(zone,rng,material){
  const b=new Batch();
  for(let i=0;i<92;i++){
    const a=i*TAU/92, dist=165+rng()*92;
    const x=sin(a)*dist,z=cos(a)*dist;
    const w=12+rng()*21, d=14+rng()*17, h=22+Math.pow(rng(),1.7)*117;
    const neon=rng()<.36?zone.flare:rng()<.73?zone.trace:0xbc85ff;
    b.box(x,h/2,z,w,h,d,tint(zone.glass,.73+rng()*.65));
    b.box(x,h+1,z,w*.91,3.3,d*.91,zone.structure);
    b.box(x,h+3,z,w*.72,3,d*.73,zone.plate);
    b.box(x,h-2,z,w+.25,.58,d+.25,neon,.74);
    if(h>90){
      b.tube(x,h+6,z,.62,21,zone.structure,5,.21);
      b.tube(x,h+17,z,.51,.91,zone.flare,5,1,5);
      b.box(x,h*.66,z,w+.45,1.1,d+.45,neon,1);
    }
    const sx=-Math.sign(x||1),sz=-Math.sign(z||1);
    b.box(x+w*.37,h*.52,z+sz*d/2,.36,h*.82,.3,neon,2.0);
    b.box(x+sx*w/2,h*.63,z-d*.36,.3,h*.68,.33,neon,1.6);
    const lit=rng()<.45?zone.trace:0xffdb95;
    for(let j=9;j<h-4;j+=5.2){
      if(rng()<.57)b.box(x-w*.05,j,z+sz*d*.5,w*(.34+rng()*.38),.67,.24,lit,rng());
      else b.box(x+sx*w*.5,j,z,.24,.7,d*.68,lit,rng());
    }
  }
  return b.build(material,false,false);
}

function fringe(b,theme,zone,rng) {
  const {structure:frame,ware,utility,accent,trace,flare,plate}=zone;
  const night=theme===2;
  // Service enclosure and elevated conduit trusses.
  for(const side of [-1,1]) for(const axis of [0,1]){
    const pos=(u,y,v)=>axis?[u,y,side*v]:[side*v,y,u];
    const wall=(u,y,v,w,h,d,c,lux=0)=>b.box(...pos(u,y,v),axis?w:d,h,axis?d:w,c,lux);
    wall(0,1.65,118,238,3.3,2.3,frame);
    wall(0,3.29,118,238,.45,2.64,utility);
    wall(0,2.96,116.84,238,.13,.13,night?trace:zone.ink,1.2);
    for(let i=-7;i<=7;i++){
      const f=i*15.65;
      wall(f,.95,116.98,14.8,1.46,.61,ware);
      wall(f,2.42,116.87,14.8,.55,.58,plate);
      wall(f,2.06,116.69,1.38,4.12,1.24,frame);
      wall(f,3.43,116.61,1.52,.57,1.33,accent);
      wall(f,3.68,116.62,1.22,.16,1.46,flare,2);
      if(i%2===0){
        wall(f,5.74,124,2.1,11.48,2.33,utility);
        wall(f,11.58,124,3.4,.63,4.2,frame);
        b.link(pos(f,7.1,124),pos(f+4.7,11.62,124),.9,ware,0);
        b.link(pos(f,7.1,124),pos(f-4.7,11.62,124),.9,ware,0);
      }
    }
    if(night){
      wall(0,12.43,124,292,1.71,4.7,frame);
      wall(0,12.71,121.6,292,.24,.22,trace,2);
    }else{
      for(const v of [123,125]){
        b.link(pos(-138,12.7,v),pos(138,12.7,v),.83,ware,10);
        for(let k=-6;k<=6;k++) b.link(pos(k*15.65-.26,12.7,v),pos(k*15.65+.26,12.7,v),.97,accent,10);
      }
    }
  }
}

function windFarm(group,b,zone,material,rng,rotors){
  const positions=[[-69,-143,41],[37,-139,53],[81,-151,39],[-141,63,53],[143,21,45],[-31,145,57],[37,141,38]];
  for(const [x,z,h] of positions){
    const f=Math.atan2(-x,-z)+rng()*.7-.35;
    b.tube(x,h/2,z,2.42,h,zone.plate,10,.45);
    b.tube(x,h-4.5,z,1.32,1.58,zone.accent,10,.96);
    b.box(x,h,z,3.1,3.25,6.2,zone.plate,0,0,f);
    b.tube(x,h+1.77,z,.43,.42,zone.flare,6,1,3.5);
    const blades=new Batch();
    for(let i=0;i<3;i++){
      const a=i*TAU/3;
      const at=(dist,off=0)=>[sin(a)*dist+cos(a)*off,cos(a)*dist-sin(a)*off,0];
      blades.link(at(1),at(h*.165),1.,zone.plate,6,0,.78);
      blades.link(at(h*.15),at(h*.39,-1.3),1.3,zone.plate,4,0,.37);
      blades.link(at(h*.39,-1.3),at(h*.45,-1.56),.51,zone.accent,4,0,.45);
    }
    blades.link([0,0,-.92],[0,0,2.1],1.68,zone.ware,10,0,.31);
    const rotor=blades.build(material,false);
    rotor.position.set(x+sin(f)*3.64,h,z+cos(f)*3.64);
    rotor.rotation.order='YXZ';
    rotor.rotation.y=f; rotor.rotation.z=rng()*TAU;
    rotors.push(rotor); group.add(rotor);
  }
}

function crane(b,x,z,sign,zone) {
  const {structure:frame,plate,accent,flare,ink}=zone;
  const at=(offset,y,width=0)=>[x+offset*sign,y,z+width];
  b.box(x,3,z,8,6,8,frame);
  for(const k of [-1,1]){
    for(const j of [-1,1]) b.box(...at(2*k,20,2*j),.56,34,.56,ink);
    for(let i=0;i<6;i++){
      b.link(at(-2,6+i*5,2*k),at(2,11+i*5,2*k),.33,accent,0);
      b.link(at(2*k,6+i*5,-2),at(2*k,11+i*5,2),.33,accent,0);
      b.box(...at(0,6+i*5,2*k),4.36,.43,.41,ink);
    }
  }
  b.box(x,36.6,z,6.4,2.1,6.4,frame);
  b.box(...at(9,38),42,1.1,4,ink);
  b.box(...at(9,41),42,.48,2.9,ink);
  b.box(...at(-9,36),6,3.2,3.6,plate);
  b.box(...at(3,35.39),3,3.3,3.2,frame);
  for(let i=0;i<14;i++){
    for(const k of [-1,1])b.link(at(i*3-12,38.2,k*1.5),at(i*3-9,41,k*1.5),.3,ink,0);
  }
  b.link(at(-9,41),at(0,47),.28,frame,0);
  b.link(at(0,47),at(21,41),.28,frame,0);
  b.box(x,44,z,1.1,7,1.1,accent);
  b.box(x,47.5,z,.68,.54,.68,flare,2);
  b.link(at(21,37.5),at(21,23),.18,frame,0);
  b.box(...at(21,22.7),1.1,1.4,1.3,ink);
}

function dressing(b,theme,zone,rng){
  if(theme===2)return;
  const ice=theme===1;
  for(let i=0;i<105;i++){
    const k=(rng()-.5)*230;
    const v=(rng()<.5?-1:1)*(119+rng()*17);
    const x=i%2?k:v,z=i%2?v:k;
    const h=2+rng()*9;
    b.tube(x,h*.18,z,h*.58,h*.47,zone.cliff,7,.61);
    if(ice){
      b.tube(x,h*.45,z,h*.22,h*.38,0x34505b,5,.17);
      b.tube(x,h*.68,z,h*.20,h*.39,0x405864,5,.2);
      b.tube(x,h*.91,z,h*.149,h*.48,zone.cliffTop,5,.01);
    }
  }
  for(let i=0;i<170;i++){
    const x=(rng()-.5)*226,z=(rng()-.5)*226;
    if(min(abs(x),abs(abs(x)-62),abs(z-34),abs(z+60),abs(z+8))<10) continue;
    const size=.12+rng()*.32;
    for(let j=0;j<5;j++){
      const sc=size*(.27+rng()*.72);
      b.tube(x+rng()*4,.17*sc,z+rng()*4,sc,sc*.76,ice?zone.cliffTop:tint(zone.cliff,.8+rng()*.36),5,.64);
    }
  }
}

function snow(rng) {
  const count=6000, positions=new Float32Array(count*3);
  for(let i=0;i<count;i++){
    positions[i*3]=(rng()-.5)*252; positions[i*3+1]=rng()*45; positions[i*3+2]=(rng()-.5)*252;
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(positions,3));
  const m=new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,
    uniforms:{time:{value:0}},
    vertexShader:`
      uniform float time;
      varying float alpha;
      void main(){
        vec3 p=position;
        p.x+=sin(time*.74+p.z)*1.18;
        p.z=mod(p.z+126.+time*2.45,252.)-126.;
        p.y=mod(p.y-time*1.93,45.);
        vec4 mv=modelViewMatrix*vec4(p,1.);
        alpha=.77*(1.-smoothstep(23.,78.,-mv.z));
        gl_PointSize=clamp(33./max(.01,-mv.z),1.,4.);
        gl_Position=projectionMatrix*mv;
      }`,
    fragmentShader:`
      varying float alpha;
      void main(){
        float d=length(gl_PointCoord-.5);
        gl_FragColor=vec4(.9,.95,1.,alpha*(1.-smoothstep(.2,.5,d)));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  return new THREE.Points(g,m);
}

export function createWorld(scene, theme=0) {
  const zone=zones[theme], rand=randomSource(456+theme*23);
  const group=new THREE.Group();
  group.name='District';
  const oldFog=scene.fog,oldBackground=scene.background;
  scene.fog=new THREE.FogExp2(zone.fog,zone.density);
  scene.background=color(zone.horizon).clone();
  scene.add(group);
  const axis=vec(...zone.sunDir).normalize();
  const key=new THREE.DirectionalLight(zone.sun,zone.sunPower);
  key.position.copy(axis).multiplyScalar(230);
  key.castShadow=true;
  Object.assign(key.shadow.camera,{left:-154,right:154,bottom:-153,top:153,near:15,far:435});
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.mapSize.set(2048,2048);
  key.shadow.bias=-.00014;
  key.shadow.normalBias=.106;
  key.shadow.radius=1.55;
  const fill=new THREE.HemisphereLight(...zone.hemi);
  const rim=new THREE.DirectionalLight(theme===2?0xff7597:0xd5e5ff,theme===2?1.24:.78);
  rim.position.set(78,37,95);
  group.add(key,key.target,fill,rim);
  const noise=makeNoise(),metal=landscapeMaterial(noise),rock=landscapeMaterial(noise,true);
  const sky=skyDome(zone,theme,noise,axis);
  const apron=apronMask(),ground=groundSurface(zone,theme,noise,apron.map);
  const night=theme===2;
  group.add(sky,ground,night?cityBackdrop(zone,rand,metal):mountains(zone,theme,rand,rock));
  const b=new Batch(),rotors=[];
  fringe(b,theme,zone,rand);
  if(!night)windFarm(group,b,zone,metal,rand,rotors);
  if(theme!==1){
    crane(b,-39,-133,1,zone);
    crane(b,69,132,-1,zone);
  }
  dressing(b,theme,zone,rand);
  group.add(b.build(metal,false));
  const flakes=theme===1?snow(rand):null;
  if(flakes)group.add(flakes);
  const blocks=plans[theme].map(([x,z,w,d,h,type],index)=>{
    const mesh=structure(w,d,h,type,zone,rand,night,index+1).build(metal);
    mesh.position.set(x,0,z);
    mesh.name='District block '+(index+1);
    group.add(mesh);
    const hp=[175,145,205,70,235][type];
    return {mesh,x,z,w,d,h,hp,maxHp:hp};
  });
  apron.update(blocks);
  return {
    blocks,
    tick(dt,elapsed){
      apron.update(blocks);
      for(const rotor of rotors)rotor.rotation.z+=dt*.28;
      sky.material.uniforms.uWind.value+=dt*.00087;
      if(flakes)flakes.material.uniforms.time.value+=dt;
    },
    dispose(){
      group.removeFromParent();
      scene.fog=oldFog;
      scene.background=oldBackground;
      key.shadow.dispose();
      const materials=new Set([metal,rock]);
      group.traverse(o=>{
        if(o.geometry)o.geometry.dispose();
        if(o.material)materials.add(o.material);
      });
      for(const material of materials)material.dispose();
      noise.dispose();
      apron.map.dispose();
    }
  };
}

// Shared with the small objective meshes, so an entire housing can be drawn
// together even when it has dozens of industrial details.
export { Batch as DistrictGeometry };
