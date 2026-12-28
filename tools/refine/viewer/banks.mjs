// Build a static side-by-side index next to the model directories.
// Use the 920×770 captures in art/<model>/Refined at rest (frame 1).
import { createHash } from 'node:crypto'
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const dest = process.argv[2]
if (!dest) throw Error('Usage: node tools/refine/viewer/banks.mjs OUTPUT_WEB_DIR')
await mkdir(dest, {recursive: true})

// Square crops exclude the controls. Mirror the framing, never the image.
const models = [
  {name:'Mad Cat',     x:154, y:114, size:560, note:'32 枚红色嵌件'},
  {name:'Timber Wolf', x:164, y:115, size:540},
  {name:'Bowman',      x:176, y:112, size:552},
  {name:'Catapult',    x:188, y:116, size:540}
]
const arrow = '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path d="M3 13 13 3M4 3h9v9" fill="none" stroke="currentColor" stroke-width="2"/></svg>'
async function pod({name,x,y,size}, side) {
  const slug = name.toLowerCase().replaceAll(' ','-')
  const right = side === 'right'
  const view = right ? 'tower' : 'left'
  const label = right ? '右舱' : '左舱'
  const id = slug+'-'+side
  const bytes = await readFile(join('art', name, 'Refined', name+'-'+view+'.png'))
  if (bytes.toString('ascii',1,4)!=='PNG' || bytes.readUInt32BE(16)!==920 || bytes.readUInt32BE(20)!==770)
    throw Error('Expected a 920×770 PNG for '+id)
  const hash = createHash('sha256').update(bytes).digest('hex').slice(0,12)
  const file = id+'-'+hash+'.png'
  await writeFile(join(dest, file), bytes)
  const pct = value => (100*value/size).toFixed(4)+'%'
  const crop = 'width:'+pct(920)+';left:'+pct(right ? -x : x+size-920)+';top:'+pct(-y)
  return `<a class="pod" href="../${slug}/refined/?view=${view}" aria-label="查看 ${name} ${label}的 3D 近景">
    <div class="frame"><img alt="${name} ${label}的 16 个开放孔" src="${file}" style="${crop}" width="920" height="770"></div>
    <div class="bar">${label}<span>3D ${arrow}</span></div>
  </a>`
}

const cards = []
for (const model of models) {
  const pods = await Promise.all(['right','left'].map(side => pod(model,side)))
  cards.push(`<section>
  <div class="title"><h2>${model.name}</h2>${model.note ? '<b>'+model.note+'</b>' : ''}</div>
  <div class="pair">${pods.join('\n')}</div>
</section>`)
}

const html = `<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#eef1ef">
<link rel="icon" href="data:,">
<title>4×4 导弹舱 · 3D 近景</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#eef1ef;color:#1c272d;font:14px/1.5 Arial,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1200px;margin:auto;padding:clamp(20px,4vh,44px) clamp(12px,3.6vw,40px) 36px}
header,h1,.title,.bar,a,span,b{display:flex;align-items:center}
header,.title,.bar{justify-content:space-between}
h1,h2,p{margin:0}
h1{font-size:clamp(23px,3vw,32px);letter-spacing:.02em}
h1::before{content:"";width:.21em;height:.76em;transform:skew(-23deg);background:#eb9200;box-shadow:.34em 0 #eb9200,.68em 0 #eb9200;margin:0 1.2em 0 .18em}
a{color:inherit;text-decoration:none;font-weight:700}
a:focus-visible{outline:3px solid #ad6100;outline-offset:3px}
header a{gap:6px;padding:8px 0}
header a:hover{text-decoration:underline;text-underline-offset:4px}
p{margin:6px 0 20px;color:#45585e}
.grid,.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
.grid{gap:clamp(14px,2vw,22px)}
section{border-radius:16px;background:white;padding:clamp(12px,1.6vw,19px);box-shadow:0 3px 10px #1423280b,0 0 0 1px #14232812}
.title{margin-bottom:12px}
h2{font-size:clamp(23px,2.5vw,29px);line-height:1.15;letter-spacing:-.04em}
b{font-size:13px;color:#982e24;gap:7px}
b::before{content:"";width:9px;height:9px;border-radius:50%;background:radial-gradient(at 35% 30%,#ff766a,#c91d14 65%);box-shadow:0 0 0 2px #fbe2db}
.pair{gap:clamp(8px,1vw,12px)}
.pod{display:block;border-radius:9px;overflow:hidden;background:#20282d;color:white}
.frame{position:relative;overflow:hidden;aspect-ratio:1}
img{position:absolute;height:auto}
.bar{padding:10px 14px}
span{gap:6px;color:#ffb62d;font-size:13px}
.pod:is(:hover,:focus-visible),.pod:is(:hover,:focus-visible) span{background:#ffb62d;color:#20282d}
@media(max-width:800px){
 main{max-width:620px}
 .grid{grid-template-columns:1fr}
 section{padding:clamp(10px,3vw,17px)}
}
@media(max-width:480px){
 p{font-size:13px;margin:6px 0 14px}
 .title{margin-bottom:10px}
 .bar{padding:8px 10px}
 b,span{font-size:12px}
}
</style>
<main>
<header><h1>4×4 导弹舱</h1><a href="../refined/">全部机甲 ${arrow}</a></header>
<p>左右以驾驶员视角为准。每舱 16 孔，点击图片查看 3D 近景。</p>
<div class="grid">${cards.join('\n')}</div>
</main>
</html>`
await writeFile(join(dest,'index.tmp'),html)
await rename(join(dest,'index.tmp'),join(dest,'index.html'))
console.log('Built',models.length*2,'launcher views in',dest)
