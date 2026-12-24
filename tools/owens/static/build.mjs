// 复用现有静态母版查看器。所有中间文件只留在 tmp 内，绝不写回工程母版。
import { createHash } from 'node:crypto'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync, renameSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { buildInspection } from '../../inspection.mjs'

const root = fileURLToPath(new URL('../../../', import.meta.url))
const testing = process.argv.includes('--test-uller')
const arg = process.argv.indexOf('--name')
const name = testing ? 'Uller' : arg < 0 ? 'Owens' : process.argv[arg + 1]
if (!name || !/^[A-Za-z]+(?: [A-Za-z]+)*$/.test(name)) throw Error('机体名格式不正确')
const slug = name.toLowerCase().replaceAll(' ', '-')
const source = resolve(root, 'art', name, 'Hi3D')
const file = name + '-Hi3D.glb'
const glb = readFileSync(resolve(source, file))
if (glb.toString('ascii', 0, 4) !== 'glTF' || glb.readUInt32LE(4) !== 2 ||
    glb.length !== glb.readUInt32LE(8) || glb.toString('ascii', 16, 20) !== 'JSON') {
  throw Error('母版的 GLB 文件头或长度不正确')
}
const manifest = JSON.parse(glb.toString('utf8', 20, 20 + glb.readUInt32LE(12)))
const primitives = manifest.meshes.flatMap(m => m.primitives)
if (primitives.some(p => (p.mode ?? 4) !== 4)) throw Error('需要三角面网格')
const triangles = primitives.reduce((n,p) => n + manifest.accessors[p.indices ?? p.attributes.POSITION].count / 3, 0)
if (!Number.isInteger(triangles) || triangles <= 0) throw Error('三角面数量无效')
if ([...manifest.buffers, ...(manifest.images ?? [])].some(b => b.uri && !b.uri.startsWith('data:'))) {
  throw Error('母版依赖外部文件，无法打包为离线预览')
}
const prefix = slug + '-' + createHash('sha256').update(glb).digest('hex').slice(0, 12) + '-'
const subtitle = (testing ? '测试样本' : '静态母版') + ' · ' + triangles.toLocaleString('en-US') + ' 三角面'
const output = resolve(root, testing ? 'tmp/owens-static-test' : 'tmp/' + slug + '-static')
const offline = resolve(root, testing ? 'tmp/owens-static-test.html' : 'tmp/' + name + '-360.html')
mkdirSync(resolve(root,'tmp'), {recursive:true})
const work = mkdtempSync(resolve(root, 'tmp/owens-static-build-'))
const inputs = resolve(work, 'assets'), hosted = resolve(work, 'hosted')
const extra = `
/* 侧图居中，取消旧机型视图偏移。 */
#reference{transform:none!important;width:min(100cqh,100cqw)}
:root{--accent:${name === 'Puma' ? '#f2c273' : name === 'Hackman' ? '#f6ce59' : '#ffae67'}}
nav button[aria-pressed=true]:hover{background:#ffc385}
@media(max-width:940px){.title small{display:none}}
@media(min-width:651px) and (max-width:940px){.hint.desktop,.hint.touch{display:none}}
@media(max-width:650px){nav button{padding:0 1px}}
@media(max-width:390px){.title>span{display:none}}
`
const related = `
body{grid-template-rows:auto minmax(0,1fr) auto auto}
footer{padding-bottom:8px}
aside{position:relative;display:flex;gap:clamp(12px,2vw,25px);align-items:center;justify-content:center;padding:0 0 max(11px,env(safe-area-inset-bottom))}
aside a{color:#c0d2db;text-decoration:none;font-size:13px;padding:4px 0;white-space:nowrap}
aside a:hover,aside a:focus-visible{color:var(--accent);text-decoration:underline;text-underline-offset:4px}
@media(max-height:510px){aside{padding:0}aside a{font-size:12px}footer{padding:3px 0}}
@media(max-width:380px){aside{gap:12px}aside a{font-size:12px}}
`
const shortcuts = `<aside aria-label="相关资料">
  <a href="./../views/">四视图</a>
${name === 'Owens' || testing ? `  <a href="../fit/">关节预研</a>
  <a href="../#footage">实机对照</a>` : ''}
  <a href="../../progress.html">全部进度</a>
</aside>`

function customize(path, web) {
  // 共享构建器的在线资源前缀和下载进度仍使用 Uller。只替换特定标识。
  const original = readFileSync(path, 'utf8')
  if (web && !original.includes('uller-')) throw Error('请核对共享查看器的资源命名规则')
  return original
    .replaceAll('uller-', prefix)
    .replaceAll(' Uller ', ' ' + name + ' ')
    .replaceAll(' 8K ', '')
    .replaceAll('已通过的参考图', '四视图参考')
    .replaceAll('并排对照已通过的四视图', '并排对照四视图')
    .replace('</style>', extra + (web ? related : '') + '</style>')
    .replace('</footer>', '</footer>' + (web ? shortcuts : ''))
}

try {
  mkdirSync(inputs)
  for (const asset of [file, 'front.png','back.png','left.png','right.png']) {
    symlinkSync(resolve(source, asset), resolve(inputs,asset))
  }
  const url = pathToFileURL(resolve(inputs, 'viewer.mjs'))
  const options = {name, file, subtitle, references:true,
    meshopt:manifest.extensionsUsed?.includes('EXT_meshopt_compression') ?? false}
  await buildInspection(url, {...options, hosted})
  await buildInspection(url, options)
  const html = customize(resolve(hosted, 'index.html'), true)
  const embedded = customize(resolve(inputs, 'Inspect.html'), false)
  const pieces = []
  for (let i=0,total=0; total<glb.length;i++) {
    const piece = resolve(hosted, 'uller-' + i + '.bin'), data=readFileSync(piece)
    if (!data.length || !glb.subarray(total,total+data.length).equals(data)) throw Error('分段数据校验失败')
    pieces.push([piece, prefix+i+'.bin'])
    total += data.length
  }
  mkdirSync(output, {recursive:true})
  for(const [piece,target] of pieces) renameSync(piece,resolve(output,target))
  for(const key of ['front','back','left','right']) renameSync(resolve(hosted,key+'.png'),resolve(output,key+'.png'))
  writeFileSync(resolve(output,'index.html'),html)
  writeFileSync(offline,embedded)
  console.log(output, offline, subtitle)
} finally {
  rmSync(work, {recursive:true,force:true})
}
