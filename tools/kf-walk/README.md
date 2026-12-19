# Kit Fox walk workshop

Start with the checked-in [Blender file](../../art/KitFox/Walk/KitFox-Walk.blend) to edit the baked poses. To review the [film](../../art/KitFox/Walk/KitFox-Walk.mp4), no setup is needed. For an offline interactive preview, use Node 24 and run `npm ci` and `node art/KitFox/Walk/viewer.mjs` from the repository root. Then open `art/KitFox/Walk/Inspect.html`.

## Rebuild the rig

Use a fresh checkout or back up any hand edits. These commands overwrite the generated walk files. The joint planes, vertex data layout and pivot coordinates depend on this exact Hi3D mesh. The build uses its GLB for geometry and the adjacent static Blender file for packed materials. Keep both under `art/KitFox/Hi3D`. The static files remain unchanged.

Tested on Windows with Python 3.13 and Blender 4.5.3 LTS. Set `$blender` to your local executable. Run from the repository root. Blender uses its own Python installation.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
$work = 'tools/kf-walk'
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r "$work/requirements.txt"

& $python "$work/data.py"
& $python "$work/cut.py"
& $python "$work/gait.py"
& $blender -b --factory-startup --python-exit-code 1 -P "$work/build.py"
& $python "$work/glb.py"
& $python "$work/check.py"
& $blender -b --factory-startup --python-exit-code 1 -P "$work/testnative.py"
node art/KitFox/Walk/viewer.mjs
```

- `data.py` computes welded indices and normals. `cut.py` uses `split.py` to identify shells and close the cut surfaces.
- `gait.py` defines the world-space foot contacts, suspension, reverse knees and piston alignment. `hardware.py` creates the joint hardware.
- `build.py` bakes the forward and in-place actions and saves the evaluated pose matrices. `glb.py` converts those matrices into one forward rigid-node animation. Running this export after editing the Blender file manually will still use the last scripted bake.
- `check.py` tests joint positions, closed shells, piston overlap, flat foot drift and loop closure. `testnative.py` opens the saved rig, tests both actions and renders a studio still.

## Optional review film

The film uses an OpenGL 4.3 renderer with the evaluated Blender poses. The audio script synthesizes the footfalls. The renderer and bundled FFmpeg invocation target Windows. The film assumes the original 30 fps, two-second stride and 2.13 m/s travel. Update the camera track, ground travel, timing and audio if the gait changes.

```powershell
& $python "$work/audio/walk_mix.py"
& $python "$work/film.py" test 13 135 227 350
& $python "$work/film.py" movie
& $python "$work/videoqa.py"
& $python -X utf8 "$work/bundle.py"
```

The final step packages the local viewer, video, GLB, Blender file and instructions in `art/KitFox/KitFox-Walk.zip`. Generated caches, offline viewers and ZIPs are ignored by Git.
