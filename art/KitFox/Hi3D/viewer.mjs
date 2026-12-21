import { buildInspection } from '../../../tools/inspection.mjs'

await buildInspection(import.meta.url, {
  name: 'Kit Fox', subtitle: '废土版 · Hi3D', file: 'KitFox-Hi3D-web.glb', meshopt: true
})
