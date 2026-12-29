// Run from the repository root. Only explicit review records set an inspection
// status. Example JSON: {"Ymir":{"view":"arm","note":"…","fixed":false}}
import { createHash } from 'node:crypto'
import { mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const [, , dest, report] = process.argv
if (!dest) throw Error('Usage: node tools/refine/viewer/inspection.mjs OUTPUT_DIR [NOTES.json]')
const notes = report ? JSON.parse(await readFile(report,'utf8')) : {}
if (!notes || Array.isArray(notes) || typeof notes !== 'object') throw Error('Expected a model-to-note mapping')

// Order the available camera keys by what each rig can actually show. "tower"
// points to different joints on different models. These labels mirror setupViews.
const cameras = new Map()
function group(names, views) {
  for (const name of names) cameras.set(name, {...views, leg:'腿部'})
}
group(['Atlas','Prometheus'], {tower:'头甲',chassis:'胸甲',arm:'右臂',left:'左臂'})
group(['Belial','Uziel','Cougar','Puma','Thor','Summoner'], {arm:'臂炮',tower:'导弹',chassis:'座舱',back:'背部'})
group(['Mad Dog'], {tower:'副炮',arm:'臂炮',chassis:'前甲',back:'背部'})
group(['Vulture'], {arm:'臂炮',tower:'右舱',left:'左舱',ring:'副炮',chassis:'座舱'})
group(['Bowman','Catapult'], {tower:'右舱',left:'左舱',arm:'机炮',chassis:'座舱'})
group(['Mad Cat','Timber Wolf'], {tower:'右舱',left:'左舱',arm:'臂炮',chassis:'座舱',back:'背部'})
group(['Hackman','Owens'], {arm:'右舱',left:'左舱',tower:'顶灯',chassis:'座舱'})
group(['KitFox'], {arm:'右臂',left:'左臂',chassis:'座舱',tower:'背部'})
group(['Uller'], {arm:'右臂',left:'左臂',tower:'格栅',chassis:'座舱'})
group(['Ragnarok'], {tower:'肩炮',arm:'前臂',chassis:'机身',back:'背部'})
group(['Ymir'], {tower:'肩炮',arm:'前臂',chassis:'机身'})

const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const machines = []
await mkdir(dest, {recursive:true})
for (const name of (await readdir('art')).sort()) {
  const folder = join('art',name,'Refined')
  const record = await readFile(join(folder,'build.json'),'utf8').catch(err=>{
    if (err.code!=='ENOENT') throw err
  })
  if (record === undefined) continue
  const {bytes} = JSON.parse(record)
  const views = cameras.get(name)
  if (!views) throw Error('No inspection cameras for '+name)
  const entry = notes[name] ?? {}
  const {note='', fixed, view=Object.keys(views)[0]} = entry
  if (typeof note!=='string' || (Object.hasOwn(notes,name) && typeof fixed!=='boolean'))
    throw Error('Expected a text note and boolean fixed for '+name)
  if (typeof view!=='string' || (view!=='home' && !Object.hasOwn(views,view))) throw Error('No camera '+view+' for '+name)
  const status = fixed===true ? 'fixed' : fixed===false ? 'checked' : 'none'
  const slug = name.toLowerCase().replaceAll(' ','-')
  const data = await readFile(join(folder,name+'-home.png'))
  if (data.toString('ascii',1,4)!=='PNG' || data.readUInt32BE(16)!==1100 || data.readUInt32BE(20)!==750)
    throw Error('Expected 1100 × 750 home capture for '+name)
  const file = slug+'-'+createHash('sha256').update(data).digest('hex').slice(0,12)+'.png'
  await writeFile(join(dest,file),data)
  machines.push({name,slug,status,views,view,note:escape(note.trim()),file,size:(bytes/1e6).toFixed(1)})
}
for (const key of Object.keys(notes)) {
  if (!machines.some(m=>m.name===key)) throw Error('Unknown model '+key)
}
const statuses = {fixed:'已修正', checked:'已检查', none:'未记录'}
const order = Object.keys(statuses)
machines.sort((a,b)=>order.indexOf(a.status)-order.indexOf(b.status))
const filters = {all:'全部', ...statuses}
const count = status=>machines.filter(m=>status==='all'||m.status===status).length
const tabs = Object.entries(filters).filter(([key])=>key==='all'||count(key))
  .map(([key,label])=>`<button data-filter="${key}" aria-pressed="${key==='all'}">${label}<b>${count(key)}</b></button>`)
const arrow = '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M3 13 13 3H4m9 0v9"/></svg>'

function card({name,slug,status,views,view,note,file,size}, i) {
  const title = name==='KitFox'?'Kit Fox':name
  const base = '/'+slug+'/refined/?view='
  const href = key=>base+key+(['Cougar','Puma'].includes(name) && key==='leg'
    ? '&amp;clip=Walk+Backward&amp;frame=46' : '')
  const chip = status==='none' ? '' : `<span class="chip">${statuses[status]}</span>`
  const links = Object.entries(views).map(([key,label])=>
    `<a href="${href(key)}" aria-label="${title} · ${label}近景"${view===key?' class="focus"':''}>${label}</a>`)
  return `<article data-status="${status}" data-model="${slug}">
    <a class="photo" href="${base}home" aria-label="${title} · 全身 3D 预览">
      <img alt="${title}" width="1100" height="750" src="${file}" ${i>3?'loading="lazy"':''} decoding="async">
      ${chip}<span class="full">全身${arrow}</span>
    </a>
    <div class="body">
      <h2><a href="${href(view)}">${title}</a><small>${size} MB</small></h2>
      ${note?`<a class="note" href="${href(view)}">${note}</a>`:''}
      <nav aria-label="${title} 近景">${links.join('')}</nav>
    </div>
  </article>`
}

const fonts = 'node_modules/@fontsource/barlow-condensed'
const font = await readFile(join(fonts,'files/barlow-condensed-latin-700-normal.woff2'))
const license = await readFile(join(fonts,'LICENSE'),'utf8')
const html = `<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#edf0ef">
<link rel="icon" href="data:,">
<title>机甲细节检查 · 3D 预览</title>
<style>
@font-face{font-family:Barlow;src:url(data:font/woff2;base64,${font.toString('base64')}) format("woff2");font-weight:bold;font-display:swap}
*{box-sizing:border-box}
body{margin:0;background:#edf0ef;color:#20282d;font:14px/1.45 Arial,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1480px;margin:auto;padding:clamp(20px,3.5vw,40px)}
header,h1,h2,label,.filters,button,.full,.chip,nav{display:flex;align-items:center}
header,h2{justify-content:space-between}
h1,h2{margin:0}
h1{font-size:clamp(23px,2.2vw,32px);line-height:1.2;letter-spacing:.025em}
h1::before{content:"";width:.22em;height:.76em;transform:skew(-23deg);background:#ee9600;box-shadow:.36em 0 #ee9600,.72em 0 #ee9600;margin:0 1.24em 0 .15em}
label{background:white;gap:9px;border:1px solid #d1d8d6;border-radius:9px;padding:0 12px;color:#455359;width:min(27vw,262px)}
label:focus-within{border-color:#27373d}
input{border:0;outline:none;background:none;font:inherit;width:100%;min-width:0;height:38px}
input::placeholder{color:#69767a}
.filters{gap:6px;margin:21px 0 18px;flex-wrap:wrap}
button,a{font:inherit;color:inherit;font-weight:600;text-decoration:none;cursor:pointer}
button{border:none;background:none;border-radius:8px;gap:9px;padding:8px 13px;color:#46525a}
button:hover{background:#fff}
button[aria-pressed=true],nav a.focus{color:white;background:#20282d}
button b{font:700 18px/1 Barlow,sans-serif}
button[aria-pressed=true] b{color:#ffbc44}
a:focus-visible,button:focus-visible{outline:3px solid #ad6100;outline-offset:-3px}
section{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:clamp(15px,1.45vw,22px)}
article{display:flex;flex-direction:column;background:white;box-shadow:0 3px 12px #1524280b,0 0 0 1px #16232812;overflow:hidden;border-radius:13px}
[hidden]{display:none!important}
/* Keep the full model and studio floor in view. Mask the controls from the
   1100 × 750 shot without rewriting the source capture. */
.photo{display:block;position:relative;overflow:hidden;aspect-ratio:780/640;background:radial-gradient(ellipse at 50% 39%,#fbfcfb 0,#e1e5e4 53%,#bec6c7 100%) 50% 22.727% / 141.02564% 117.1875%}
.photo img{position:absolute;width:141.02564%;height:auto;left:-20.51282%;top:-3.90625%;--x:25.5%;--y:19%;clip-path:polygon(var(--x) 0,76% 0,76% 13%,100% 13%,100% 100%,0 100%,0 var(--y),var(--x) var(--y))}
/* Wide shoulders nearly meet the original nameplate on several rigs. */
[data-model=prometheus] img{--x:33%}
[data-model=ragnarok] img,[data-model=summoner] img{--x:30%}
[data-model=timber-wolf] img{--y:26%}
.full,.chip{position:absolute;top:6px;gap:4px;font-size:11px;padding:3px 5px;border-radius:5px;background:#ffffffce}
.full{right:6px}
.chip{left:6px;color:#3d5056}
[data-status=fixed] .chip{color:#104a40;background:#ceefe5}
.chip::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.photo:is(:focus-visible,:hover) .full,nav a:is(:focus-visible,:hover){color:#172126;background:#ffb62e}
.body{display:flex;flex-direction:column;flex:1;padding:13px 14px 15px}
h2{text-transform:uppercase;gap:6px;font:700 clamp(25px,2.24vw,33px)/1 Barlow,sans-serif}
small{white-space:nowrap;font:12px Arial,sans-serif;color:#58666c}
.note{color:#44555d;font-size:13px;font-weight:500;margin-top:7px;overflow-wrap:anywhere}
.note:hover,h2 a:hover{text-decoration:underline;text-underline-offset:3px}
nav{gap:4px;padding-top:12px;margin-top:auto}
nav a{flex:1;min-width:0;text-align:center;background:#f0f3f3;color:#334046;padding:8px 1px;border-radius:6px;font-size:13px}
#empty{margin:42px auto;color:#425258;text-align:center}
@media(max-width:1080px){section{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:780px){section{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:16px}.filters{gap:3px}label{width:35vw}}
@media(max-width:545px){
  main{padding:18px 11px}
  header,.filters{margin-inline:2px}
  h1{font-size:20px}label{gap:4px;padding:0 7px;width:37vw}
  input{font-size:16px;height:34px}
  input::placeholder{font-size:13px}
  .filters{margin-block:15px;font-size:12px}
  button{padding:7px 6px;gap:4px}button b{font-size:15px}
  section{gap:12px 9px}
  article{border-radius:10px}
  .photo{aspect-ratio:780/726;background-position:50% 0}
  .photo img{top:8.4%;mask-image:linear-gradient(transparent,#000 7%)}
  .full,.chip{font-size:10px;gap:3px;padding:2px 4px;top:4px}
  .full{right:4px}.chip{left:4px}.chip::before{width:4px;height:4px}
  .body{padding:10px}
  h2{font-size:clamp(22px,5.5vw,26px)}small{display:none}
  .note{font-size:12px}
  nav{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding-top:9px}
  nav a{font-size:12px}
  nav a:nth-child(4):last-child{grid-column:2/4}
}
@media(max-width:355px){section{grid-template-columns:1fr}nav{display:flex}}
</style>
<main>
<header>
  <h1>机甲细节检查</h1>
  <label><svg width="19" height="19" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="m13 13 5 5"/></svg>
    <input id="search" type="search" aria-label="搜索机甲" placeholder="搜索机甲" autocomplete="off">
  </label>
</header>
<div class="filters" role="group" aria-label="检查记录">${tabs.join('')}</div>
<section>${machines.map(card).join('\n')}</section>
<p id="empty" role="status" hidden>没有匹配的机甲</p>
</main>
<script>
const search = document.getElementById('search')
const buttons = document.querySelectorAll('[data-filter]')
const cards = document.querySelectorAll('article')
const compact = value => value.toLowerCase().replace(/[\\s_-]/g,'')
function show(key) {
  const text = compact(search.value)
  buttons.forEach(button=>{
    button.setAttribute('aria-pressed',button.dataset.filter===key)
    button.querySelector('b').textContent = [...cards].filter(card=>compact(card.dataset.model).includes(text) &&
      (button.dataset.filter==='all' || card.dataset.status===button.dataset.filter)).length
  })
  let total=0
  for (const card of cards) {
    card.hidden = (key!=='all' && card.dataset.status!==key) || !compact(card.dataset.model).includes(text)
    if (!card.hidden) ++total
  }
  document.getElementById('empty').hidden = total!==0
}
buttons.forEach(button=>button.onclick=()=>show(button.dataset.filter))
search.oninput = ()=>show(document.querySelector('button[aria-pressed=true]').dataset.filter)
</script>
<!--
${license.replaceAll('--','- -')}
-->
</html>`
await writeFile(join(dest,'index.tmp'),html)
await rename(join(dest,'index.tmp'),join(dest,'index.html'))
console.log('Inspection gallery',dest,machines.length,'models',count('fixed'),'fixed',count('checked'),'checked')
