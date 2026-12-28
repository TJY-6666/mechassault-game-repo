# 近景模型与对照预览

在仓库根目录运行。使用 Node.js、项目内的 Three.js 和 esbuild、Python 3.11+、NumPy、SciPy、Pillow、支持 OpenMP 的 g++、bpy 4.5、Playwright 和 Chromium。碰撞检查可使用安装了 bpy 的单独 Python 环境。

生成贴图时选择空的输出目录。每次构建只写入所选机甲的 Refined 目录。下面的命令以 Ymir 为例。

```bash
name=Ymir
mkdir -p ./tmp
maps=$(mktemp -d -p ./tmp)
python tools/refine/surface/bake.py "art/$name/Motion/$name-Motion-LOD0.glb" "$maps"
node tools/refine/build.mjs "$name" "$maps"
python tools/refine/verify.py "$name"
python tools/refine/clearance.py "$name"
node tools/refine/viewer/build.mjs "$name" "./tmp/preview/ymir/refined"
python tools/refine/viewer/check.py "$name" "./tmp/preview/ymir/refined"
```

将预览目录作为静态站点发布。页面按 4,000,000 字节分块读取 GLB，原版只在首次切换时下载。测试可传入完整网页地址，也可设置 CAPTURE 为目标截图目录。下载测试会对照本地两份 GLB 的 SHA-256。

模型轴向遵循 glTF。零件设计尺寸以千分之一模型单位计。新增件各自给出骨骼名、绑定空间顶点、三角面、法线及材质。构建时按材质合并并写入单关节权重。原始顶点和动作数据直接复制。新机体需要实测的安装位置和运动复检。

Ragnarok 的液压组件按原始关节定位，逐侧测量缸筒半径、活塞半径、销距和动作行程。运行检查时先合并共点或相接的附加件，检查各组是否接触所属原件，再做跨关节的三角面检查。

```bash
node tools/refine/viewer/gallery.mjs ./tmp/preview/refined
```

画廊从已构建的模型和截图生成。各机体页面放在站点根目录下的小写机体名路径中，空格替换为短横线，例如 `/ragnarok/refined/`。

和总览一起发布时，为单台预览构建命令加上 `--gallery`，左上角会显示「全部机甲」链接。独立发布时省略即可。
