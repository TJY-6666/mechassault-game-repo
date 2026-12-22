// Serve the output directory over HTTP. Keep each response below 4 MB.
import { build } from 'esbuild'
import { createHash } from 'node:crypto'
import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('.', import.meta.url))
const read = file => readFileSync(resolve(root, file))
const offline = process.argv[2] === '--offline'
const dest = offline ? root : resolve(process.argv[2] || resolve(root, '../../../tmp/uller-rig'))
const filename = 'Uller-Rig-LOD0.glb'
const bytes = read(filename)
const prefix = 'rig-' + createHash('sha256').update(bytes).digest('hex').slice(0, 12) + '-'
const chunk = 4000000
const { outputFiles } = await build({
  entryPoints: [resolve(root, 'preview.js')], bundle: true, minify: true, write: false,
  define: { RIG_ASSET: JSON.stringify({ filename, bytes: bytes.length, prefix, chunk }) }
})

const dep = path => read('../../../node_modules/' + path)
const titleFont = dep('@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2')
const licenses = ['three', '@fontsource/barlow-condensed']
  .map(name => dep(name + '/LICENSE').toString()).join('\n').replaceAll('--', '- -')
const page = read('preview.html').toString()
  .replace('__FONT__', titleFont.toString('base64'))
  .replace('__POSTER__', read('../GameReady/renders/LOD0.png').toString('base64'))
  .replace('__DATA__', () => offline ? bytes.toString('base64') : '')
  .replace('__SCRIPT__', () => outputFiles[0].text.replace(/<\/script/gi, '<\\/script'))
const html = page+'\n<!--\n'+licenses+'\n-->\n'
if (offline) {
  writeFileSync(resolve(root, 'Inspect.html'), html)
  console.log('Uller rig offline',resolve(root,'Inspect.html'))
} else {
  mkdirSync(dest, { recursive: true })
  for (let i = 0; i * chunk < bytes.length; ++i) {
    writeFileSync(resolve(dest, prefix+i+'.bin'), bytes.subarray(i*chunk, (i+1)*chunk))
  }
  // Publish the new manifest only after all its chunks can be served.
  writeFileSync(resolve(dest, 'index.tmp'), html)
  renameSync(resolve(dest, 'index.tmp'), resolve(dest, 'index.html'))
  console.log('Uller rig preview', dest)
}
