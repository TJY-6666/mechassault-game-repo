# Uller · 机械拆件高模

[Blender 4.5.3 工程](Uller-Mechanical.blend) · [分层 GLB](Uller-Mechanical.glb) · [组装](renders/Uller.png) · [拆件](renders/exploded.png) · [试姿](renders/pose.png) · [原始母版](../Hi3D/README.md)

![Uller 拆件与关节](renders/exploded.png)

## 本轮修形

用户已通过 Uller 的整体外形，制作依据为上传攻略第 15 页中栏及已确认的四张图。原始 Hi3D 工程和 GLB 未改动。

- [左臂近景](renders/port.png)保留竖舱、上口与下方安装座，移除误生成的长管，补上带内孔、收边和暗色孔底的短口。上下口前端在 Blender 的 Y 坐标约为 −0.10945 和 −0.11113。右臂长管前端仍为 −0.30989。左右按驾驶员视角。待有发射画面或逐口标注的资料后再指定武器类型。
- [肩塔近景](renders/plate.png)显示两座肩塔后端采用封闭蓝色背板、斜角金属边框和四角紧固件。保留[正面](renders/front.png)两组格栅及[背面](renders/back.png)中央散热口。板面复用原始蓝漆纹理区域，边框、紧固件和内孔为依据参考图补建的结构细节。
- 清理原始网格中脱离主体的 218 面和 442 面碎片。保留反折腿、[足趾与小腿护板](renders/left.png)。沿切口插值原有 UV，使用独立材质封闭内部。两张 8192 × 8192 JPEG 的 SHA-256 与源 GLB 一致。

## 拆件与转轴

49 个独立网格，按父子关系刚性装配，共 2,014,326 个三角面。其中 23 件源于原始表面，11 件为修形新增的短口、两块板和八个紧固件，15 件为内部轴件及悬挂连接件。保留原始单位与中心位置，未设定实际机体高度。Blender 中 +X 为机体左侧、−Y 为前、+Z 为上。

| 部位 | 对象与操作 |
| --- | --- |
| 腰与驾驶舱 | 根对象 Pelvis。转动 Chassis 的局部 Z 可带动 Canopy、双肩塔和两条手臂。Canopy 是座舱上盖，前窗下部留在机身。 |
| 肩塔 | Tower.L、Tower.R 各带 Backplate 和四个 Bolt，保持与 Chassis 刚性连接。 |
| 肩与臂舱 | Shoulder 沿局部 X 俯仰，带动 Link 和 Pod。上下口 Upper、Lower 各自有原点，Port.L 随 Lower.L 移动。 |
| 腿与脚 | Pelvis → Thigh → Shin → Ankle → Foot。大腿包含髋外壳，小腿保留整体护板。大腿、小腿、踝座分别绕髋、膝、踝的局部 X 旋转。脚掌随踝座转动。 |
| 连接件 | Turntable、ShoulderAxle、HipAxle、KneeAxle、AnkleAxle、FootMount、PodPin、Rod。轴件随上一级部件移动，切面处有搭接，暂未做液压行程约束。 |

旋转中心按高模两侧轴承分别估计。通过重新打开 Blender 检查 49 件的边界、绕序、体积与零面积面，23 个外壳各自连通。试姿使用腰转 −12°、左右肩 −19° / 9°、左右髋 −14° / 12°、左右膝 16° / −9°、左右踝 −2° / −3°。这是离地检查姿势。尚未验证全行程干涉、脚底接地或行走，未做骨架绑定、碰撞体和 LOD。下一阶段需另存游戏版，复核切面与板面 UV、原有拉伸、关节间隙及烘焙。

## 交互检查

在仓库根目录用 Node.js 24 执行 `npm ci`，再运行 `node art/Uller/Mechanical/viewer.mjs`。浏览器打开同目录输出的 `Inspect.html`。按 A 组装、E 拆件、P 试姿。按 R 对照参考图，2–5 切换前左右后，C 灰模，W 线框，F 全屏。拆件模式展开主要装配层级，紧固件等随安装件运动。拖动、缩放与模式切换不会修改工程。

如需 HTTP 静态服务，可将空输出目录作为脚本的第一个参数。以下命令将在 `tmp/uller` 输出网页、16 个模型分块和四张参考图。仅在端口空闲时启动。

```sh
node art/Uller/Mechanical/viewer.mjs tmp/uller
python3 -m http.server 3000 --bind 0.0.0.0 --directory tmp/uller
```

## 复建与校验

在工作副本执行，脚本将重写该副本的拆件工程、GLB 和渲染。切割脚本需要 NumPy、SciPy、Shapely 和 Triangle，装配与渲染使用 Blender 4.5.3 的 Python。缓存保存在本目录的 cache 子目录。为避免覆盖手工编辑，先备份已修改的副本。

```sh
python3 -m pip install -r tools/uller/requirements.txt
python3 tools/uller/separate.py
blender -b --factory-startup --python-exit-code 1 -P tools/uller/assemble.py
blender -b --factory-startup --python-exit-code 1 -P tools/uller/review.py
node art/Uller/Mechanical/validate.mjs
```

`VIEWS` 环境变量指定以空格分隔的渲染视图。设为空字符串时仅检查 Blender 文件。完整图集用 `Uller front left back pose exploded port plate`。GLB 测试检查两张 PBR 贴图、对象父子关系、三角面数量与左右臂口前端位置。
