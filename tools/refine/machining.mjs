// Mechanical details in thousandths of a glTF unit. +Z is the part's outward normal.
import {Vector2, ShapeUtils, Vector3, Matrix4, Quaternion} from 'three'
const tau = Math.PI * 2
export function workshop() {
  const parts = new Map()
  let bone, frame, orientation
  function mount(name, origin, direction = [0,0,1], up = [0,1,0]) {
    bone = name
    const z = new Vector3(...direction).normalize()
    const x = new Vector3(...up).cross(z).normalize()
    const y = new Vector3().crossVectors(z,x)
    if (x.lengthSq() < 0.9) throw Error('Invalid mounting direction')
    frame = new Matrix4().makeBasis(x, y, z).setPosition(...origin)
    orientation = new Quaternion().setFromRotationMatrix(frame)
  }
  function vertex([x,y,z]) {
    return new Vector3(x,y,z).applyMatrix4(frame).multiplyScalar(.001).toArray()
  }
  function section(finish) {
    const key = bone + '/' + finish
    if (!parts.has(key)) parts.set(key,{bone,finish,vertices:[],faces:[],normals:[]})
    return parts.get(key)
  }
  function polygon(finish, points, directions) {
    const {vertices,faces,normals} = section(finish)
    const start = vertices.length
    const pts = points.map(vertex)
    if (!directions) {
      const p = new Vector3(...pts[0])
      const normal = new Vector3(...pts[1]).sub(p).cross(new Vector3(...pts[2]).sub(p)).normalize()
      for (const v of pts) normals.push(normal.toArray())
    } else {
      for (const n of directions) normals.push(new Vector3(...n).applyQuaternion(orientation).normalize().toArray())
    }
    vertices.push(...pts)
    for (let i = 2; i < pts.length; i++) faces.push([start,start+i-1,start+i])
  }
  // Optional shear cuts a sloping lip on a straight, axial tube. Apply
  // the inverse transpose to normals so the wall remains cylindrical.
  // A closed meridian profile. Each row defines radius, axial position and next finish.
  function turn(profile,sides,x=0,y=0,phase=0,arc=tau,aspect=1,slope=0) {
    const point = (r,z,a)=>[x+Math.cos(a)*r*aspect,y+Math.sin(a)*r,z-slope*Math.sin(a)*r]
    if (arc < tau) {
      // The start cap faces decreasing azimuth. End caps close segmented bearings.
      const cut = profile.map(([r,z])=>new Vector2(r,z))
      for(const tri of ShapeUtils.triangulateShape(cut,[])) {
        const cap = a=>tri.map(i=>point(...profile[i].slice(0,2),a))
        polygon('oxide',cap(phase))
        polygon('oxide',cap(phase+arc).reverse())
      }
    }
    for (let i=0;i<profile.length;i++) {
      const [r,z,finish]=profile[i], [s,h]=profile[(i+1)%profile.length]
      if (r===0 && s===0) continue
      const normal = a=>[Math.cos(a)*(h-z)/aspect,Math.sin(a)*(h-z)+slope*(r-s),r-s]
      for (let j=0;j<sides;j++) {
        const a=phase+j*arc/sides, b=phase+(j+1)*arc/sides
        const v=[point(r,z,a),point(r,z,b),point(s,h,b),point(s,h,a)]
        const n=[normal(a),normal(b),normal(b),normal(a)]
        if (!r || !s) {
          v.splice(r?3:0,1)
          n.splice(r?3:0,1)
        }
        polygon(finish,v,(sides>=12 || arc<tau)?n:null)
      }
    }
  }
  function screw(x,y,z,r,angle=0) {
    const fit = rows=>rows.map(([w,h,m])=>[r*w,z+h*r,m])
    turn(fit([[1,-.16,'oxide'],[1,.05,'oxide'],[.9,.12,'oxide'],[.67,.12,'dark'],[.67,-.16,'oxide']]),12,x,y,angle)
    turn(fit([[.78,.01,'titanium'],[.78,.18,'edge'],[.69,.27,'titanium'],[.42,.27,'edge'],[.33,.17,'oxide'],[.33,.04,'dark'],[0,.04,'dark'],[0,.01,'dark']]),6,x,y,angle)
  }
  function boltCircle(n,r,h,size,phase=0) {
    for(let j=0;j<n;j++) {
      const a=phase+j*tau/n
      screw(r*Math.cos(a),r*Math.sin(a),h,size,a+.26*j)
    }
  }
  // Corners cut at 45 degrees. The raised face has a narrow polished bevel.
  function plate(x,y,z,width,height,depth,r,finish,lip=finish,bevel=.35) {
    const course = (w,h,c,d) => [
      [w,-h+c],[w,h-c],[w-c,h],[-w+c,h],[-w,h-c],[-w,-h+c],[-w+c,-h],[w-c,-h]
    ].map(([a,b])=>[x+a,y+b,d])
    const w=width/2,h=height/2
    if (r+bevel*.42>=Math.min(w,h)||bevel>=Math.min(depth,r)) throw Error('Plate profile')
    const low=course(w,h,r,z-depth), high=course(w,h,r,z-bevel)
    const face=course(w-bevel,h-bevel,r-bevel*.58,z)
    for(let i=0;i<8;i++) {
      const j=(i+1)%8
      polygon(finish,[low[i],low[j],high[j],high[i]])
      polygon(lip,[high[i],high[j],face[j],face[i]])
    }
    polygon(finish,face)
    polygon(finish,low.reverse())
  }
  return {mount,turn,screw,boltCircle,plate,parts:()=>Array.from(parts.values())}
}
