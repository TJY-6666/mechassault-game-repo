import { buildInspection } from '../../../tools/inspection.mjs'
import { resolve } from 'node:path'

await buildInspection(import.meta.url, {
  name: 'Uller', subtitle: '机械拆件 · 49 件', file: 'Uller-Mechanical.glb',
  references: true, mechanical: true,
  hosted: process.argv[2] ? resolve(process.argv[2]) : null
})
