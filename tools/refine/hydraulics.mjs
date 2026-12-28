// Rigid hydraulic assemblies for the Motion LOD0 exports. Dimensions are
// thousandths of a glTF unit. Measure each side instead of mirroring the rig.
import {Matrix4, Quaternion, Ray, Vector3} from 'three'
import {workshop} from './machining.mjs'

const vec = a => new Vector3(...a)
const along = (p, v, amount) => p.clone().addScaledVector(v, amount)
const axisOf = (p, q) => q.clone().sub(p).normalize()
const point = matrix => new Vector3().setFromMatrixPosition(matrix).multiplyScalar(1000)

// blocks are bufferViews, already sliced to the start of each view.
export function survey(doc, blocks) {
  function field(index) {
    const a=doc.accessors[index], view=doc.bufferViews[a.bufferView], buf=blocks[a.bufferView]
    const width={SCALAR:1,VEC3:3,VEC4:4,MAT4:16}[a.type]
    const read={5121:'readUInt8',5123:'readUInt16LE',5125:'readUInt32LE',5126:'readFloatLE'}[a.componentType]
    const size={5121:1,5123:2,5125:4,5126:4}[a.componentType]
    if(!read || !width || a.sparse) throw Error('Unsupported rigid accessor '+index)
    const stride=view.byteStride || width*size
    const get=(i,j=0)=>buf[read]((a.byteOffset||0)+stride*i+j*size)
    return {count:a.count,get,row:i=>Array.from({length:width},(_,j)=>get(i,j))}
  }
  const skin=doc.skins[0], inv=field(skin.inverseBindMatrices)
  const joints=skin.joints.map(i=>doc.nodes[i].name)
  const parents=new Map()
  doc.nodes.forEach((n,i)=>n.children?.forEach(c=>parents.set(c,i)))
  const pins=joints.map((_,i)=>point(new Matrix4().fromArray(inv.row(i)).invert()))
  const p=doc.meshes[0].primitives[0], idx=field(p.indices)
  const pos=field(p.attributes.POSITION), owner=field(p.attributes.JOINTS_0)
  const groups=joints.map((name,i)=>({
    name, id:skin.joints[i], pin:pins[i], parent:doc.nodes[parents.get(skin.joints[i])]?.name,
    vertices:[], triangles:[]
  }))
  const points=Array.from({length:pos.count},(_,i)=>vec(pos.row(i)).multiplyScalar(1000))
  points.forEach((v,i)=>groups[owner.get(i)].vertices.push(v))
  for(let i=0;i<idx.count;i+=3) {
    const a=idx.get(i), b=idx.get(i+1), c=idx.get(i+2)
    groups[owner.get(a)].triangles.push([points[a],points[b],points[c]])
  }
  return {groups:new Map(groups.map(g=>[g.name,g])),parents,field}
}

// All Motion tracks are baked at common times per clip. Recover actual
// pin travel so the sleeve never exits the bore or drives into the cap.
function stroke(doc, rig, body, shaft) {
  const chain=new Set()
  for(const part of [body,shaft]) {
    for(let i=part.id;i!==undefined;i=rig.parents.get(i)) chain.add(i)
  }
  const order=[...chain].sort((i,j)=>i-j)
  const frames=new Map(order.map(i=>[i,new Matrix4()]))
  const lengths=[body.pin.distanceTo(shaft.pin)]
  for(const clip of doc.animations) {
    const tracks=new Map(order.map(i=>[i,{}]))
    const times=rig.field(clip.samplers[0].input)
    for(const c of clip.channels) {
      if(!chain.has(c.target.node)) continue
      const s=clip.samplers[c.sampler], input=rig.field(s.input)
      if(input.count!==times.count) throw Error('Expected common baked keys')
      for(let k=0;k<times.count;k++) {
        if(input.get(k)!==times.get(k)) throw Error('Inconsistent timeline '+clip.name)
      }
      tracks.get(c.target.node)[c.target.path]=rig.field(s.output)
    }
    for(let k=0;k<times.count;k++) {
      for(const i of order) {
        const node=doc.nodes[i], t=tracks.get(i), parent=rig.parents.get(i), m=frames.get(i)
        if(t.scale || node.scale || node.matrix || parent>=i) throw Error('Expected ordered rigid joints')
        const v=vec(t.translation?.row(k) || node.translation || [0,0,0])
        const q=new Quaternion(...(t.rotation?.row(k) || node.rotation || [0,0,0,1]))
        m.makeRotationFromQuaternion(q.normalize()).setPosition(v)
        if(parent!==undefined) m.premultiply(frames.get(parent))
      }
      lengths.push(point(frames.get(body.id)).distanceTo(point(frames.get(shaft.id))))
    }
  }
  return {min:Math.min(...lengths),max:Math.max(...lengths)}
}

// A turned tube has a long straight section between two vertex rings.
// Use its measured radial envelope. End fillets and wide crimp collars
// would otherwise overstate the radius of the working piston.
function journal(part, axis) {
  const stations=part.vertices.map(v=>{
    const d=v.clone().sub(part.pin), z=d.dot(axis)
    return {z,r:d.addScaledVector(axis,-z).length()}
  }).sort((a,b)=>a.z-b.z)
  if(stations.length<6) throw Error('No independent shell for '+part.name)
  const end=stations.at(-1).z
  let start=0,stop=0
  for(let i=1;i<stations.length;i++) {
    const left=stations[i-1].z, right=stations[i].z
    if(right-left>stop-start) { start=left; stop=right }
  }
  const radius=Math.max(...stations.filter(s=>s.z>=start-.001*end && s.z<=stop+.001*end).map(s=>s.r))
  if(!(end>0 && stop-start>.4*end && radius>0)) throw Error('Inspect shaft topology '+part.name)
  return {radius,end,start,stop}
}

// Only attach a retention screw if the parent actually has a flat,
// exposed pin face in the expected band. Probe its seat in six places.
function retain(w, parent, pin, out, r) {
  if(!parent) return
  function depth(origin) {
    const ray=new Ray(origin,out), hit=new Vector3()
    let surface=0
    for(const triangle of parent.triangles) {
      if(ray.intersectTriangle(...triangle,false,hit)) surface=Math.max(surface,hit.distanceTo(origin))
    }
    return surface
  }
  const d=depth(pin)
  if(d<1.25*r || d>2.5*r) return
  const centre=along(pin,out,d)
  let size=.65*r
  for(let j=0;j<6;j++) {
    const a=j*Math.PI/3, probe=pin.clone().add(vec([0,Math.cos(a),Math.sin(a)]).multiplyScalar(size))
    if(Math.abs(depth(probe)-d)>.14*r) size=.45*r
  }
  w.mount(parent.name,centre.toArray(),out.toArray())
  w.screw(0,0,.02*r,size,.15)
}

function mechanism(w, doc, rig, side, tune, prefix='') {
  const body=rig.groups.get(prefix+'Cylinder.'+side), shaft=rig.groups.get(prefix+'Piston.'+side)
  const down=axisOf(body.pin,shaft.pin), up=down.clone().negate()
  const out=vec([side==='L'?1:-1,0,0])
  const radial=out.clone().addScaledVector(down,-out.dot(down)).normalize()
  const travel=stroke(doc,rig,body,shaft)
  const tube=journal(body,down), rod=journal(shaft,up)
  const R=tube.radius, r=rod.radius, end=tube.end
  const sleeve=r*1.042, lip=sleeve*1.048
  const free=travel.min-end
  if(lip>.91*R || free<5*r || travel.max>end+rod.end-.25*r)
    throw Error('Check telescope dimensions on '+body.name)
  function lathe(profile,n=24,phase=0) { w.turn(profile,n,0,0,phase) }

  // Split seal, hexagonal lock ring and dirt wiper. All move with the barrel.
  w.mount(body.name,body.pin.toArray(),down.toArray(),radial.toArray())
  const shoulder=Math.min(tube.stop,end-1.2*R)
  lathe([[.95*R,shoulder-R,'edge'],[1.076*R,shoulder-.91*R,'steel'],
    [1.076*R,shoulder-.68*R,'oxide'],[1.02*R,shoulder-.6*R,'rubber'],
    [1.02*R,shoulder-.48*R,'brass'],[1.055*R,shoulder-.43*R,'brass'],
    [1.055*R,shoulder+.1*R,'oxide'],[.95*R,shoulder+.1*R,'oxide']])
  lathe([[1.05*R,shoulder,'edge'],[1.235*R,shoulder+.13*R,'steel'],
    [1.235*R,end-.36*R,'edge'],[1.12*R,end-.24*R,'oxide'],
    [.91*R,end-.24*R,'oxide'],[.91*R,shoulder,'oxide']],10,.16)
  lathe([[.98*R,end-.29*R,'oxide'],[1.036*R,end-.2*R,'titanium'],
    [1.036*R,end+.07*R,'edge'],[.97*R,end+.15*R,'rubber'],
    [.87*R,end+.15*R,'rubber'],[lip,end+.25*R,'rubber'],
    [lip,end-.29*R,'oxide']])

  // Pressure port and cap-end clamp stay clear of the moving pin seat.
  if(tune.port!==false) {
    const seat=Math.max(tube.start+R,tube.end*(tune.port ?? .26))
    const band=seat+.64*R
    if(band+R>shoulder-R) throw Error('No room for hydraulic collar '+body.name)
    lathe([[.96*R,band,'edge'],[1.095*R,band+.1*R,'steel'],
      [1.095*R,band+.4*R,'oxide'],[1.03*R,band+.47*R,'rubber'],
      [1.03*R,band+.62*R,'brass'],[1.08*R,band+.66*R,'brass'],
      [1.08*R,band+.77*R,'oxide'],[.96*R,band+.85*R,'oxide']])
    w.mount(body.name,along(body.pin,down,seat).toArray(),radial.toArray(),down.toArray())
    lathe([[.52*R,.76*R,'oxide'],[.52*R,1.14*R,'edge'],[.44*R,1.22*R,'brass'],
      [.44*R,1.3*R,'dark'],[0,1.3*R,'dark'],[0,.76*R,'oxide']],16)
    w.screw(0,0,1.31*R,.39*R,.21)
  }

  // The chrome jacket slides inside the wiper, sharing the rod's single
  // weight. Retain part of the original shaft inside the barrel at full reach.
  w.mount(shaft.name,shaft.pin.toArray(),up.toArray(),radial.toArray())
  const collar=Math.max(rod.start+.16*r,(tune.lower ?? 4.2)*r)
  if(collar+(tune.bareRod ? 0 : 2*r)>=free-.25*R) throw Error('Rod-end gland encroaches on piston')
  const tip=rod.end-Math.min(.74*r,(rod.end+end-travel.max)*.4)
  lathe([[sleeve,collar-.06*r,'chrome'],[sleeve,tip,'steel'],
    [.97*r,tip,'steel'],[.97*r,collar-.06*r,'oxide']])
  if(!tune.bareRod) {
    lathe([[1.28*r,collar,'edge'],[1.46*r,collar+.16*r,'titanium'],
      [1.46*r,collar+.62*r,'edge'],[1.28*r,collar+.76*r,'oxide'],
      [.97*r,collar+.76*r,'oxide'],[.97*r,collar,'dark']],10,.1)
    lathe([[1.27*r,collar+.71*r,'rubber'],[1.27*r,collar+.96*r,'steel'],
      [1.31*r,collar+1.02*r,'steel'],[1.31*r,collar+1.37*r,'edge'],
      [1.2*r,collar+1.47*r,'oxide'],[r,collar+1.47*r,'oxide'],[r,collar+.71*r,'oxide']])
  }
  for(const part of [body,shaft]) retain(w,rig.groups.get(part.parent),part.pin,out,R)
}

// Ragnarok has a slightly domed oval recess. The surveyed semi-axes are
// 46.12 and 33.39, and the right cover mirrors the left about the midline.
function ragnarokCover(w, side) {
  const sign=side==='L'?1:-1
  const normal=[.95*sign,.31,.036], major=[.1761*sign,-.6278,.7582]
  const across=vec(normal).cross(vec(major))
  w.mount('Thigh.'+side,[182.203*sign,-106.1,-35.386],normal,across.toArray())
  for(let j=0;j<8;j++) {
    const a=(j+.5)*Math.PI/4
    w.screw(37.4*Math.cos(a),26.3*Math.sin(a),.2,3.48,a+.19*j)
  }
  w.turn([[16.2,-.8,'oxide'],[16.2,.65,'steel'],[15.4,1.36,'titanium'],
          [13.4,1.36,'oxide'],[12.8,.83,'rubber'],[11.6,.83,'brass'],
          [11.6,1.48,'brass'],[10.85,1.91,'dark'],[0,1.91,'dark'],[0,-.8,'dark']],32)
  w.turn([[9.85,1.67,'steel'],[9.85,3.22,'edge'],[9.03,4.04,'titanium'],
          [4.95,4.04,'edge'],[4.33,3.5,'oxide'],[4.33,2.56,'dark'],
          [0,2.56,'dark'],[0,1.67,'dark']],6,0,0,.12)
}

// The silver knee bezel on Prometheus surrounds a 19.6-unit clear seat.
// It belongs to the shin shell, not the otherwise coincident thigh pivot.
// Keep the white letters, enamel trim and lower-leg insignia uncovered.
function prometheusCovers(w,side) {
  const sign=side==='L'?1:-1
  w.mount('Shin.'+side,[198.76*sign,-152.8,54.22],[.990*sign,.136,-.022])
  w.turn([[19.25,-.65,'oxide'],[19.25,1.2,'edge'],[18.63,1.86,'rubber'],
          [17.67,1.86,'oxide'],[17.31,1.41,'steel'],[16.98,1.41,'steel'],
          [16.42,2.12,'titanium'],[10.25,2.12,'edge'],[9.62,2.72,'oxide'],
          [8.4,2.72,'rubber'],[7.83,2.1,'oxide'],[0,2.1,'oxide'],[0,-.65,'dark']],32)
  w.boltCircle(6,13.33,2.12,2.03,.16)
  w.turn([[7.3,1.78,'steel'],[7.3,4.03,'edge'],[6.56,4.8,'titanium'],
          [3.6,4.8,'edge'],[3.04,4.3,'oxide'],[3.04,2.61,'dark'],
          [0,2.61,'dark'],[0,1.78,'dark']],6,0,0,.31)

  // Slim recessed pull on the flat rectangular thigh panel. A thin gasket
  // follows the existing bevel and keeps the brass-coloured latch visible.
  w.mount('Thigh.'+side,[159*sign,-6,-27],[.947*sign,.26,-.19],[0,.866,-.50])
  w.plate(0,6,1.98,36,62,3.2,4.8,'rubber','oxide',.52)
  w.plate(0,6,2.7,34.6,60.6,1.24,4.36,'armor','steel',.48)
  for(const x of [-12.7,12.7]) for(const y of [-18.6,30.6]) w.screw(x,y,2.7,2.44,x*.03+y*.025)
  w.plate(0,6,3.22,20,11,.85,2.3,'oxide','steel',.29)
  w.plate(0,6,3.43,18.6,9.6,.46,1.83,'dark','dark',.17)
  for(const x of [-6.72,6.72]) w.plate(x,6,5.53,2.65,6.1,2.27,.63,'steel','edge',.24)
  w.plate(0,6,5.8,14.6,2.76,1.58,.54,'steel','titanium',.22)
  w.plate(0,3.25,3.81,4.6,1.28,.53,.4,'brass','brass',.12)
}

// Atlas has a deep annular groove between the small pivot face and
// the gold housing. A split retainer sits below the lip of that housing.
function atlasCovers(w,side) {
  const s=side==='L'?1:-1
  w.mount('Shin.'+side,[226.45*s,-126,33],[.989*s,.149,0])
  w.turn([[26.55,-4.78,'oxide'],[26.55,-.22,'edge'],[25.95,.31,'steel'],
          [23.34,.31,'titanium'],[22.75,-.29,'oxide'],[22.75,-4.78,'oxide']],
         26,0,0,Math.PI+.055,Math.PI-.11)
  w.turn([[14.62,-.43,'oxide'],[14.62,.88,'edge'],[14.16,1.63,'steel'],
          [10.12,1.63,'oxide'],[9.84,1.05,'brass'],[9.61,1.05,'brass'],
          [9.61,1.85,'oxide'],[0,1.85,'oxide'],[0,-.43,'dark']],36)
  w.boltCircle(8,12.1,1.59,1.64,Math.PI/8)
  w.turn([[8.62,1.6,'titanium'],[8.62,3.68,'edge'],[7.75,4.52,'steel'],
          [3.84,4.52,'edge'],[3.32,3.93,'oxide'],[3.32,2.32,'dark'],
          [0,2.32,'dark'],[0,1.6,'dark']],6,0,0,.13)

  // Keep the four coloured cooling vanes on the inclined lower shin.
  // Attach guards at the surveyed ends and a pair of thin internal stays.
  w.mount('Shin.'+side,[225*s,-268,35],[.81*s,.15,.56],[-.29*s,.94,-.18])
  for(const x of [-24.6,16.8]) {
    w.plate(x*s,-3.6,5.78,4.75,44.6,9,1.78,'oxide','steel',.5)
    for(const y of [-21,14]) w.screw(x*s,y,5.78,1.81,.11*y)
  }
  for(const x of [-11.8,4.6]) w.plate(x*s,-3.6,3.92,1.6,39.8,7.8,.52,'oxide','titanium',.22)
}

// The bright face of the knee axle rides on the thigh. Keep its outer
// silver lip and recess the grease fitting between three paired keepers.
function timberWolfCovers(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[243.2*s,-128.45,-115.2],[s,.012,.002])
  w.turn([[17.8,-.7,'oxide'],[17.8,.92,'edge'],[17.12,1.64,'steel'],
          [16.58,1.64,'rubber'],[16.16,1.24,'oxide'],[8.2,1.24,'brass'],
          [7.71,1.82,'brass'],[7.08,1.82,'dark'],[6.5,1.2,'dark'],
          [0,1.2,'dark'],[0,-.7,'oxide']],36)
  for(let j=0;j<3;j++) {
    const a=Math.PI*(2*j/3+.5)
    w.turn([[15.56,1,'steel'],[15.56,2.22,'edge'],[15.1,2.68,'titanium'],
            [9.5,2.68,'edge'],[9.04,2.22,'oxide'],[9.04,1,'oxide']],12,0,0,a-.9,1.8)
    for(const t of [a-.55,a+.55]) w.screw(12.24*Math.cos(t),12.24*Math.sin(t),2.68,2.24,t)
  }
  w.screw(0,0,1.2,5.81,.28)

  // The flat back of each shin tapers above the cylinder. Offset the
  // louvres outboard so the central strip stays clear for the moving rod.
  w.mount('Shin.'+side,[243*s,-250,-87],[0,-.3,-.954])
  w.plate(0,0,1.76,39,50,3.1,4.5,'armor','steel',.6)
  w.plate(0,0,2.22,30,40,.88,3.5,'oxide','edge',.34)
  w.plate(0,0,2.46,28.6,38.6,.52,3,'dark','dark',.18)
  for(const x of [-14.1,14.1]) for(const y of [-21,21]) w.screw(x,y,1.76,2.06,y*.04)
  for(let j=-2;j<=2;j++) w.plate(0,7*j,5.14,26.6,3.8,3.15,1.24,'steel','titanium',.68)
}

// Three transverse traction bars follow the slope of the central toe.
// Leave the raised checkerboard panels on knee and shin uninterrupted.
function madCatToe(w,side) {
  const s=side==='L'?1:-1
  w.mount('Foot.'+side,[194*s,-445.9,143.4],[0,.9,.436],[0,.436,-.9])
  w.plate(0,0,1.54,36,30,3.6,4.2,'oxide','steel',.56)
  for(const y of [-9,0,9]) {
    w.plate(0,y,4.7,33,6.95,3.5,1.94,'steel','titanium',.73)
    w.plate(0,y,5.31,19,4.2,1.2,1.15,'rubber','armor',.46)
    for(const x of [-12.82,12.82]) w.screw(x,y,4.7,2.09,y*.04)
  }
}

// The lower ram clevis crosses the silver shin boss. Leave an open
// sector around the pin, and keep the painted green and orange rims.
function summonerKeeper(w,side) {
  const s=side==='L'?1:-1
  w.mount('Shin.'+side,[248.6*s,-327,-49.5],[s,.021,-.012])
  const pin=Math.atan2(11,18.5*s)
  for(let j=0;j<3;j++) {
    const a=pin+Math.PI+(j-1)*1.52
    w.turn([[29.6,-3.2,'oxide'],[29.6,1.21,'edge'],[28.8,2.01,'steel'],
            [22.4,2.01,'titanium'],[21.6,1.21,'rubber'],[21.6,-3.2,'oxide']],
           14,0,0,a-.7,1.4)
    for(const t of [a-.43,a+.43]) w.screw(25.6*Math.cos(t),25.6*Math.sin(t),2.01,2.91,t)
  }
  w.turn([[8.3,-1,'oxide'],[8.3,1.76,'edge'],[7.77,2.38,'brass'],[6.89,2.38,'oxide'],
          [6.36,1.87,'dark'],[0,1.87,'dark'],[0,-1,'oxide']],24)
  w.screw(0,0,1.87,5.46,.15)
}

// Thor's toe side plates curve towards the nose. Each fastener is
// seated at its measured depth, leaving the enamel between them exposed.
function thorFoot(w,side) {
  const s=side==='L'?1:-1
  for(const [x,y,z] of [[261.77,-432,45],[257.1,-432,85],[254.12,-446,125],
                        [253.42,-461,139],[259.01,-474,100],[263.38,-474,65]]) {
    w.mount('Foot.'+side,[x*s,y,z],[.99*s,y<-460?.053:.099,.119])
    w.turn([[4.46,-.74,'oxide'],[4.46,.54,'edge'],[3.96,1.05,'steel'],
            [0,1.05,'oxide'],[0,-.74,'oxide']],16)
    w.screw(0,0,1.05,3.01,.03*z)
  }
  // Slim hinge on the heel end of the removable blue plate.
  w.mount('Foot.'+side,[264.81*s,-446,32],[.988*s,.101,.121])
  w.plate(0,0,1.78,11,27,2.8,2.1,'oxide','steel',.48)
  for(const y of [-9,9]) w.screw(0,y,1.78,2.57,.08*y)
  for(const y of [-3,3]) w.plate(0,y,4.48,10,5.52,3.1,1.32,'steel','titanium',.65)
}

// Bowman's white bearing face is split at the knee. Keep each brake
// shoe on its own half with room for the shin to rotate under the thigh.
function bowmanKnee(w,side) {
  const s=side==='L'?1:-1
  for(const [part,a] of [['Thigh',Math.PI/2],['Shin',-Math.PI/2]]) {
    w.mount(part+'.'+side,[255.5*s,-169,-174],[s,0,0])
    w.turn([[29.5,-3.25,'oxide'],[29.5,.73,'edge'],[28.72,1.58,'steel'],
            [19.1,1.58,'edge'],[18.36,.85,'oxide'],[18.36,-3.25,'rubber']],
           18,0,0,a-.88,1.76)
    w.turn([[17.2,-1.68,'oxide'],[17.2,.94,'brass'],[16.66,1.49,'brass'],
            [14.94,1.49,'steel'],[14.43,.94,'oxide'],[14.43,-1.68,'oxide']],
           16,0,0,a-.79,1.58)
    for(const t of [a-.6,a,a+.6]) w.screw(23.84*Math.cos(t),23.84*Math.sin(t),1.58,3.64,t)
  }
}

// Catapult's hip has a flat black centre inside the red painted rim.
// Fit a bearing flange and a six-slot castle nut on that 30-unit seat.
function catapultHip(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[250*s,19,-50],[s,0,0])
  w.turn([[28.7,-.54,'oxide'],[28.7,.92,'edge'],[27.92,1.82,'armor'],
          [19.4,1.82,'steel'],[18.7,2.52,'titanium'],[17.2,2.52,'oxide'],
          [16.5,1.82,'rubber'],[15,1.82,'rubber'],[15,-.54,'oxide']],40)
  w.boltCircle(8,23.47,1.82,3.29,Math.PI/8)
  w.turn([[15.64,-.58,'steel'],[15.64,3.45,'edge'],[14.95,4.12,'steel'],
          [8.91,4.12,'brass'],[8.38,4.65,'oxide'],[0,4.65,'dark'],[0,-.58,'oxide']],24)
  for(let j=0;j<6;j++) {
    w.turn([[14.53,3.85,'steel'],[14.53,6.09,'edge'],[13.94,6.72,'titanium'],
            [10.38,6.72,'edge'],[9.76,6.08,'oxide'],[9.76,3.85,'oxide']],
           5,0,0,j*Math.PI/3+.16,Math.PI/3-.32)
  }
  w.screw(0,0,4.65,6.84,.17)
}

// Mad Dog's slotted centre plug sits five units below the steel bezel.
// Keep that plug visible through the open bore of a thin lock ring.
function madDogHub(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[214*s,82,-57],[s,0,0])
  w.turn([[13.38,-.65,'oxide'],[13.38,2.59,'steel'],[12.86,3.14,'brass'],
          [11.76,3.14,'edge'],[11.31,2.6,'oxide'],[11.31,-.65,'rubber']],32)
  for(let j=0;j<6;j++) {
    const a=(j+.5)*Math.PI/3
    w.turn([[26.84,3.52,'oxide'],[26.84,5.38,'edge'],[26.25,5.94,'steel'],
            [20.63,5.94,'titanium'],[20.12,5.38,'rubber'],[20.12,3.52,'rubber']],
           8,0,0,a-.35,.7)
    w.screw(23.5*Math.cos(a),23.5*Math.sin(a),5.94,2.55,a*.7)
  }
}

// The Vulture knee dome is split between two moving owners. Anchor
// the dust shield on the top arc only and float its lip over the shin.
function vultureShield(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[306.4*s,-123,-235],[s,0,0])
  w.turn([[17,-3.6,'oxide'],[17,1.45,'steel'],[7,1.45,'oxide'],
          [7,-3.6,'oxide']],14,0,0,Math.PI/2-.73,1.46)
  w.turn([[20.63,-1.83,'steel'],[20.63,.1,'edge'],[19.61,1.04,'armor'],
          [11.8,2.92,'titanium'],[10.52,3.57,'steel'],[9.46,3.57,'brass'],
          [8.94,3.1,'oxide'],[0,3.1,'oxide'],[0,.69,'oxide'],[13.8,.69,'oxide'],
          [19.43,-1.83,'rubber']],32)
  w.boltCircle(6,15.88,1.94,2.64,Math.PI/6)
  w.screw(0,0,3.1,7.36,.26)
}

// The middle shin bearing has a slightly convex face. Its small
// recessed grease plug and five-bolt flange follow the shin alone.
function belialBearing(w,side) {
  const s=side==='L'?1:-1
  w.mount('Shin.'+side,[395*s,-204,-81],[s,.03,.07])
  w.turn([[14.3,-4.62,'oxide'],[14.3,.95,'edge'],[13.6,1.68,'steel'],
          [8.6,1.68,'brass'],[8.09,2.18,'oxide'],[0,2.18,'dark'],[0,-4.62,'oxide']],32)
  w.boltCircle(5,11.28,1.68,1.96,.31)
  w.screw(0,0,2.18,6.2,.16)
}

// Uziel's knee pivots sit in deep, irregular recesses. Centre the
// stepped pin retainers on the rig axes and keep clear of the pale rims.
function uzielPin(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[308.9*s,-84,-115],[s,0,0])
  w.turn([[13.82,-9.5,'oxide'],[13.82,.69,'edge'],[13.16,1.32,'steel'],
          [8.36,1.32,'oxide'],[7.99,.92,'rubber'],[7.27,.92,'brass'],
          [6.91,1.56,'oxide'],[0,1.56,'dark'],[0,-9.5,'dark']],28)
  w.boltCircle(4,10.72,1.32,2.13,Math.PI/4)
  w.turn([[6.39,1.36,'titanium'],[6.39,3.77,'edge'],[5.71,4.35,'steel'],
          [3.33,4.35,'edge'],[2.87,3.87,'oxide'],[2.87,2.29,'dark'],
          [0,2.29,'dark'],[0,1.36,'dark']],6,0,0,.32)
}

// Puma's round silver inspection plates sit at slightly different
// depths. Match the six perimeter screws and leave the cap exposed.
function pumaKnee(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[s>0?248.01:-247.62,-115.6,-132.9],[s,.01,.003])
  w.turn([[23.66,-2.3,'oxide'],[23.66,-.15,'edge'],[23.14,.43,'titanium'],
          [17.23,.43,'steel'],[16.55,-.15,'oxide'],[16.55,-2.3,'oxide']],36)
  w.boltCircle(6,20.16,.43,2.32,Math.PI/2)
  w.turn([[8.54,-.45,'oxide'],[8.54,1.1,'edge'],[7.85,1.79,'brass'],
          [6.82,1.79,'steel'],[6.36,1.24,'dark'],[0,1.24,'dark'],[0,-.45,'dark']],24)
  w.plate(0,0,2.86,10.54,2.98,1.87,.92,'steel','titanium',.42)
}

// Cougar's silver ankle bosses project from the red foot plates. Seat
// matching lock washers at the surveyed heights, clear of the shin.
function cougarAnkle(w,side) {
  const s=side==='L'?1:-1
  w.mount('Foot.'+side,[s>0?246.4:-245.9,-324,5.2],[s,.033,0])
  w.turn([[24.65,-1.46,'oxide'],[24.65,1.32,'edge'],[23.9,2.09,'steel'],
          [19.38,2.09,'titanium'],[18.88,2.7,'oxide'],[18.88,3.65,'steel'],
          [17.96,4.28,'rubber'],[16.97,4.28,'rubber'],[16.97,-1.46,'oxide']],36)
  w.boltCircle(8,21.66,2.09,2.05,Math.PI/8)
  w.turn([[8.9,8.38,'oxide'],[8.9,12.64,'edge'],[8.27,13.27,'titanium'],
          [0,13.27,'oxide'],[0,8.38,'oxide']],24)
  w.screw(0,0,13.27,6.96,.09)
}

// The annular channel on Hackman's knee is off centre relative to
// the rig. Fit a split spring clip below the raised central bushing.
function hackmanClip(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[s>0?257.54:-257.18,-10.35,-193.74],[s,s>0?.01:.02,.003])
  w.turn([[24.16,-10.3,'oxide'],[24.16,.64,'edge'],[23.57,1.23,'steel'],
          [20.16,1.23,'brass'],[19.63,.7,'oxide'],[19.63,-10.3,'rubber']],
         42,0,0,Math.PI/2+.16,2*Math.PI-.32)
  for(const x of [-6.38,6.38]) w.screw(x,20.94,1.23,1.61,x*.04)
  for(let j=0;j<8;j++) {
    const a=(j+.5)*Math.PI/4
    w.turn([[3.31,-1.45,'oxide'],[3.31,1.06,'edge'],[3,1.38,'steel'],
            [0,1.38,'oxide'],[0,-1.45,'oxide']],16,30.5*Math.cos(a),30.5*Math.sin(a))
    w.screw(30.5*Math.cos(a),30.5*Math.sin(a),1.38,2.47,a+.16*j)
  }
}

// The bare beam between Owens' pivots slopes 23.5 degrees. Use its
// shallow inset to carry a ribbed inspection cover with two end clamps.
function owensCover(w,side) {
  const s=side==='L'?1:-1
  w.mount('Thigh.'+side,[246*s,20,-108],[s,.024,.002],[0,.917,-.398])
  w.plate(0,0,1.47,80,28,3.01,4.85,'oxide','steel',.6)
  w.plate(0,0,2.08,76,25.4,1.05,4.4,'armor','titanium',.39)
  w.plate(0,0,2.36,60,19.7,.76,3.18,'dark','oxide',.24)
  for(const y of [-6,0,6]) {
    w.plate(0,y,4.94,y?52:56,3.41,2.82,1.16,'steel','titanium',.61)
  }
  for(const x of [-33.69,33.69]) {
    w.plate(x,0,3.64,7.63,24.4,1.89,2.18,'steel','edge',.53)
    for(const y of [-7.68,7.68]) w.screw(x,y,3.64,2.78,x*.023+y*.09)
    w.plate(x,0,4.24,4.9,2.66,.85,.81,'brass','brass',.28)
  }
}

// Uller is asymmetric. The painted knee bezels are offset from the
// animation pivots, and the two exposed arm pins have different heights.
function ullerJoints(w,side) {
  const left=side==='L', s=left?1:-1
  w.mount('Thigh.'+side,left?[230.36,-153.64,-194.79]:[-212.27,-153.83,-194.76],[s,0,0])
  w.turn([[20.61,-4.96,'oxide'],[20.61,.17,'edge'],[20.09,.64,'steel'],
          [17.23,.64,'brass'],[16.62,.13,'rubber'],[16.62,-4.96,'oxide']],36)
  w.boltCircle(8,25.07,.09,2.11,Math.PI/8)
  w.turn([[7.51,-2.38,'oxide'],[7.51,.92,'edge'],[6.91,1.52,'titanium'],
          [0,1.52,'dark'],[0,-2.38,'oxide']],24)
  w.screw(0,0,1.52,5.58,.16)

  // The Link casting already contains the sleeve. Keep its existing
  // bore intact and fit the moving Rod's outboard cross-pin instead.
  w.mount('Rod.'+side,left?[360.7,121.36,-70]:[-340.7,106.36,-81],[s,0,0])
  w.turn([[6.44,-.72,'oxide'],[6.44,.74,'steel'],[5.91,1.26,'brass'],
          [5.09,1.26,'oxide'],[4.77,.97,'dark'],[0,.97,'dark'],[0,-.72,'oxide']],24)
  w.screw(0,0,.97,4.28,.27)
}

export function hydraulics(doc, blocks, tuning={}) {
  const rig=survey(doc,blocks), w=workshop()
  const timberWolf=doc.meshes[0].name?.startsWith('Timber Wolf-')
  // Timber Wolf's thigh shroud encloses the upper half of the barrel.
  const madCat=doc.meshes[0].name?.startsWith('Mad Cat-')
  // Mad Cat's armor crosses the first 58 units of piston travel.
  const madDog=doc.meshes[0].name?.startsWith('Mad Dog-')
  // Mad Dog's pin spacing falls to 120.42 on compression.
  const vulture=doc.meshes[0].name?.startsWith('Vulture-')
  const belial=doc.meshes[0].name?.startsWith('Belial-')
  const uziel=doc.meshes[0].name?.startsWith('Uziel-')
  // The upper Puma barrel sits inside the thigh throughout startup.
  const puma=doc.meshes[0].name?.startsWith('Puma-')
  const cougar=doc.meshes[0].name?.startsWith('Cougar-')
  const hackman=doc.meshes[0].name?.startsWith('Hackman-')
  const owens=doc.meshes[0].name?.startsWith('Owens-')
  const uller=doc.meshes[0].name?.startsWith('Uller-')
  const defaults=timberWolf ? {port:.635} : madCat ? {bareRod:true,lower:8.73}
    : madDog ? {lower:3.3,port:.41} : vulture ? {lower:3.7,bareRod:true}
    : belial ? {lower:6.8,bareRod:true} : uziel ? {lower:6.9,bareRod:true}
    : (puma || cougar) ? {lower:4.5,bareRod:true,port:false}
    : (hackman || owens) ? {lower:4.3,bareRod:true,port:.39}
    : uller ? {port:.52} : {}
  for(const side of ['L','R']) {
    if(!rig.groups.has('Cylinder.'+side) || !rig.groups.has('Piston.'+side))
      throw Error('No independent cylinder and piston for '+side)
    mechanism(w,doc,rig,side,{...defaults,...tuning[side]})
    if(belial) {
      mechanism(w,doc,rig,side,{lower:8.4,bareRod:true},'Ankle')
      belialBearing(w,side)
    }
    if(uziel) {
      mechanism(w,doc,rig,side,{lower:6.3,bareRod:true},'Ankle')
      uzielPin(w,side)
    }
    if(uller) ullerJoints(w,side)
    if(owens) owensCover(w,side)
    if(hackman) hackmanClip(w,side)
    if(puma) pumaKnee(w,side)
    if(cougar) cougarAnkle(w,side)
    if(timberWolf) timberWolfCovers(w,side)
    if(madCat) madCatToe(w,side)
    if(madDog) madDogHub(w,side)
    if(vulture) vultureShield(w,side)
    if(doc.meshes[0].name?.startsWith('Catapult-')) catapultHip(w,side)
    if(doc.meshes[0].name?.startsWith('Bowman-')) bowmanKnee(w,side)
    if(doc.meshes[0].name?.startsWith('Thor-')) thorFoot(w,side)
    if(doc.meshes[0].name?.startsWith('Summoner-')) summonerKeeper(w,side)
    if(doc.meshes[0].name?.startsWith('Ragnarok-')) ragnarokCover(w,side)
    if(doc.meshes[0].name?.startsWith('Prometheus-')) prometheusCovers(w,side)
    if(doc.meshes[0].name?.startsWith('Atlas-')) atlasCovers(w,side)
  }
  return w.parts()
}
