import {build} from 'esbuild'
import fs from 'node:fs'
const read=p=>fs.readFileSync(p,'utf8')
const js=await build({entryPoints:['src/main.js'],write:false,bundle:true,minify:true,format:'iife',target:'es2021',legalComments:'inline',loader:{'.glb':'binary'},define:{__QA__:process.argv.includes('--qa')?'true':'false'}})
const css=await build({entryPoints:['src/style.css'],write:false,bundle:true,minify:true,loader:{'.woff2':'dataurl'}})
const html=read('src/index.html').replace('__CSS__',()=>css.outputFiles[0].text).replace('__ICON__',fs.readFileSync('launcher/logo-preview.png').toString('base64')).replace('__JS__',()=>js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
const licenses=['three','@fontsource/barlow','@fontsource/barlow-condensed'].map(name=>read('node_modules/'+name+'/LICENSE')).join('\n')
fs.writeFileSync(process.argv.includes('--qa')?'qa/check.html':'RIFTGUARD.html',html+'\n<!--\n'+licenses.replaceAll('--','- -')+'\n-->')
console.log('Offline build:', (html.length/1048576).toFixed(2), 'MiB')
