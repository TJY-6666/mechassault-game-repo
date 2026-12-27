import {build} from 'esbuild'
import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
const folder = new URL('../../tmp/summoner-reference/',import.meta.url)
const base64 = url => readFile(url,'base64')
const {outputFiles} = await build({
  entryPoints:[fileURLToPath(new URL('reference.js',import.meta.url))],
  bundle:true, minify:true, write:false,
  loader:{'.bin':'binary','.glb':'binary'}
})
const template=await readFile(new URL('reference.html',import.meta.url),'utf8')
const img=await base64(new URL('../../art/Summoner/concepts/Summoner.png',import.meta.url))
const doc=template.replace('__CONCEPT__','data:image/png;base64,'+img)
  .replace('__CODE__',()=>outputFiles[0].text.replaceAll('</script','<\\/script'))
await writeFile(new URL('index.html',folder),doc)
