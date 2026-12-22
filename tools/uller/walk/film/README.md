# Uller walk film

Run from the repository root in a Python environment with NumPy, SciPy, Pillow,
ModernGL and glcontext. The renderer needs headless EGL with OpenGL 4.3
(Mesa llvmpipe works) and FFmpeg with libx264 and AAC.

```sh
mkdir -p tmp/uller-film
python tools/uller/walk/audio.py tmp/uller-film/walk.wav
python tools/uller/walk/film/render.py --audio tmp/uller-film/walk.wav
```

The renderer samples the **Walk Forward** clip from
`art/Uller/Walk/Uller-Walk-LOD0.glb` at 30 fps. Six repeats of the clip yield
12 seconds of motion. It reads the rigid skin, embedded textures and bone
transforms directly from this project's GLB layout. The camera follows the
root by translating the proving ground from `tools/kf-walk/runway.py`. Dust
originates at alternating foot contacts. These effects and the field of view
belong to the film and do not modify the animation.

The default render produces `Uller-Walk.mp4` at 1280 × 720, plus
`Uller-Walk.png` and `Suspension.png` at 1440 × 810 in `art/Uller/Walk/`.
Review frames without overwriting those outputs using

```sh
python tools/uller/walk/film/render.py --width 960 --test 68 135 248 349
```

The numbered PNGs and terrain cache go to `tmp/uller-film/`. Set `--scratch`
to change that path. Clear `terrain.npy` after changing the runway geometry.
