// Surveyed in the bind pose of Ymir-Motion-LOD0. Measurements below are
// thousandths of one glTF unit, not a claim about the full-size machine.
const tau = 2 * Math.PI
const cross = ([x,y,z], [u,v,w]) => [y*w-z*v, z*u-x*w, x*v-y*u]
const unit = v => v.map(k => k / Math.hypot(...v))
const shift = (p,v,t) => p.map((c,i) => c + t*v[i])

export function legDetails(doc) {
  const groups = new Map()
  const point = (f,x,y,z) => shift(shift(shift(f.o,f.u,x),f.v,y),f.w,z)
  function frame(bone,o,axis,radial) {
    if (!doc.nodes.some(n=>n.name===bone)) throw Error('Missing Ymir joint '+bone)
    const w=unit(axis), v=unit(cross(w,radial)), u=cross(v,w)
    return {bone,o,u,v,w}
  }

  // Closed section of a turned part. Each station gives radius, axial
  // distance and finish of the surface leading to the following station.
  // Arc normals are continuous. Flats and hard corners have split normals.
  function turn(f,count,profile,phase=0,aspect=1) {
    const {bone,u,v,w}=f
    for (let j=0;j<profile.length;j++) {
      const [r,z,finish]=profile[j], [s,h]=profile[(j+1)%profile.length]
      if (!r && !s) continue
      const key=bone+'/'+finish
      if (!groups.has(key)) groups.set(key,{bone,finish,vertices:[],faces:[],normals:[]})
      const {vertices,faces,normals}=groups.get(key)
      const smooth=count>=16
      const dz=h-z, slope=(r-s)*(smooth?1:Math.cos(Math.PI/count))
      function vertex(a,radius,depth,normalAngle) {
        const x=radius*Math.cos(a)*aspect, y=radius*Math.sin(a)
        vertices.push(point(f,x,y,depth).map(x=>x/1000))
        const radial=shift(u.map(x=>x*Math.cos(normalAngle)/aspect),v,Math.sin(normalAngle))
        normals.push(unit(shift(radial.map(x=>x*dz),w,slope)))
      }
      for (let i=0;i<count;i++) {
        const a=phase+tau*i/count, b=phase+tau*(i+1)/count, m=(a+b)/2
        const first=vertices.length
        vertex(a,r,z,smooth?a:m)
        vertex(b,r,z,smooth?b:m)
        vertex(b,s,h,smooth?b:m)
        vertex(a,s,h,smooth?a:m)
        if (r) faces.push([first,first+1,first+2])
        if (s) faces.push([first,first+2,first+3])
      }
    }
  }
  function socket(f,r,h,phase) {
    // Flanged socket cap with a real recessed hex and dark floor.
    turn(f,6,[
      [r,h-.22*r,'steel'],[r,h+.31*r,'edge'],[.88*r,h+.43*r,'titanium'],
      [.48*r,h+.43*r,'edge'],[.39*r,h+.34*r,'oxide'],[.39*r,h+.03*r,'dark'],
      [0,h+.03*r,'dark'],[0,h-.22*r,'dark']
    ],phase)
  }

  for (const side of ['.L','.R']) {
    const sign=side==='.L'?1:-1
    const top=[157*sign,-99,-112], base=[157*sign,-340,-130]
    const out=[sign,0,0]
    const barrel=frame('Cylinder'+side,top,[0,-241,-18],out)
    const rod=frame('Piston'+side,base,[0,241,18],out)

    // Keep this collar past the pin's swept bearing surface.
    turn(barrel,24,[
      [9.2,34.1,'edge'],[10.55,34.9,'steel'],[10.55,38.6,'oxide'],
      [10.09,39.2,'oxide'],[10.09,40.2,'brass'],[10.32,40.45,'brass'],
      [10.32,41.6,'oxide'],[9.2,42.2,'oxide']
    ])
    const port=frame(barrel.bone,point(barrel,0,0,28),out,barrel.w)
    turn(port,16,[
      [4.9,7.4,'oxide'],[4.9,10.7,'steel'],[4.35,11.3,'brass'],
      [4.35,12.1,'oxide'],[2.3,12.1,'oxide'],[2.3,7.4,'oxide']
    ])
    socket(port,3.69,11.95,.21)

    // Rod-end gland. The original barrel ends at 140.17 and the added
    // wiper clears the sliding chrome sleeve through the entire stroke.
    turn(barrel,24,[
      [9,119,'oxide'],[10.15,119.7,'steel'],[10.15,121.4,'edge'],
      [9.6,121.8,'oxide'],[9.6,123,'oxide'],[10.2,123.4,'steel'],
      [10.2,128.6,'oxide'],[8.9,130,'oxide']
    ])
    turn(barrel,12,[
      [10.1,127.4,'edge'],[11.72,128.65,'titanium'],[11.72,136.8,'edge'],
      [10.45,137.65,'oxide'],[9.4,137.65,'oxide'],[9.4,127.4,'oxide']
    ],Math.PI/12)
    turn(barrel,24,[
      [9.3,137.38,'oxide'],[9.75,137.7,'brass'],[9.75,138.8,'oxide'],
      [9.4,139.1,'steel'],[9.4,140.9,'edge'],[8.95,141.3,'rubber'],
      [8.31,141.3,'rubber'],[7.6,142.4,'rubber'],[6.96,142.4,'rubber'],
      [6.96,139.9,'oxide'],[8.2,137.38,'oxide']
    ])

    // Chromium surface travels with the piston. The boot and locknut
    // sit at the fixed end, safely below the shortest exposed length.
    turn(rod,24,[
      [6.68,12.6,'chrome'],[6.68,132,'steel'],[6.24,132,'steel'],[6.24,12.6,'oxide']
    ])
    turn(rod,12,[
      [8.4,14.4,'edge'],[9.3,15.5,'steel'],[9.3,17.85,'edge'],
      [8.4,18.9,'dark'],[6.1,18.9,'dark'],[6.1,14.4,'dark']
    ],Math.PI/12)
    turn(rod,24,[
      [8.4,18.65,'rubber'],[8.4,19.65,'oxide'],[8.08,20,'titanium'],
      [8.08,22.8,'edge'],[7.5,23.4,'oxide'],[6.5,23.4,'oxide'],[6.5,18.65,'oxide']
    ])
    // The source pins are merged into the parent leg meshes. Their
    // retaining screws rotate with those meshes, not with the ram.
    for (const [name,o] of [['Thigh',top],['Shin',base]]) {
      const pin=frame(name+side,o,out,[0,1,0])
      turn(pin,20,[
        [6.22,15.5,'steel'],[6.22,16.98,'edge'],[5.73,17.45,'oxide'],
        [4.04,17.45,'dark'],[4.04,15.5,'dark']
      ])
      socket(pin,4.91,17.37,.09)
    }

    // Existing recessed outer thigh cover. This ellipse is the best
    // fit to its rim in the oblique face plane, mirrored about X=0.
    const cover=frame('Thigh'+side,[176.92*sign,-107.73,-33.395],
      [.9485*sign,.300,.102],[.155*sign,-.7201,.6764])
    const aspect=48.226/33.9
    turn(cover,48,[
      [32.85,-.65,'oxide'],[32.85,.74,'steel'],[32.1,1.18,'steel'],
      [30.54,1.18,'oxide'],[30.15,.84,'oxide'],[30.15,-.65,'oxide']
    ],0,aspect)
    for (let i=0;i<8;i++) {
      const a=(i+.5)*tau/8
      const screw={...cover,o:point(cover,aspect*26*Math.cos(a),26*Math.sin(a),0)}
      turn(screw,12,[
        [3.6,-.6,'oxide'],[3.6,.72,'steel'],[3.15,1.03,'oxide'],
        [1.92,1.03,'dark'],[1.92,-.6,'dark']
      ])
      socket(screw,2.67,1.01,a+i*.29)
    }
    // Recessed bearing access plug with a bronze sealing washer.
    turn(cover,24,[
      [13.7,-.58,'oxide'],[13.7,.67,'edge'],[12.8,1.42,'steel'],
      [10.86,1.42,'oxide'],[10.25,.91,'brass'],[8.2,.91,'oxide'],[8.2,-.58,'oxide']
    ])
    socket(cover,9.77,.88,.24)
  }
  return [...groups.values()]
}
