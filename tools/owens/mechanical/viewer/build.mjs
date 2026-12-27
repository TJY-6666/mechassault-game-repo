// node tools/owens/mechanical/viewer/build.mjs
import { createHash } from 'node:crypto'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync, renameSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { buildInspection } from '../../../inspection.mjs'
import { verify } from './verify.mjs'

const root = fileURLToPath(new URL('../../../../', import.meta.url))
const name = process.env.MECH_ASSET ?? process.env.OWENS_VARIANT ?? 'Owens'
const count = new Map([['Owens',40], ['Hackman',40], ['Cougar',41], ['Puma',41], ['Uziel',48], ['Belial',49], ['Vulture',40], ['Mad Dog',38], ['Catapult',39], ['Bowman',39], ['Thor',41], ['Summoner',40], ['Mad Cat',39], ['Timber Wolf',41], ['Atlas',41], ['Prometheus',41], ['Ragnarok',40], ['Ymir',40]]).get(name)
if (!count) throw Error('不支持的底盘型号')
const file = name + '-Mechanical.glb'
const model = resolve(root, 'art', name, 'Mechanical', file)
const glb = readFileSync(model)
verify(glb,count)
const prefix = 'assembly-' + createHash('sha256').update(glb).digest('hex').slice(0, 12) + '-'
const output = resolve(root, 'tmp', name.toLowerCase().replaceAll(' ', '-') + '-assembly')
const offline = resolve(root, 'tmp', name + '-Mechanical.html')
mkdirSync(resolve(root,'tmp'), {recursive:true})
const work = mkdtempSync(resolve(root, 'tmp/owens-assembly-build-'))
const stage = resolve(work, 'Mechanical'), hosted = resolve(work, 'hosted')
const styles = `
#reference{transform:none!important;width:min(100cqh,100cqw)}
:root{--accent:${name === 'Puma' ? '#f2c273' : name === 'Cougar' ? '#ff9b86' : name === 'Hackman' ? '#f6ce59' : '#ffae67'}}
nav button[aria-pressed=true]:hover{background:#ffc385}
#modes button[aria-pressed=true]:hover{color:#091726;background:#ffc385}
@media(max-width:650px){nav button{padding:0 1px}}
@media(max-width:390px){.title>span{display:none}}
`
const links = `<aside aria-label="相关预览">
<a href="../360/">静态母版</a>
<a href="../views/">四视图</a>
<a href="../../progress.html">全部进度</a>
</aside>`
const webStyles = `
body{grid-template-rows:auto minmax(0,1fr) auto auto}
footer{padding-bottom:7px}
aside{position:relative;display:flex;gap:clamp(16px,2vw,28px);align-items:center;justify-content:center;padding:0 0 max(11px,env(safe-area-inset-bottom))}
aside a{color:#cedee8;text-decoration:none;font-size:13px;padding:4px 0;white-space:nowrap}
aside a:hover,aside a:focus-visible{color:var(--accent);text-decoration:underline;text-underline-offset:4px}
@media(max-height:510px){aside{padding:0}aside a{font-size:12px}footer{padding:3px 0}}
`
function customize(path, web) {
  const original = readFileSync(path, 'utf8')
  if (web && !original.includes('uller-')) throw Error('请核对共享查看器的资源命名规则')
  return original
    .replaceAll('uller-', prefix)
    .replaceAll(' Uller ', ' ' + name + ' ')
    .replaceAll(' 8K ', '')
    .replaceAll('已通过的参考图', '四视图参考')
    .replaceAll('并排对照已通过的四视图', '并排对照四视图')
    .replace('>拆件模型<', `>组装 · ${count} 件<`)
    .replace('</style>', styles + (web ? webStyles : '') + '</style>')
    .replace('</footer>', '</footer>' + (web ? links : ''))
}
try {
  mkdirSync(stage)
  symlinkSync(model, resolve(stage, file))
  symlinkSync(resolve(root, 'art', name, 'Hi3D'), resolve(work, 'Hi3D'))
  const modes = fileURLToPath(new URL('./modes.js', import.meta.url))
  writeFileSync(resolve(stage, 'modes.js'), 'import {installModes} from ' + JSON.stringify(modes))
  const url = pathToFileURL(resolve(stage, 'build.mjs'))
  const options = {name, file, subtitle:`机械拆件 · ${count} 件`, references:true, mechanical:true}
  await buildInspection(url, {...options, hosted})
  await buildInspection(url, options)
  const html = customize(resolve(hosted,'index.html'), true)
  const embedded = customize(resolve(stage,'Inspect.html'), false)
  const pieces = []
  for (let i=0,total=0; total<glb.length;i++) {
    const piece = resolve(hosted, 'uller-' + i + '.bin'), data=readFileSync(piece)
    if (!data.length || !glb.subarray(total,total+data.length).equals(data)) throw Error('分段数据校验失败')
    pieces.push([piece, prefix+i+'.bin'])
    total += data.length
  }
  mkdirSync(output, {recursive:true})
  for (const [piece,target] of pieces) renameSync(piece,resolve(output,target))
  for (const key of ['front','back','left','right']) renameSync(resolve(hosted,key+'.png'),resolve(output,key+'.png'))
  writeFileSync(resolve(output,'index.html'),html)
  writeFileSync(offline,embedded)
  console.log(output, offline)
} finally {
  rmSync(work, {recursive:true,force:true})
}
