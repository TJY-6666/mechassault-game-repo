// Run from the repository root. Only the preview directory needs to be served.
import { mkdir, readFile, writeFile, rename } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

const [name, dest] = process.argv.slice(2)
if (!/^[\w -]+$/.test(name || '') || !dest)
  throw Error('Usage: node tools/refine/viewer/build.mjs Ymir OUTPUT_DIR')
const here = fileURLToPath(new URL('.', import.meta.url))
const source = resolve('art', name)
const motion = JSON.parse(await readFile(join(source, name==='KitFox'?'Refined':'Motion', 'motion.json'), 'utf8'))
const file = part => readFile(join(here, part), 'utf8')
const modules = join(here, '../../../node_modules')
const chunk = 4_000_000
await mkdir(dest, {recursive:true})

async function pack(stage, filename) {
  const data = await readFile(join(source, stage, filename))
  if (data.toString('ascii', 0, 4) !== 'glTF' || data.readUInt32LE(8) !== data.length)
    throw Error('Invalid GLB ' + filename)
  const prefix = createHash('sha256').update(data).digest('hex').slice(0, 16)
  for (let i = 0; i < data.length; i += chunk)
    await writeFile(join(dest, prefix + '-' + (i / chunk) + '.bin'), data.subarray(i, i+chunk))
  return {filename, chunk, prefix, size:data.length}
}

const refined = await pack('Refined', name + '-Refined.glb')
const original = name==='KitFox'
  ? await pack('Walk','KitFox-Walk.glb')
  : await pack('Motion', name + '-Motion-LOD0.glb')
const {outputFiles} = await build({
  entryPoints:[join(here, 'viewer.js')], bundle:true, write:false, minify:true,
  define:{ASSETS:JSON.stringify({refined,original}), MOTION:JSON.stringify(motion)}
})
const font = await readFile(join(modules, '@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2'))
const licenses = await Promise.all(['three','@fontsource/barlow-condensed'].map(
  dep => readFile(join(modules, dep, 'LICENSE'), 'utf8')))
const mark = '<div class="edition"><i></i> 机甲精修</div>'
const back = '<a class="edition" href="../../refined/" title="返回机甲精修总览"><i></i> 全部机甲 <span aria-hidden="true">↗</span></a>'
const page = (await file('index.html'))
  .replace(mark,process.argv.includes('--gallery') ? back : mark)
  .replaceAll('__NAME__', name)
  .replace('__CSS__', await file('viewer.css'))
  .replace('__FONT__', font.toString('base64'))
  .replace('__SCRIPT__', () => outputFiles[0].text.replace(/<\/script/gi, '<\\/script'))
await writeFile(join(dest, 'index.tmp'), page + '\n<!--\n' + licenses.join('\n').replaceAll('--','- -') + '\n-->\n')
await rename(join(dest, 'index.tmp'), join(dest, 'index.html'))
console.log(name, 'refined preview', dest, {refined, original})
