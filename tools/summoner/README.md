# Summoner 动作预检

用带 bpy 4.5.3 和 NumPy 的独立 Python 运行 `python tools/summoner/reference_rig.py`。脚本会清空当前 Blender 会话，只在独立进程运行。输出位于 `tmp/summoner-reference/`。它不读取登录信息、调用 Hi3D 或写入交付目录。

## 测量与假设

- 依据[攻略资料](../../art/Summoner/Research/README.md)和[建模四视图](../../art/Summoner/Hi3D/Review.html)。前视图取身高中线横坐标 561、顶端 24、足底 1346，右视图取向前横坐标增大、顶端 35、足底 1335。分别按高度归一化。用前视图定位侧向间距和高度，用右视图估计前后深度。
- 预设 40 件，24 个需赋权的部件组。驾驶员左前臂单孔，右前臂双孔。肩筒九孔、双喷口和三个前臂管口共 14 个定位点。临时轴心、膝后销位、四点近似足底、抬升时间和关节行程均属试算。射口未指定武器名。
- 检查 55 个导出关节及独立足部控制。用实际 Blender 约束求解每段动作，与解析解、落脚高度、销轴间距和缸杆方向交叉核对。动作中右臂、肩筒、左臂分别于第 14、23、32 帧达到抬升峰值，首帧计为 0。

## 参考骨架检查

19 个动作合成 1,206 帧，30 fps，40.20 秒。复开工程后对比全部 1,207 个采样时刻，包含结束点。见[本次结果](reference.json)。缸杆销间距为初始距离的 86.44% 至 102.93%。位置误差以归一化机体高度为单位。

此处的参考骨架没有装甲网格。收到原模型后，已从[实际网格](../../art/Summoner/Hi3D/README.md)重新测量轴心、液压销位、足掌和喷口。整机由 [separate.py](separate.py) 拆分，[ports.py](ports.py) 保留肩筒外圈并重建九个凹孔。查看[安装检查](../../art/Summoner/Mechanical/fit.json)和[四档开口测量](../../art/Summoner/GameReady/apertures.json)。

## 直接预览参考骨架

先运行上面的参考骨架脚本，再使用同一个 Python 依次执行 `python tools/summoner/faceplates.py`、`python tools/summoner/plate_lods.py` 和 `python tools/summoner/ram_fit.py`。最后执行 `node tools/summoner/preview.mjs`，生成 `tmp/summoner-reference/index.html`。部署到 `/summoner/kinematics/`，四视图位于相邻的 `/summoner/views/`。离线时把网页另存为 `Summoner-Reference.html`，把 `Summoner-Views.html` 放在同一目录即可打开对照。

可旋转、缩放、选择完整回放或任一动作，拖动进度条、逐帧检查或减速。橙色圆点标示两处后喷口，右下角可选三个[试装端盖](../../art/Summoner/Fit/README.md)的跟随特写，也可以在同一姿态下切换高模与四级 LOD。显示的左右百分比是当前上下销距离相对待机初始帧的比值。回放时视点跟随根节点在水平面上的移动，地面网格相应反向移动。


在预览地址末尾加 `#hydraulics` 可直接打开[左膝液压试装](../../art/Summoner/Fit/README.md#膝部液压试装)，以半速回放重落地。选择右膝可切换到另一侧。“剖开缸筒”只剖切外壳，剖面跟随视角旋转。青色表示活塞杆套入深度占内腔深度的比例。点斜视、正面或侧面即可返回整机参考骨架。面数为三个端盖与八个液压件的合计。
