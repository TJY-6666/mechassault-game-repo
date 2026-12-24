import * as T from 'three'

// Visual study of Null Signature (Prima p. 12). Preserve the original shader,
// skeleton and silhouette. No radar, weapon damage or heat simulation here.
export function signature({model, refresh}) {
  const panel = document.createElement('div')
  panel.id = 'signature'
  panel.setAttribute('role','group')
  panel.setAttribute('aria-label','Null Signature 隐匿效果示意')
  panel.innerHTML = `<div class="cloakLabel">Null Signature <small>隐匿示意</small></div>
    <div class="cloakLevels">
      <button data-heat="off" aria-pressed="true">关闭</button>
      <button data-heat="cool" aria-pressed="false">低热</button>
      <button data-heat="hot" aria-pressed="false">高热</button>
    </div>`
  const style = document.createElement('style')
  style.textContent = `
    #signature{margin:13px 0 5px}
    .cloakLabel{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;
      color:var(--gold);font-size:13px;font-weight:650}
    .cloakLabel small{color:var(--muted);font-weight:400;font-size:12px}
    .cloakLevels{display:grid;gap:5px;grid-template-columns:repeat(3,1fr)}
    .cloakLevels button{font-size:13px;padding:4px;min-height:32px}`
  document.head.append(style)
  document.getElementById('all').after(panel)
  const buttons = panel.querySelectorAll('[data-heat]')
  const meshes = []
  model.traverse(node=>{if(node.isSkinnedMesh) meshes.push(node)})
  const draws = meshes.map(node=>{
    // A depth-only skinned pass prevents seeing through the near arm to the
    // far side of the same assembly. The stage behind it is already opaque.
    const depth = node.clone(false)
    depth.name = node.name+' Depth'
    depth.material = new T.MeshBasicMaterial({colorWrite:false,transparent:true,depthWrite:true})
    depth.renderOrder = 1
    depth.castShadow = depth.receiveShadow = depth.visible = false
    node.parent.add(depth)
    node.renderOrder = 2
    const original = node.material
    const cloak = original.clone()
    cloak.transparent = true
    cloak.depthWrite = false
    return {node,depth,original,cloak}
  })
  let mode = 'off'
  for(const b of buttons) b.onclick = ()=>{
    mode = b.dataset.heat
    for (const opt of buttons) opt.setAttribute('aria-pressed',opt===b)
    for(const {node,depth,original,cloak} of draws) {
      depth.visible = mode!=='off'
      node.material = depth.visible ? cloak : original
    }
    if(document.getElementById('library').classList.contains('open')) document.getElementById('hide').click()
    refresh()
  }
  return ({name}, frame) => {
    if(mode==='off') return
    const load = name==='Recoil' ? T.MathUtils.smoothstep(frame,2,20)*(1-T.MathUtils.smoothstep(frame,25,53)) : 0
    const amount = mode==='cool' ? .21 : .66
    for (const {cloak} of draws) cloak.opacity = amount+(.94-amount)*load
  }
}
