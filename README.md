# Kit Fox & Pulse Laser

A Blender asset workshop for the **wasteland Kit Fox** and the **PL-01 Pulse Laser**. The Kit Fox work follows the model from four reference views through Hi3D reconstruction, rigid joint assembly and a two-step walk. The Pulse Laser is a separate hard-surface model.

[Watch the 12-second walk](art/KitFox/Walk/KitFox-Walk.mp4) · [Open the animation project](art/KitFox/Walk/KitFox-Walk.blend) · [中文交接文档](HANDOFF.md)

## Kit Fox

| Front | Back | Left | Right |
| :---: | :---: | :---: | :---: |
| ![Front view](art/KitFox/Hi3D/front.png) | ![Back view](art/KitFox/Hi3D/back.png) | ![Left view](art/KitFox/Hi3D/left.png) | ![Right view](art/KitFox/Hi3D/right.png) |

These are the reference images used for reconstruction. For the finished motion, see the video or the animated model below.

| Task | Files |
| --- | --- |
| Review the design | [Wasteland concept](art/KitFox/concepts/KitFox-Wasteland-01.png) and [four-view prompts](art/KitFox/Hi3D/prompts.txt) |
| Inspect the unsplit Hi3D mesh | [Original GLB](art/KitFox/Hi3D/KitFox-Hi3D.glb), [packed Blender file](art/KitFox/Hi3D/KitFox-Hi3D.blend) and [lighter web preview](art/KitFox/Hi3D/KitFox-Hi3D-web.glb) |
| Edit the walk | [Blender rig](art/KitFox/Walk/KitFox-Walk.blend) and [action guide](art/KitFox/Walk/使用说明.txt) |
| Preview or import motion | [Animated GLB](art/KitFox/Walk/KitFox-Walk.glb) with a two-second forward cycle |
| Rebuild the rig or film | [Blender, Python and rendering scripts](tools/kf-walk/README.md) |
| Inspect the earlier static study | [KitFox.blend](art/KitFox/KitFox.blend), [KitFox.glb](art/KitFox/KitFox.glb) and [posing notes](art/KitFox/使用说明.txt) |

The animated master contains 12 rigid body parts, 14 joint and actuator objects, 17 bones and two packed 8K textures. Open it in Blender 4.5 LTS and press Space to play. The action editor contains forward and in-place versions. The GLB stores the forward motion on rigid nodes.

## Pulse Laser

Open [PulseLaser.blend](art/PulseLaser/PulseLaser.blend) to edit the model or [PulseLaser.glb](art/PulseLaser/PulseLaser.glb) to inspect the export. The [construction script](art/PulseLaser/sculpt.py) and [Blender geometry checks](art/PulseLaser/check.py) sit alongside the asset. The weapon has no firing logic or attachment to the animated mech.

## Offline 3D viewers

The video and Blender files can be opened directly after download. To build interactive viewers, use Node.js 24 and npm from the repository root.

```sh
npm ci
npm run viewers
npm test
```

Open the generated HTML files locally in a WebGL 2 browser. Each viewer embeds its own model. In the walk viewer, drag to orbit, scroll to zoom, press Space to pause and use the left and right arrows to step through frames.

| Viewer | Generated file |
| --- | --- |
| Wasteland walk | `art/KitFox/Walk/Inspect.html` |
| Static Hi3D reconstruction | `art/KitFox/Hi3D/Inspect.html` |
| Earlier Kit Fox study | `art/KitFox/Inspect.html` |
| Pulse Laser | `art/PulseLaser/Inspect.html` |

`npm run build` is an alias for `npm run viewers`. The Node tests validate the two static study exports. The [walk workshop](tools/kf-walk/README.md) covers joint alignment, foot contact, loop closure and Blender playback. Generated viewers, local render stills and ZIPs are excluded from Git.
