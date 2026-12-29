# 近景模型与对照预览

点击机体名称可查看截图、下载独立 GLB 和查阅运动检查记录。近景版单独保存，游戏模型与源贴图保留在原位置。

| 机体 | 动作数 | 检查帧数 | 新增三角面 | GLB 大小 |
|---|---:|---:|---:|---:|
| [Atlas](../../art/Atlas/Refined/README.md) | 16 | 1,045 | 36,140 | 50.1 MB |
| [Belial](../../art/Belial/Refined/README.md) | 19 | 1,189 | 29,908 | 52.9 MB |
| [Bowman](../../art/Bowman/Refined/README.md) | 19 | 1,186 | 38,072 | 53.1 MB |
| [Catapult](../../art/Catapult/Refined/README.md) | 19 | 1,188 | 36,620 | 50.1 MB |
| [Cougar](../../art/Cougar/Refined/README.md) | 19 | 1,195 | 34,436 | 50.4 MB |
| [Hackman](../../art/Hackman/Refined/README.md) | 16 | 1,045 | 17,288 | 48.7 MB |
| [Kit Fox](../../art/KitFox/Refined/README.md) | 1 | 61 | 31,120 | 102.7 MB |
| [Mad Cat](../../art/Mad%20Cat/Refined/README.md) | 16 | 1,045 | 38,540 | 53.1 MB |
| [Mad Dog](../../art/Mad%20Dog/Refined/README.md) | 16 | 1,045 | 26,604 | 48.4 MB |
| [Owens](../../art/Owens/Refined/README.md) | 16 | 1,045 | 13,460 | 50.5 MB |
| [Prometheus](../../art/Prometheus/Refined/README.md) | 16 | 1,045 | 33,524 | 49.1 MB |
| [Puma](../../art/Puma/Refined/README.md) | 19 | 1,193 | 34,488 | 51.1 MB |
| [Ragnarok](../../art/Ragnarok/Refined/README.md) | 16 | 1,045 | 41,644 | 49.5 MB |
| [Summoner](../../art/Summoner/Refined/README.md) | 19 | 1,180 | 29,940 | 49.7 MB |
| [Thor](../../art/Thor/Refined/README.md) | 19 | 1,183 | 30,916 | 51.1 MB |
| [Timber Wolf](../../art/Timber%20Wolf/Refined/README.md) | 16 | 1,045 | 45,108 | 51.3 MB |
| [Uller](../../art/Uller/Refined/README.md) | 18 | 1,098 | 24,072 | 53.1 MB |
| [Uziel](../../art/Uziel/Refined/README.md) | 19 | 1,190 | 34,204 | 53.2 MB |
| [Vulture](../../art/Vulture/Refined/README.md) | 16 | 1,045 | 35,960 | 53.4 MB |
| [Ymir](../../art/Ymir/Refined/README.md) | 16 | 1,045 | 43,488 | 49.5 MB |

检查帧数按导出的关键帧统计，另检验初始姿势。检查不覆盖所有插值时刻。

## 构建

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

模型轴向遵循 glTF。零件设计尺寸以千分之一模型单位计。新增件各自给出骨骼名、绑定空间顶点、三角面、法线及材质。构建时按材质合并并写入单关节权重。保留原始动作数据。下方列出的肩舱需要在装配前单独处理几何和挂点。新机体需要实测的安装位置和运动复检。

Ragnarok 的液压组件按原始关节定位，逐侧测量缸筒半径、活塞半径、销距和动作行程。运行检查时先合并共点或相接的附加件，检查各组是否接触所属原件，再做跨关节的三角面检查。

```bash
node tools/refine/viewer/gallery.mjs ./tmp/preview/refined
```

画廊从已构建的模型和截图生成。各机体页面放在站点根目录下的小写机体名路径中，空格替换为短横线，例如 `/ragnarok/refined/`。

和总览一起发布时，为单台预览构建命令加上 `--gallery`，左上角会显示「全部机甲」链接。独立发布时省略即可。

## 炮口、导弹舱与机械关节检查

[逐台记录](inspection.json)和[检查结果](inspection-results.json)对应 20 个精修模型。查阅每台的 `Refined/README.md` 可下载模型。下表的四台另有独立的 `Refined/LODs` 目录，保留原始 `Motion` 和贴图。表格顶部的新增面数只统计精修件，重切管壁产生的面数计入各自的基础模型。

| 机甲 | 修正部位 | 3D 预览路径 |
|---|---|---|
| [Vulture](../../art/Vulture/Refined/README.md) | 两座斜面舱、24 个水平导管和阶梯衬圈 | `/vulture/refined/?view=tower` 和 `?view=left` |
| [Uziel](../../art/Uziel/Refined/README.md) | 顶舱八孔内壁和底面 | `/uziel/refined/?view=tower` |
| [Cougar](../../art/Cougar/Refined/README.md) | 两膝销轴、轴套与小腿连接臂 | `/cougar/refined/?view=leg&clip=Walk+Backward&frame=46` |
| [Puma](../../art/Puma/Refined/README.md) | 两膝销轴、挡肩与小腿连接臂 | `/puma/refined/?view=leg&clip=Walk+Backward&frame=46` |

全机共测 322 处开口和凹槽，包括 Prometheus 的 20 个胸前椭圆槽。以绑定姿势测量中心深度和 16 个方位的净空。沿其余 302 处的中心轴检查绑定姿势和各动作关键帧前方的机体遮挡。这些是可见模型的几何检查，不能据此推断游戏中的武器分配或发射顺序。Mad Dog 的四处凸盖未计入开口。Kit Fox 没有动画骨架挂点，按三处局部管口坐标和原始刚体动画单独检查。

精修版 331 段动作共 21,113 个关键帧。精修件相交检查使用绑定姿势和关键帧，液压与转轴检查将相邻关键帧等分八段，另测 145,474 个帧间姿势。销轴与轴套有意保留转动间隙，检查同时验证轴向间隙和挡肩覆盖量。未覆盖跨动作混合、物理碰撞体或游戏运行时的弹道。

```bash
# 前两条使用安装了 bpy 的 Python。第二条检查 19 台机甲的 76 份动画 LOD。
python tools/refine/check_ports.py
python tools/refine/check_ports.py --lods
python tools/refine/check_joints.py --steps 8
python tools/refine/check_joints.py --steps 8 --lods Cougar Puma
python tools/refine/clearance.py Cougar "art/Cougar/Refined/LODs/Cougar-Motion-LOD3.glb"
# 构建各机甲预览后，可在同一站点的 /inspection/ 查看整机及各部位。
node tools/refine/viewer/inspection.mjs ./tmp/preview/inspection tools/refine/inspection.json
```

`check_ports.py` 输出的每个数对表示中心深度和采样得到的净空半径。Kit Fox 每单位为 0.01 glTF 单位，其余机甲每单位为 0.001 glTF 单位。关节距离直接用 glTF 单位。测量结果仅用于检查几何。

Vulture 和 Uziel 沿原始挂点轴线切削直孔，在斜面上使用斜切管口。新切面的 UV 采自对应管底。两者使用下节相同的 manifold3d 版本。Cougar、Puma 的四级游戏版使用同一组膝部枢轴，圆周分段分别为 32、24、20 和 16。下列命令将复现结果放在新目录。

```bash
python -m pip install manifold3d==3.5.5
out=$(mktemp -d)
for name in Vulture Uziel; do
    for i in 0 1 2 3; do
        file="$name-Motion-LOD$i.glb"
        python tools/refine/open_banks.py "art/$name/Motion/$file" "$out/$file"
    done
done
for name in Cougar Puma; do
    node tools/refine/build.mjs "$name" --linkage-lods "$out"
done
```

## 4×4 导弹舱

Mad Cat、Bowman 和 Timber Wolf 的精修版与新版四级动画模型均改为每舱 16 孔。Catapult 原有的两舱都已开齐 16 孔，直接使用原版四级动画模型。各机体的 `Motion` 和 `GameReady` 保留原始文件。精修版从原始 LOD0 在内存中重建两个内侧管口，沿用同排相邻管口的 UV 和材质，再安装衬圈。每个新挂点都跟随本侧肩舱。重建和验证这些机体需要同一版本的 manifold3d。

以下命令可将游戏版单独导出到空目录。仓库中已导出的版本位于各机体的 `Refined/LODs`。导出程序拒绝覆盖已有文件。

```bash
python -m pip install manifold3d==3.5.5
name='Mad Cat'
out=$(mktemp -d)
for i in 0 1 2 3; do
    file="$name-Motion-LOD$i.glb"
    python tools/refine/open_banks.py "art/$name/Motion/$file" "$out/$file"
done
python tools/refine/check_banks.py "art/$name/Refined/$name-Refined.glb" "$out"/*.glb
```

检查脚本按绑定姿势核对每侧的 16 个挂点和父关节。每孔用 25 条射线测量内部深度，用 12 个采样点检查外圈。Mad Cat 另测 32 个中心位置的红色贴图。

可在仓库根目录用 Bash 一次检查全部 20 个文件。生成左右舱近景页时，用各机体 `Refined` 目录下 920 × 770 像素的 `-tower.png` 和 `-left.png`。截图取待机第 1 帧，按驾驶员视角区分左右。先生成近景页，再生成总览，总览会自动显示导弹舱入口。

```bash
python tools/refine/check_banks.py \
    art/{Bowman,'Mad Cat','Timber Wolf',Catapult}/Refined/*-Refined.glb \
    art/{Bowman,'Mad Cat','Timber Wolf'}/Refined/LODs/*.glb \
    art/Catapult/Motion/Catapult-Motion-LOD*.glb
node tools/refine/viewer/banks.mjs ./tmp/preview/banks
node tools/refine/viewer/gallery.mjs ./tmp/preview/refined
```

## Kit Fox 的节点动画

Kit Fox 使用旧版 Walk 文件，16 个网格分别附着在运动节点上。构建会给局部网格追加零件，并为新法线贴图补全切线。原始三角面和运动轨迹保持不变。贴图使用 8K 底色和两张 4K 数据贴图。保留循环终点，可在时间轴上单独查看第 61 帧。

```bash
mkdir -p ./tmp
maps=$(mktemp -d -p ./tmp)
python tools/refine/surface/kitfox.py art/KitFox/Walk/KitFox-Walk.glb "$maps"
node tools/refine/build.mjs KitFox "$maps"
python tools/refine/verify.py KitFox
python tools/refine/clearance.py KitFox
node tools/refine/viewer/build.mjs KitFox ./tmp/preview/kitfox/refined --gallery
python tools/refine/viewer/check.py KitFox ./tmp/preview/kitfox/refined
```
