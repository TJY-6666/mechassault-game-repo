# Owens 静态母版

源文件为 `art/Owens/Hi3D/Owens-Hi3D.glb`。在仓库根目录使用带有 Blender 4.5.3 LTS Python 模块的解释器运行。命令行的第一步用普通 Python，需要 NumPy、SciPy 和 Pillow。

```sh
python -B tools/hi3d/inspect_glb.py art/Owens/Hi3D/Owens-Hi3D.glb
/workspace/.kf-blender/bin/python -B tools/owens/master/build.py --render
/workspace/.kf-blender/bin/python -B tools/owens/master/build.py --check
```

- 初次生成时把贴图打包进 Blender 工程，在临时目录重新打开核对，校验通过后才创建同名 `.blend`。已有母版只读复检。文件不匹配时保留工程并报告错误。
- 对照原始 GLB 检查坐标轴转换、三角面索引、每个面角的 UV、原图字节与材质连接。基础色为 sRGB。粗糙度取合图绿色通道，金属度取蓝色通道，均使用非颜色数据。无需重新编码贴图。
- `tmp/owens-master/` 内有 `report.json`、`textures/`、`Owens-Textures.zip` 和 `Owens-Hi3D.zip`。后者额外包含原始 GLB 与 Blender 母版。加 `--render` 会在此目录用工程的默认前斜视角输出 `Owens.png`。`--check` 只读检查工程、纹理、记录及两个压缩包。
- 支持 Hi3D 的单网格、单三角图元、连续存储、无变换、单套 UV 和内嵌 JPEG 或 PNG 贴图的静态原模。不能用于已拆件、动画或压缩网格。命令加 `--test-uller` 可读取 Uller 的原始 GLB，所有测试输出单独保存在 `tmp/owens-master/uller-test/`。

## 复用其他机体

对符合上述格式的单网格 GLB，在以下命令中替换机体名。未指定时保持 Owens 的旧路径和行为。每台的 Blender 母版及预览文件独立存放。原模与下载包均通过检查后再发布对应目录。

```sh
python tools/hi3d/inspect_glb.py art/Hackman/Hi3D/Hackman-Hi3D.glb
/workspace/.kf-blender/bin/python -B tools/owens/master/build.py --name Hackman --render
/workspace/.kf-blender/bin/python -B tools/owens/master/build.py --name Hackman --check
/workspace/.kf-blender/bin/python -B tools/owens/master/views.py --name Hackman
node tools/owens/static/build.mjs --name Hackman
python tools/owens/static/check.py --name Hackman
```
