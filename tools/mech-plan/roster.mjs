// Keep the same coverage for each completed unit when running npm test or building viewers.
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const root = fileURLToPath(new URL('../../', import.meta.url))
const task = process.argv[2]
assert.ok(['test','lod','motion'].includes(task))
const expected = {
  // rigid parts, visible groups, individual hulls, socket markers
  Owens: [40,27,27,10],
  Hackman: [40,27,27,10],
  Cougar: [41,24,24,13],
  Puma: [41,24,24,17],
  Uziel: [48,29,29,15],
  Belial: [49,30,30,12],
  Vulture: [40,25,25,29],
  'Mad Dog': [38,23,23,7],
  Catapult: [39,24,24,38],
  Bowman: [39,24,24,38],
  Thor: [41,25,25,13],
  Summoner: [40,24,24,14],
  'Mad Cat': [39,24,24,34],
  'Timber Wolf': [41,26,26,36],
  Atlas: [41,26,26,6],
  Prometheus: [41,26,26,6],
  Ragnarok: [40,24,24,5],
  Ymir: [40,24,24,5]
}
const rows = readFileSync(new URL('../../docs/MECH_GOAL.md', import.meta.url),'utf8')
  .split('\n').filter(row => /^\| \d{2} \|/.test(row))
  .map(row => row.split('|').map(text => text.trim()))
assert.equal(rows.length,18)
const delivered = rows.filter(row => row[5] === '已交付').map(row => row[3])
assert.deepEqual(delivered,Object.keys(expected),'Check delivery order and asset counts against docs/MECH_GOAL.md')

function run(...args) {
  execFileSync(process.execPath,args.map(String),{cwd:root,stdio:'inherit'})
}
for (const name of delivered) {
  const [parts,groups,hulls,sockets] = expected[name]
  if (task==='test') {
    run('tools/mech-lod/validate.mjs',name,parts,groups,hulls)
    run('tools/mech-motion/validate.mjs',name,1+parts+sockets,sockets)
  }
  if (task==='lod') run('tools/mech-lod/viewer.mjs',name)
  if (task==='motion') run('art/'+name+'/Motion/viewer.mjs')
}
