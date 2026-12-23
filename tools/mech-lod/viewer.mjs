// Build a self-contained static directory. Split large assets for the preview proxy.
import { build } from 'esbuild'
import { readFileSync, writeFileSync, mkdirSync, renameSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'

const name = process.argv[2]
if (!/^[A-Za-z]+( [A-Za-z]+)*$/.test(name || '')) throw Error('Specify a machine name')
const here = fileURLToPath(new URL('.', import.meta.url))
const root = resolve(here,'../../art',name,'GameReady')
const target = resolve(process.argv[3] || resolve(root, '../../../tmp/'+name.toLowerCase().replaceAll(' ','-')+'-game'))
const read = path => readFileSync(resolve(root, path))
const stats = JSON.parse(read('stats.json'))
mkdirSync(target, { recursive: true })
const chunk = 4000000
for (const [key, info] of Object.entries(stats)) {
  const bytes = read(key === 'Master' ? '../Mechanical/'+name+'-Mechanical.glb' : key+'/'+name+'-'+key+'.glb')
  if (bytes.length !== info.bytes) throw Error('Run audit.py before building '+key)
  const digest = createHash('sha256').update(bytes).digest('hex').slice(0, 12)
  info.prefix = 'lod-'+digest+'-'
  for (let i = 0; i * chunk < bytes.length; ++i) {
    writeFileSync(resolve(target, info.prefix+i+'.bin'), bytes.subarray(i*chunk, (i+1)*chunk))
  }
}
const { outputFiles } = await build({
  entryPoints: [resolve(here, 'preview.js')], bundle: true, minify: true, write: false,
  define: { MECH_NAME: JSON.stringify(name), ASSET_STATS: JSON.stringify(stats), CHUNK_BYTES: String(chunk) }
})
const license = read('../../../node_modules/three/LICENSE').toString().replaceAll('--', '- -')
const page = readFileSync(resolve(here,'preview.html'),'utf8')
  .replaceAll('__NAME__',name).replace('__TITLE__',name.toUpperCase())
  .replace('__COUNT__',stats.Master.triangles.toLocaleString('en-US'))
  .replace('__SCRIPT__', () => outputFiles[0].text)
  .replace('__POSTER__', read('renders/LOD0.png').toString('base64'))
writeFileSync(resolve(target, 'index.tmp'), page+'\n<!--\n'+license+'\n-->\n')
renameSync(resolve(target, 'index.tmp'), resolve(target, 'index.html'))
console.log(name+' LOD preview', target)
