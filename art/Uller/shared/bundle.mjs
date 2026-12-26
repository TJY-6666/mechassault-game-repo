// Serve the output directory over HTTP. Keep each response below 4 MB.
import { build } from 'esbuild'
import { createHash } from 'node:crypto'
import { closeSync, fstatSync, mkdirSync, openSync, readFileSync, readSync, renameSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

// FFmpeg may still be writing the film. Check only the top-level MP4 headers
// first. Do not publish an open-ended media box or a missing movie index.
function finishedFilm(name) {
  let fd
  try {
    fd = openSync(name, 'r')
    const header = Buffer.alloc(8)
    const size = fstatSync(fd).size
    const boxes = new Set()
    for (let offset = 0; offset < size;) {
      if (readSync(fd, header, 0, 8, offset) !== 8) return false
      const length = header.readUInt32BE()
      if (length < 8 || offset + length > size) return false
      boxes.add(header.toString('ascii',4))
      offset += length
    }
    return boxes.has('ftyp') && boxes.has('moov') && boxes.has('mdat')
  } catch (err) {
    if (err.code !== 'ENOENT') throw err
    return false
  } finally {
    if (fd !== undefined) closeSync(fd)
  }
}

export async function buildViewer(url, project, poster, mech='Uller', template='preview.html') {
  const root = fileURLToPath(new URL('.', url))
  const stem = mech + '-' + project
  const id = stem.toLowerCase().replaceAll(' ', '-')
  const read = file => readFileSync(resolve(root, file))
  const offline = process.argv[2] === '--offline'
  const dest = offline ? root : resolve(process.argv[2] || resolve(root, '../../../tmp/' + id))
  if (!offline) mkdirSync(dest, { recursive: true })

  function pack(filename, bytes) {
    const prefix = project.toLowerCase() + '-' + createHash('sha256').update(bytes).digest('hex').slice(0,12) + '-'
    const chunk = 4000000
    if (!offline) {
      for (let i = 0; i*chunk < bytes.length; ++i) {
        writeFileSync(resolve(dest, prefix+i+'.bin'), bytes.subarray(i*chunk, (i+1)*chunk))
      }
    }
    return { filename, bytes:bytes.length, prefix, chunk }
  }
  const filename = stem + '-LOD0.glb'
  const bytes = read(filename)
  const film = stem + '.mp4'
  const movie = !offline && finishedFilm(resolve(root, film)) ? pack(film, read(film)) : null
  const { outputFiles } = await build({
    entryPoints: [resolve(root, 'preview.js')], bundle: true, minify: true, write: false,
    define: { MODEL_ASSET: JSON.stringify(pack(filename, bytes)), FILM_ASSET: JSON.stringify(movie) }
  })

  const dep = path => read('../../../node_modules/' + path)
  const titleFont = dep('@fontsource/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2')
  const licenses = ['three', '@fontsource/barlow-condensed']
    .map(name => dep(name + '/LICENSE').toString()).join('\n').replaceAll('--', '- -')
  const page = read(template).toString()
    .replaceAll('__NAME__', mech)
    .replaceAll('__TITLE__', mech.toUpperCase())
    .replace('__STYLE__', read('../../Uller/shared/player.css').toString())
    .replace('__FONT__', titleFont.toString('base64'))
    .replace('__POSTER__', read(poster).toString('base64'))
    .replace('__DATA__', () => offline ? bytes.toString('base64') : '')
    .replace('__SCRIPT__', () => outputFiles[0].text.replace(/<\/script/gi, '<\\/script'))
  const html = page+'\n<!--\n'+licenses+'\n-->\n'
  if (offline) {
    writeFileSync(resolve(root, 'Inspect.html'), html)
    console.log(stem + ' offline',resolve(root,'Inspect.html'))
  } else {
    // Publish the new manifest only after all its chunks can be served.
    writeFileSync(resolve(dest, 'index.tmp'), html)
    renameSync(resolve(dest, 'index.tmp'), resolve(dest, 'index.html'))
    console.log(stem + ' preview', dest, movie ? 'with film' : '3D only')
  }
}
