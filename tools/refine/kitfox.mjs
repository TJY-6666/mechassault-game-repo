// KitFox-Walk has no skin. Dimensions are millimetres in each rigid node's
// local frame. Preserve its baked Travel track and all 16 original meshes.
import {BufferAttribute,BufferGeometry,Vector3} from 'three'
import {workshop} from './machining.mjs'
import {kitfoxLegs} from './kitfox-legs.mjs'

export function kitfox() {
  const w=workshop()
  const {mount,turn,plate,screw,boltCircle}=w
  // The short port pair has two different depths. The lower lip of the
  // casting stands proud of the flat plate by almost a tenth of a metre.
  mount('Forearm_L',[-5,-344,1575.6])
  turn([[145,-27,'oxide'],[145,3,'edge'],[141,7,'titanium'],
        [125,7,'oxide'],[123,3,'rubber'],[118,3,'steel'],[115,9,'edge'],
        [109,9,'oxide'],[106,5,'dark'],[106,-27,'oxide']],40)
  boltCircle(8,133,7,6.75,Math.PI/8)
  mount('Forearm_L',[-1,-724,1669.5])
  turn([[136,-31,'oxide'],[136,1,'steel'],[133,6,'edge'],[123,6,'oxide'],
        [120,2,'steel'],[115,2,'titanium'],[112,7,'oxide'],[110,-31,'oxide']],40)
  for(const x of [-133,133]) screw(x,207,-94,12)
  // The long muzzle is offset relative to the housing. End the retaining
  // band before the first row of side ports.
  mount('Forearm_R',[8.7,-727.3,2103])
  turn([[89,-17,'oxide'],[89,-4,'edge'],[84,2,'steel'],[78,2,'oxide'],
        [76,0,'rubber'],[73,0,'titanium'],[71,4,'edge'],[65,4,'steel'],
        [62,1,'oxide'],[62,-17,'oxide']],40)
  for (const s of [-1,1]) {
    const left=s===1
    mount(left?'UpperArm_L':'UpperArm_R',[(left?260.7:271.67)*s,0,0],[s,0,0])
    turn([[166,-21,'oxide'],[166,2,'edge'],[162,7,'steel'],[136,7,'titanium'],
          [130,2,'rubber'],[126,2,'oxide'],[126,-21,'oxide']],48)
    boltCircle(10,149,7,10.97,.12)
    // A small keeper following the angle of the black window surround.
    mount('Cabin',[s*287,1764,1956],[0,.859,1])
    plate(0,0,8,35,229,29,11,'rubber','steel',3)
    plate(0,0,14,25,214,10,8,'armor','titanium',2)
    for(const y of [-84,84]) screw(0,y,14,8)
  }
  // Low-profile maintenance hatch beneath the windscreen.
  mount('Cabin',[0,1230,2362],[0,.63,1])
  plate(0,0,5,362,129,33,21,'oxide','steel',4)
  plate(0,0,11,348,116,10,16,'armor','titanium',3)
  for(const x of [-148,148]) for(const y of [-36,36]) screw(x,y,11,11.2)
  plate(0,0,15,160,53,7,9,'dark','steel',3)
  for(const x of [-53,53]) plate(x,0,33,19,38,22,6,'steel','edge',2)
  plate(0,0,40,125,18,13,5,'titanium','edge',2)
  // Narrow vertical stays over the existing rear radiator fins.
  mount('Cabin',[0,1020,-1850],[0,0,-1])
  for(const x of [-225,-75,75,225]) {
    plate(x,0,5,17,440,57,6,'oxide','steel',2)
    for(const y of [-188,188]) screw(x,y,5,6.6)
  }
  kitfoxLegs(w)
  return w.parts()
}

// The Walk export had no normal map. Supply a portable tangent basis for
// the new map without reindexing the originals or splitting any vertices.
export function addTangents(doc,blocks) {
  function field(index,Type,width) {
    const a=doc.accessors[index], v=doc.bufferViews[a.bufferView]
    if (v.byteStride || a.sparse || a.byteOffset ||
        a.componentType!==(Type===Float32Array ? 5126 : 5125)) throw Error('Unexpected legacy vertex stream')
    const buf=blocks[a.bufferView]
    return new BufferAttribute(new Type(buf.buffer,buf.byteOffset,a.count*width),width)
  }
  for(const mesh of doc.meshes) for(const p of mesh.primitives) {
    if(p.material!==0) continue
    const a=p.attributes
    const g=new BufferGeometry()
    g.setAttribute('position',field(a.POSITION,Float32Array,3))
    g.setAttribute('normal',field(a.NORMAL,Float32Array,3))
    g.setAttribute('uv',field(a.TEXCOORD_0,Float32Array,2))
    g.setIndex(field(p.indices,Uint32Array,1))
    g.computeTangents()
    const t=g.getAttribute('tangent')
    // Use the least aligned axis for collapsed UVs at the edge of a chart.
    const n=new Vector3(), v=new Vector3()
    for(let i=0;i<t.count;i++) {
      v.fromBufferAttribute(t,i)
      n.fromBufferAttribute(g.getAttribute('normal'),i).normalize()
      v.addScaledVector(n,-v.dot(n))
      if(!(v.lengthSq()>1e-10)) {
        if(Math.abs(n.x)<.8) v.set(1,0,0)
        else v.set(0,1,0)
        v.cross(n)
      }
      v.normalize()
      t.setXYZW(i,v.x,v.y,v.z,t.getW(i)<0?-1:1)
    }
    const bufferView=doc.bufferViews.push({buffer:0,target:34962})-1
    blocks.push(Buffer.from(t.array.buffer))
    a.TANGENT=doc.accessors.push({bufferView,count:t.count,type:'VEC4',componentType:5126})-1
    g.dispose()
  }
}
