// Inserted into the inspection viewer by esbuild. Keep glTF names, including .L / .R.
function installModes(model, refresh) {
  const offsets = {
    Chassis:[0,95,0], Canopy:[0,88,0], Tower:[72,120,0], Backplate:[0,0,-110],
    Shoulder:[200,0,0], Link:[0,-50,33], Pod:[40,-55,50], Upper:[0,0,120],
    Lower:[0,0,175], Thigh:[113,0,0], Shin:[0,-122,0], Ankle:[0,-94,0], Foot:[0,-73,0]
  }
  const pitch = { Shoulder:[-19,9], Thigh:[-14,12], Shin:[16,-9], Ankle:[-2,-3] }
  const entries = []
  model.traverse(node=>{
    const name = node.userData.name
    if(!name) return
    const [key,side]=name.split('.')
    if(!offsets[key])return
    entries.push({node,key,right:side==='R',pos:node.position.clone(),rot:node.quaternion.clone()})
  })
  if(entries.length!==24) throw Error('Uller assembly incomplete: '+entries.length)
  function set(id){
    for(const {node,key,right,pos,rot} of entries){
      node.position.copy(pos)
      node.quaternion.copy(rot)
      if(id===1){
        const [x,y,z]=offsets[key]
        node.position.add(new T.Vector3(right?-x:x,y,z).multiplyScalar(.001))
      }
      if(id===2){
        if(key==='Chassis')node.rotateY(T.MathUtils.degToRad(-12))
        if(pitch[key])node.rotateX(T.MathUtils.degToRad(pitch[key][right?1:0]))
      }
    }
    document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.mode===id)))
    refresh(id)
  }
  document.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>set(+b.dataset.mode)))
  window.addEventListener('keydown',e=>{
    if(e.repeat||e.ctrlKey||e.metaKey||e.altKey)return
    const id=['KeyA','KeyE','KeyP'].indexOf(e.code)
    if(id>=0)set(id)
  })
}
