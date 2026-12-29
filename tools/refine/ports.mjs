import { Matrix4, Vector3 } from 'three'

// Extract the bore axes directly from the same inverse bind stream as the rig.
// Only apply the profile to a measured opening, never infer a weapon assignment.
export function ports(w,doc,blocks,specs) {
  const skin=doc.skins[0], names=skin.joints.map(i=>doc.nodes[i].name)
  const acc=doc.accessors[skin.inverseBindMatrices]
  const data=blocks[acc.bufferView]
  const stride=doc.bufferViews[acc.bufferView].byteStride ?? 64
  for (const [key,dimensions] of Object.entries(specs)) {
    for(const side of (/\.[LR]$/.test(key)?['']:['.L','.R'])) {
      const bone=key+side, joint=names.indexOf('Socket.'+bone)
      if (joint<0 || !names.includes(bone))throw Error('Unmeasured socket '+bone)
      const base=(acc.byteOffset??0)+joint*stride
      const m=new Matrix4().fromArray(Array.from({length:16},(_,i)=>data.readFloatLE(base+i*4))).invert()
      const origin=new Vector3().setFromMatrixPosition(m).multiplyScalar(1000)
      const axis=new Vector3().setFromMatrixColumn(m,2)
      w.mount(bone,origin.toArray(),axis.toArray())
      band(w,...dimensions)
    }
  }
}

export function band(w,inside,outside,studs=6,sides=32) {
  const width=outside-inside
  const relief=Math.min(width*.2,1.2)
  const profile=[
    [1,-3.4,'oxide'],[1,.08,'edge'],[.93,.62,'steel'],[.77,.62,'oxide'],
    [.74,.25,'rubber'],[.68,.25,'steel'],[.65,.61,'steel'],[.22,.61,'edge'],
    [.15,1.02,'titanium'],[.061,1.02,'edge'],[0,.57,'oxide'],[0,-3.4,'oxide']
  ].map(([r,z,finish])=>[inside+r*width,z*relief,finish])
  w.turn(profile,sides)
  if(studs>0) w.boltCircle(studs,inside+.452*width,.61*relief,Math.min(.158*width,2.1),Math.PI/studs)
}

// Fit only open tubes with a socket in the source rig. A capped cell may
// occupy the missing position in an otherwise regular grid.
export function banks(w,doc,blocks,count,profile) {
  const skin=doc.skins[0], acc=doc.accessors[skin.inverseBindMatrices]
  const data=blocks[acc.bufferView],stride=doc.bufferViews[acc.bufferView].byteStride??64
  let built=0
  for (const [index,id] of skin.joints.entries()) {
    const name=doc.nodes[id].name
    if (!/^Socket\.Bank/.test(name)) continue
    const parent=doc.nodes.find(n=>n.children?.includes(id)).name
    const base=(acc.byteOffset??0)+stride*index
    const m=new Matrix4().fromArray(Array.from({length:16},(_,i)=>data.readFloatLE(base+i*4))).invert()
    const pos=new Vector3().setFromMatrixPosition(m).multiplyScalar(1000)
    const axis=new Vector3().setFromMatrixColumn(m,2).normalize()
    const [r,d,offset=0]=typeof profile==='function'?profile(name,pos):profile
    w.mount(parent,pos.addScaledVector(axis,offset).toArray(),axis.toArray())
    w.turn([[r+d,-4.8,'oxide'],[r+d,.2,'steel'],[r+.87*d,.78,'titanium'],
            [r+.61*d,.78,'oxide'],[r+.53*d,.3,'dark'],[r+.26*d,.3,'steel'],
            [r+.20*d,.86,'edge'],[r,.58,'oxide'],[r,-4.8,'oxide']],20)
    built++
  }
  if(built!==count) throw Error('Expected '+count+' bank tubes, found '+built)
}

// A sloped entry plane and horizontal guide tube. Read the exits from the
// rig so neither the bevel nor the recessed liner shifts the launch axis.
export function slopedBanks(w,doc,blocks,plate) {
  const skin=doc.skins[0], a=doc.accessors[skin.inverseBindMatrices]
  const data=blocks[a.bufferView], stride=doc.bufferViews[a.bufferView].byteStride??64
  const wide=plate==='Vulture'
  if (!wide && plate!=='Uziel') throw Error('No plate measurements for '+plate)
  let count=0
  for (const [j,id] of skin.joints.entries()) {
    const label=doc.nodes[id].name
    if(!label.startsWith('Socket.Bank')) continue
    const bone=doc.nodes.find(n=>n.children?.includes(id)).name
    const start=(a.byteOffset||0)+j*stride
    const frame=new Matrix4().fromArray(Array.from({length:16},(_,i)=>data.readFloatLE(start+4*i))).invert()
    const origin=new Vector3().setFromMatrixPosition(frame).multiplyScalar(1000)
    if(Math.abs(frame.elements[10]-1)>1e-6) throw Error('Unexpected axis on '+label)
    const n=Number(label.match(/\d+$/)[0])-1
    const row=Math.floor(n/3)
    // The lower row of the large bank projects beyond the ramp. The
    // smaller cluster sits in a recess behind its socket plane.
    origin.z += wide ? [1.95,3.03,2.15,3.6][row] : [-2.55,-2.3,-2.3,-2.0,-2.35,-2.35,-2.45,-2.45][n]
    w.mount(bone,origin.toArray())
    const r=wide?9.52:6.19, outer=wide?12.17:8.66
    const length=wide?[55,61,68,77][row]:39.5
    w.turn([[outer,-8,'oxide'],[outer,.03,'oxide'],[outer-.37,.44,'armor'],
      [outer-.86,.44,'oxide'],[outer-1.03,.21,'steel'],[r+.66,.21,'steel'],
      [r+.45,.49,'titanium'],[r+.21,.49,'oxide'],[r,.19,'dark'],
      [r,-.91,'bore'],[r,-length,'bore'],[r+.69,-length,'bore'],[r+.69,-8,'oxide']],
      24,0,0,0,2*Math.PI,1,wide ? .457 : .258)
    count++
  }
  if (count!==(wide?24:8)) throw Error('Unexpected port count on '+plate)
}
