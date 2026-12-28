// Run from the repository root. No GLBs, viewer JavaScript or external URLs
// are requested until a visitor chooses a specific model.
import { createHash } from 'node:crypto'
import { mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const dest = process.argv[2]
if (!dest) throw Error('Usage: node tools/refine/viewer/gallery.mjs OUTPUT_DIR')
await mkdir(dest, {recursive:true})

async function optional(path) {
  try { return await readFile(path) }
  catch (err) {
    if (err.code !== 'ENOENT') throw err
  }
}

const banks = await optional(join(dest,'..','banks','index.html'))
const machines = []
for (const name of (await readdir('art')).sort()) {
  if (!/^[\w -]+$/.test(name)) continue
  const art = join('art',name)
  const record = await optional(join(art,'Refined','build.json'))
  if (!record) continue
  const {bytes} = JSON.parse(record)
  const {clips} = JSON.parse(await readFile(join(art,name==='KitFox'?'Refined':'Motion','motion.json')))
  const slug = name.toLowerCase().replaceAll(' ','-')
  // check.py produces a 1100 x 750 home shot at device scale 1. Keep the
  // controls outside the card with a CSS viewport. Other sizes fall back to
  // the dedicated transparent render; no source image is ever rewritten.
  const home = await optional(join(art,'Refined',name+'-home.png'))
  const captured = home && home.readUInt32BE(16)===1100 && home.readUInt32BE(20)===750
  const data = captured ? home : await readFile(join(art,'GameReady','renders','LOD0.png'))
  const key = createHash('sha256').update(data).digest('hex').slice(0,12)
  const image = slug + '-' + key + '.png'
  await writeFile(join(dest,image),data)
  machines.push({name,slug,captured,image,actions:clips.length,mb:(bytes/1e6).toFixed(1)})
}

const fonts = 'node_modules/@fontsource/barlow-condensed'
const font = await readFile(join(fonts,'files/barlow-condensed-latin-700-normal.woff2'))
const license = await readFile(join(fonts,'LICENSE'),'utf8')
function card({name,slug,captured,image,actions,mb}, index) {
  return `<a href="/${slug}/refined/" aria-label="打开 ${name} 的 3D 精修对比">
    <div class="photo ${captured ? 'capture' : 'render'}">
      <img src="${image}" alt="${name}" ${index>2?'loading="lazy"':''}>
      <b>${String(index+1).padStart(2,'0')}</b>
    </div>
    <div class="info">
      <div><h2>${name}</h2><p>${actions} 个动作　·　${mb} MB</p></div>
      <span>3D 对比<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 12h16m-7-7 7 7-7 7" stroke="currentColor" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      </svg></span>
    </div>
  </a>`
}

const html = `<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f0f2f1">
<link rel="icon" href="data:,">
<title>机甲精修 · 3D 对比</title>
<style>
@font-face {font-family:Barlow;src:url(data:font/woff2;base64,${font.toString('base64')}) format("woff2");font-weight:bold;font-display:swap}
* {box-sizing:border-box}
body {margin:0;background:#f0f2f1;color:#20282d;font:14px Arial,"PingFang SC","Microsoft YaHei",sans-serif}
main {max-width:${machines.length===1?'620':machines.length===2?'1090':'1370'}px;margin:auto;padding:clamp(22px,5vh,65px) clamp(16px,4vw,48px) 48px}
header,.info,span,h1 {display:flex;align-items:center}
header,.info {justify-content:space-between}
header {margin:0 0 clamp(18px,3.5vh,38px);gap:14px}
h1,h2,p {margin:0}
h1 {font-size:clamp(24px,3vw,34px);letter-spacing:.05em;line-height:1.1}
h1::before {content:"";width:.24em;height:.75em;transform:skew(-23deg);background:#eb9300;box-shadow:.36em 0 #eb9300,.72em 0 #eb9300;margin:0 1.2em 0 .15em}
header p {font-weight:bold;color:#555e63}
header a {padding:10px 14px;border-radius:8px;font-weight:bold}
header a:hover {background:#ffb124}
@media(max-width:480px){header:has(a) p{display:none}header a{font-size:13px}}
section {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,315px),1fr));gap:clamp(17px,2.2vw,30px)}
a {display:block;border-radius:16px;overflow:hidden;color:inherit;background:white;text-decoration:none;box-shadow:0 3px 10px #1423280e,0 0 0 1px #1b242913}
a:focus-visible {outline:3px solid #20282d;outline-offset:4px}
.photo {position:relative;overflow:hidden;aspect-ratio:780/640;background:radial-gradient(ellipse at 50% 39%,#fbfcfb,#d3dbda)}
img {position:absolute;display:block}
/* Frame the central 780×640 pixels, excluding the heading and A/B controls.
   Continue the same studio gradient to the card corners. */
.capture {background:radial-gradient(ellipse at 50% 39%,#fbfcfb 0,#e1e5e4 53%,#bec6c7 100%) 50% 22.727% / 141.02564% 117.1875%}
.capture img {width:141.02564%;left:-20.51282%;top:-3.90625%;clip-path:polygon(35% 0,76% 0,76% 13%,100% 13%,100% 100%,0 100%,0 19%,35% 19%)}
.render img {width:100%;height:100%;object-fit:contain;top:-3%;filter:drop-shadow(0 14px 7px #1b242928)}
b {position:absolute;top:16px;left:21px;color:#485259;font:700 21px Barlow,sans-serif}
.info {padding:19px clamp(18px,2vw,28px) 22px;gap:8px}
h2 {text-transform:uppercase;font:700 clamp(32px,3.2vw,46px)/1 Barlow,sans-serif;letter-spacing:-.01em}
.info p {margin-top:8px;font-size:13px;color:#546166}
span {padding:11px 14px;border-radius:8px;background:#1a2227;color:white;font-weight:bold;gap:10px;white-space:nowrap}
svg {color:#ffb124}
a:is(:hover,:focus-visible) span {background:#ffb124;color:#1a2227}
a:is(:hover,:focus-visible) svg {color:inherit}
@media(prefers-reduced-motion:no-preference) {
 img,span {transition:transform .3s ease,background .2s ease}
 a:hover img {transform:scale(1.025)}
}
@media(max-width:420px) {
 .info {padding:15px 16px 17px}
 span {font-size:13px;gap:6px;padding:9px 10px}
 b {top:10px;left:15px}
}
</style>
<main>
<header><h1>机甲精修</h1><p>共 ${machines.length} 台</p>${banks?'<a href="../banks/">4×4 导弹舱 ↗</a>':''}</header>
<section>${machines.map(card).join('\n')}</section>
</main>
<!--
${license.replaceAll('--','- -')}
-->
</html>`
await writeFile(join(dest,'index.tmp'),html)
await rename(join(dest,'index.tmp'),join(dest,'index.html'))
console.log('Published',machines.length,'refined model cards in',dest)
