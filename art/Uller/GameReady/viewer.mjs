// Build a self-contained static directory. Split large assets for the preview proxy.
import { build } from 'esbuild'
import { readFileSync, writeFileSync, mkdirSync, renameSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'

const root = fileURLToPath(new URL('.', import.meta.url))
const target = resolve(process.argv[2] || resolve(root, '../../../tmp/uller-game'))
const read = path => readFileSync(resolve(root, path))
const stats = JSON.parse(read('stats.json'))
mkdirSync(target, { recursive: true })
const chunk = 4000000
for (const [key, info] of Object.entries(stats)) {
  const bytes = read(key === 'Master' ? '../Mechanical/Uller-Mechanical.glb' : key+'/Uller-'+key+'.glb')
  if (bytes.length !== info.bytes) throw Error('Run audit.py before building '+key)
  const digest = createHash('sha256').update(bytes).digest('hex').slice(0, 12)
  info.prefix = 'lod-'+digest+'-'
  for (let i = 0; i * chunk < bytes.length; ++i) {
    writeFileSync(resolve(target, info.prefix+i+'.bin'), bytes.subarray(i*chunk, (i+1)*chunk))
  }
}
const { outputFiles } = await build({
  entryPoints: [resolve(root, 'preview.js')], bundle: true, minify: true, write: false,
  define: { ASSET_STATS: JSON.stringify(stats), CHUNK_BYTES: String(chunk) }
})
const license = read('../../../node_modules/three/LICENSE').toString().replaceAll('--', '- -')
const page = read('preview.html').toString().replace('__SCRIPT__', () => outputFiles[0].text)
  .replace('__POSTER__', read('renders/LOD0.png').toString('base64'))
writeFileSync(resolve(target, 'index.tmp'), page+'\n<!--\n'+license+'\n-->\n')
renameSync(resolve(target, 'index.tmp'), resolve(target, 'index.html'))
console.log('Uller LOD preview', target)
