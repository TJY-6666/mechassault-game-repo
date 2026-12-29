// Rebuild the close-up variant without modifying its source or downstream LODs.
import {readFileSync,writeFileSync,mkdirSync,renameSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {join} from 'node:path'
import {createHash} from 'node:crypto'
import {Vector3} from 'three'
import {workshop} from './machining.mjs'
import {knee} from './knee.mjs'
import {upperDetails} from './ymir.mjs'
import {prometheus} from './prometheus.mjs'
import {atlas} from './atlas.mjs'
import {wolf} from './wolf.mjs'
import {uller} from './uller.mjs'
import {owens} from './owens.mjs'
import {hackman} from './hackman.mjs'
import {cougar} from './cougar.mjs'
import {puma} from './puma.mjs'
import {uziel} from './uziel.mjs'
import {belial} from './belial.mjs'
import {vulture} from './vulture.mjs'
import {maddog} from './maddog.mjs'
import {catapult} from './catapult.mjs'
import {bowman} from './bowman.mjs'
import {thor} from './thor.mjs'
import {summoner} from './summoner.mjs'
import {madcat} from './madcat.mjs'
import {hydraulics} from './hydraulics.mjs'
import {legDetails} from './legs.mjs'

const finishes = {
  // Oiled guide tubes sit inside deep apertures, shielded from direct light.
  bore: [[.0019,.0026,.0034], 1,.71],
  oxide: [[.042,.052,.063], .63,.48],
  edge: [[.47,.49,.51], .9,.25],
  steel: [[.164,.181,.199], .88,.39],
  armor: [[.101,.121,.145], .62,.49],
  dark: [[.012,.015,.019], .32,.6],
  titanium: [[.28,.292,.308], .88,.32],
  chrome: [[.54,.57,.6], .94,.19],
  rubber: [[.013,.016,.018], .025,.71],
  brass: [[.386,.226,.092], .87,.36],
  glass: [[.257,.021,.015], .28,.133,[.028,.001,.0006]],
  ruby: [[.31,.007,.004], .32,.12,[.29,.003,.001]],
  signal: [[.65,.018,.006], .24,.11,[.95,.035,.005]],
  lens: [[.036,.011,.004], .51,.16,[.057,.013,.001]],
  amber: [[.23,.083,.007],.29,.15,[.086,.03,.001]],
  wine: [[.11,.015,.009], .35,.22,[.018,.003,.002]]
}
const recipes = {
  KitFox: async (doc,blocks)=>{
    const {addTangents,kitfox}=await import('./kitfox.mjs')
    addTangents(doc,blocks)
    return kitfox()
  },
  'Uller': (doc,blocks)=>[...uller(doc,blocks),...hydraulics(doc,blocks)],
  'Owens': (doc,blocks)=>[...owens(doc,blocks),...hydraulics(doc,blocks)],
  'Hackman': (doc,blocks)=>[...hackman(doc,blocks),...hydraulics(doc,blocks)],
  'Cougar': (doc,blocks)=>[...cougar(doc,blocks),...hydraulics(doc,blocks)],
  'Puma': (doc,blocks)=>[...puma(doc,blocks),...hydraulics(doc,blocks)],
  'Uziel': (doc,blocks)=>[...uziel(doc,blocks),...hydraulics(doc,blocks)],
  'Belial': (doc,blocks)=>[...belial(doc,blocks),...hydraulics(doc,blocks)],
  'Vulture': (doc,blocks)=>[...vulture(doc,blocks),...hydraulics(doc,blocks)],
  'Mad Dog': (doc,blocks)=>[...maddog(doc,blocks),...hydraulics(doc,blocks)],
  'Catapult': (doc,blocks)=>[...catapult(doc,blocks),...hydraulics(doc,blocks)],
  'Bowman': (doc,blocks)=>[...bowman(doc,blocks),...hydraulics(doc,blocks)],
  'Thor': (doc,blocks)=>[...thor(doc,blocks),...hydraulics(doc,blocks)],
  'Summoner': (doc,blocks)=>[...summoner(doc,blocks),...hydraulics(doc,blocks)],
  'Mad Cat': (doc,blocks)=>[...madcat(doc,blocks),...hydraulics(doc,blocks)],
  'Timber Wolf': (doc,blocks)=>[...wolf(doc,blocks),...hydraulics(doc,blocks)],
  Ymir: doc=>[...upperDetails('Ymir'),...legDetails(doc)],
  Ragnarok: (doc,blocks)=>[...upperDetails('Ragnarok'),...hydraulics(doc,blocks)],
  Atlas: (doc,blocks)=>[...atlas(doc,blocks),...hydraulics(doc,blocks)],
  Prometheus: (doc,blocks)=>[...prometheus(doc,blocks),...hydraulics(doc,blocks)]
}
const sha = data=>createHash('sha256').update(data).digest('hex')
const pad=n=>(4-n%4)%4
function unpack(b) {
  if(b.toString('ascii',0,4)!=='glTF'||b.readUInt32LE(4)!==2||b.readUInt32LE(8)!==b.length) throw Error('invalid GLB')
  const end=20+b.readUInt32LE(12)
  const doc=JSON.parse(b.toString('utf8',20,end))
  if(b.readUInt32LE(end+4)!==0x004e4942||doc.buffers.length!==1||doc.buffers[0].uri)throw Error('single embedded buffer required')
  return {doc,bin:b.subarray(end+8,end+8+doc.buffers[0].byteLength)}
}

// Repack every buffer view individually. A texture can change length but animation
// streams, inverse binds, mesh attributes and indices must remain byte-identical.
function repack(doc,blocks) {
  let offset=0
  const data=[]
  for(const [i,bytes] of blocks.entries()) {
    const gap=pad(offset)
    if(gap){data.push(Buffer.alloc(gap));offset+=gap}
    Object.assign(doc.bufferViews[i],{byteOffset:offset,byteLength:bytes.length})
    data.push(bytes)
    offset+=bytes.length
  }
  doc.buffers[0].byteLength=offset
  const json=Buffer.from(JSON.stringify(doc))
  const h=Buffer.alloc(20),b=Buffer.alloc(8)
  const jb=json.length+pad(json.length),bb=offset+pad(offset)
  ;[0x46546c67,2,28+jb+bb,jb,0x4e4f534a].forEach((v,i)=>h.writeUInt32LE(v,i*4))
  b.writeUInt32LE(bb)
  b.writeUInt32LE(0x004e4942,4)
  return Buffer.concat([h,json,Buffer.alloc(pad(json.length),32),b,...data,Buffer.alloc(pad(offset))])
}

function fittingsMaps(doc,blocks,glass) {
  // These are separate from the original UV atlas and never touch its UVs.
  const data=execFileSync(process.env.PYTHON || 'python',[
    fileURLToPath(new URL('finish.py',import.meta.url))],{maxBuffer:5_000_000})
  let at=0
  return ['Machining','Machining ORM','Laminated glass'].slice(0,glass?3:2).map(name=>{
    const size=data.readUInt32LE(at)
    const bufferView=doc.bufferViews.push({buffer:0})-1
    blocks.push(data.subarray(at+4,at+4+size))
    at+=4+size
    const source=doc.images.push({name,bufferView,mimeType:'image/png'})-1
    return doc.textures.push({source})-1
  })
}
function attach(doc,blocks,hardware,game=false) {
  const [grain,orm,visor]=game ? [] : fittingsMaps(doc,blocks,hardware.some(p=>p.finish==='glass'))
  // Kit Fox predates the Motion exports. It animates rigid mesh nodes
  // directly. Keep their hierarchy and add local primitives to those meshes.
  const rigid=name==='KitFox'
  const names=rigid ? doc.nodes.map(n=>n.name) : doc.skins[0].joints.map(i=>doc.nodes[i].name)
  const groups=new Map(), edges=new Map(), counts={}
  const keyOf = v=>v.map(x=>Math.round(x*1e8)).join(',')
  for(const {bone,finish,vertices,faces,normals} of hardware) {
    const joint=names.indexOf(bone)
    if (joint<0 || joint>255 || !finishes[finish]) throw Error('Unknown joint or material '+bone+' / '+finish)
    const batch=rigid ? joint+'/'+finish : finish
    if(!groups.has(batch))groups.set(batch,{joint,finish,pos:[],norm:[],uv:[],ids:[],weights:[],tri:[],lookup:new Map()})
    const {pos,norm,uv,ids,weights,tri,lookup}=groups.get(batch)
    counts[bone]=(counts[bone]||0)+faces.length
    const keys=vertices.map(v=>joint+':'+keyOf(v))
    for(const f of faces) {
      const [a,b,c]=f.map(i=>new Vector3(...vertices[i]))
      const n=b.sub(a).cross(c.sub(a))
      if(!(n.length()>1e-15))throw Error('Degenerate '+bone)
      n.normalize()
      const axes=n.toArray().map(Math.abs)
      const face=axes.indexOf(Math.max(...axes))
      for(const [j,i] of f.entries()) {
        const v=vertices[i],normal=normals?.[i]||n.toArray()
        if(Math.abs(Math.hypot(...normal)-1)>1e-5 || n.dot(new Vector3(...normal))<.93)throw Error('Flipped normal on '+bone)
        const from=keys[i], to=keys[f[(j+1)%3]]
        const k=from<to?from+'>'+to:to+'>'+from
        const e=edges.get(k)||[0,0]
        e[0]++
        e[1]+=from<to?1:-1
        edges.set(k,e)
        const key=from+'/'+keyOf(normal)+'/'+face
        if(!lookup.has(key)){
          lookup.set(key,pos.length/3)
          pos.push(...v)
          norm.push(...normal)
          if (finish==='glass') {
            const [centre,height]=name==='Ragnarok'?[.2745,.0204]:[.273,.0225]
            uv.push(.5+v[0]/.089,.5-(v[1]-centre)/height)
          }
          else {
            const pitch=rigid ? .448:.056
            uv.push(v[(face+1)%3]/pitch,v[(face+2)%3]/pitch)
          }
          ids.push(joint,0,0,0)
          weights.push(1,0,0,0)
        }
        tri.push(lookup.get(key))
      }
    }
  }
  const bad=[...edges].filter(([,e])=>e[0]!==2||e[1]!==0)
  if (bad.length) throw Error('Invalid welded edges '+bad.length+' '+JSON.stringify(bad.slice(0,3)))
  function append(array,type,bounds=false) {
    const size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[type]
    if(!size || array.length%size || !array.every(Number.isFinite))throw Error('Invalid attribute')
    const bufferView=doc.bufferViews.push({buffer:0,target:type==='SCALAR'?34963:34962})-1
    const componentType=array instanceof Uint8Array?5121:array instanceof Uint16Array?5123:5126
    const acc={type,count:array.length/size,componentType,bufferView}
    if(bounds) {
      acc.min=[Infinity,Infinity,Infinity]
      acc.max=[-Infinity,-Infinity,-Infinity]
      array.forEach((n,i)=>{acc.min[i%3]=Math.min(acc.min[i%3],n);acc.max[i%3]=Math.max(acc.max[i%3],n)})
    }
    blocks.push(Buffer.from(array.buffer,array.byteOffset,array.byteLength))
    return doc.accessors.push(acc)-1
  }
  const mesh={name:'Machined fittings',primitives:[]}
  const materials=new Map()
  for (const {joint,finish,pos,norm,uv,ids,weights,tri} of groups.values()) {
    if(pos.length/3>=65535)throw Error('Requires wider indices')
    const [rgb,metallicFactor,roughnessFactor,emissiveFactor]=finishes[finish]
    const optic=['glass','wine','lens'].includes(finish)
    const pbrMetallicRoughness={
      baseColorFactor:[...rgb.map(x=>optic?x:x*1.27),1],metallicFactor,
      roughnessFactor:roughnessFactor*(optic?1:1.25),
      baseColorTexture:game?undefined:{index:finish==='glass'?visor:grain},
      metallicRoughnessTexture:game || optic || finish==='bore'?undefined:{index:orm}
    }
    if (!materials.has(finish)) materials.set(finish,doc.materials.push({name:finish,emissiveFactor,pbrMetallicRoughness,
      emissiveTexture:finish==='glass'?{index:visor}:undefined})-1)
    const material=materials.get(finish)
    const target=rigid?doc.meshes[doc.nodes[joint].mesh]:mesh
    target.primitives.push({material,indices:append(new Uint16Array(tri),'SCALAR'),
      attributes:{POSITION:append(new Float32Array(pos),'VEC3',true),
        NORMAL:append(new Float32Array(norm),'VEC3'),TEXCOORD_0:append(new Float32Array(uv),'VEC2'),
        ...(!rigid&&{JOINTS_0:append(new Uint8Array(ids),'VEC4'),
        WEIGHTS_0:append(new Float32Array(weights),'VEC4')})}})
  }
  // Reuse the existing skin. Each vertex has precisely one owner even when
  // different joints share one draw call. All positions are in bind-pose space.
  if(!rigid) {
    const node=doc.nodes.push({name:mesh.name,skin:0,mesh:doc.meshes.push(mesh)-1})-1
    doc.scenes[doc.scene??0].nodes.push(node)
  }
  return {byJoint:counts,triangles:Object.values(counts).reduce((a,b)=>a+b,0),
          closedEdges:edges.size,additionalPrimitives:groups.size}
}

function extract(v,bin) {return bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength)}
const [name,textures]=process.argv.slice(2)
if (!Object.hasOwn(recipes,name)||!textures) throw Error('Usage: node tools/refine/build.mjs Ymir TEXTURE_DIRECTORY')
const parent=join('art',name), out=join(parent,'Refined')
// Reuse the same pivots on the four animated gameplay models. Keep the
// original PBR maps; only the close-up variant needs extra fasteners and grain.
if (textures==='--linkage-lods') {
  if (!['Cougar','Puma'].includes(name)) throw Error('No measured linkage for '+name)
  const dest=process.argv[4] || join(out,'LODs')
  mkdirSync(dest,{recursive:true})
  for (let lod=0;lod<4;lod++) {
    const file=name+'-Motion-LOD'+lod+'.glb'
    const {doc,bin}=unpack(readFileSync(join(parent,'Motion',file)))
    const blocks=doc.bufferViews.map(v=>extract(v,bin))
    const w=workshop()
    for (const s of [-1,1]) knee(w,s,name,lod)
    const links=w.parts()
    for(const part of links) part.finish=['armor','oxide','dark'].includes(part.finish)?'armor':'steel'
    const result=attach(doc,blocks,links,true)
    writeFileSync(join(dest,file),repack(doc,blocks),{flag:'wx'})
    console.log(file,result.triangles,'linkage triangles')
  }
  process.exit(0)
}
const sourcePath=name==='KitFox'?join(parent,'Walk','KitFox-Walk.glb'):join(parent,'Motion',name+'-Motion-LOD0.glb')
const source=readFileSync(sourcePath)
// Work from baked maps, reusing the original tube or floor UVs for new cuts.
const reworkBanks=['Mad Cat','Bowman','Timber Wolf','Vulture','Uziel'].includes(name)
const {doc,bin}=unpack(reworkBanks ? execFileSync(process.env.PYTHON || 'python',[
  fileURLToPath(new URL('open_banks.py',import.meta.url)),sourcePath,'-'
],{maxBuffer:96*1024*1024}) : source)
const blocks=doc.bufferViews.map(v=>extract(v,bin))
if (name==='KitFox') {
  // Keep the original color UVs and packed metal/rough coordinates.
  const bufferView=doc.bufferViews.push({buffer:0})-1
  blocks.push(Buffer.alloc(0))
  doc.images[1].mimeType='image/png'
  const source=doc.images.push({bufferView,mimeType:'image/png'})-1
  const index=doc.textures.push({source})-1
  const paint=doc.materials[0]
  paint.normalTexture={index}
  paint.occlusionTexture={index:paint.pbrMetallicRoughness.metallicRoughnessTexture.index}
}
const images=doc.images.map(({bufferView,mimeType},i)=>{
  const bytes=readFileSync(join(textures,i+(mimeType==='image/jpeg'?'.jpg':'.png')))
  if(mimeType==='image/jpeg'?bytes.readUInt16BE(0)!==0xffd8:bytes.readUInt32BE(0)!==0x89504e47)throw Error('Image encoding mismatch')
  blocks[bufferView]=bytes
  return sha(bytes)
})
const hardware=attach(doc,blocks,await recipes[name](doc,blocks))
const result=repack(doc,blocks)
const actual=unpack(result)
for (const [i,block] of blocks.entries()) {
  if(!block.equals(extract(actual.doc.bufferViews[i],actual.bin))) throw Error('Repack error '+i)
}
const report={source:sha(source),output:sha(result),bytes:result.length,images,hardware}
mkdirSync(out,{recursive:true})
const target=join(out,name+'-Refined.glb')
writeFileSync(target+'.tmp',result)
renameSync(target+'.tmp',target)
writeFileSync(join(out,'build.json'),JSON.stringify(report,null,2)+'\n')
console.log(report)
