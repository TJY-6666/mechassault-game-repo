# RIFTGUARD chassis workshop

Open any of the four .blend files in Blender 4.5 LTS. Each scene includes the articulated model, a studio camera and four area lights. Use Material Preview or Rendered shading to see the paint and illuminated optics.

| Model | Crew marking | Visual features |
| --- | --- | --- |
| Kite | 01 | Swept winglets, twin nozzles, calf stabilizers |
| Rook | 02 | Ivory flank plates, orange cowl, induction turbines |
| Anvil | 03 | Reinforced shin guards, broad shoulders, twin coolant stacks |
| Vesper | 04 | Split sensor vanes, cold strips, illuminated lances |

## Editing

Select a pivot in the Outliner to rotate that whole section. Each attached mesh joins the moving section into one object. In Edit Mode, point at a panel and press **L** to select its connected faces. Paint is stored in the **Paint** vertex color attribute. The **Glow** material controls lit parts. After manual adjustments, export the model as a binary glTF with Y up, vertex colors from materials, and cameras and lights disabled. Place the result in src/models with its original name and rebuild the game.

## Procedural regeneration

These commands run from the project root. Regenerating a model overwrites the corresponding .blend, .glb and preview files, so save any changes under a different name first. Replace the Blender path if needed.

```powershell
& '.tools/blender-4.5.3-windows-x64/blender.exe' -b --factory-startup -t 5 --python-exit-code 1 -P art/foundry.py -- --preview
node art/validate.mjs
npm run build
```

Append one or more model names after --preview to rebuild only those models. Omit --preview to skip the Cycles renders.

## Runtime conventions

The exported model faces negative Z, with positive Y up and a ground-level origin. The Rig parent holds the articulated Hull and the two leg chains. The Hull contains arms plus pod and thruster sockets. Each arm contains its corresponding muzzle socket. Suffix L indicates negative X and R positive X. At rest all joint rotations are identity. The validation script checks these conventions, material names, vertex attributes, ground contact and triangle quality through the same Three.js loader used by the game.

## Additional machines

Mote is an airborne scout with four independently rotating fans. Sentry has a stationary tripod and a rotating upper body. Their Blender scenes are mote.blend and sentry.blend. To regenerate both meshes, run the following from the project root with Blender available. Save any hand edits under separate filenames first.

```powershell
& '.tools/blender-4.5.3-windows-x64/blender.exe' -b --factory-startup --python-exit-code 1 -P art/drones.py
npm run build
```

