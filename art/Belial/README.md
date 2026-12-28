# Belial · 初代中型机甲

[精修版与对比预览](Refined/README.md)

[动作与工程](Motion/README.md) · [有声样片](Motion/Belial-Motion.mp4) · [四级游戏模型](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [第五关实机对照](Research/index.html)

![Belial 行走](Motion/Belial-Motion.png)

## 来源与范围

用户上传的 Prima 攻略 PDF 第 17 页右栏与第五关简报列出 50 吨、速度 35 mph、Gauss Rifle ×2、Pulse Laser、Crossbow SRM 和 Jump Jets，取消 AMS。按攻略大图修正右臂下方管口、顶部两侧短管和后跟。双臂各布置一门高斯炮为基于装备与外形的判断。脉冲激光、导弹的具体出口与跳喷口的数量仍待核实。见[攻略图卡和第五关截图](Research/README.md)。本次只制作机体与联动预览。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)、[四张独立视图](Hi3D/Review.html) |
| 重建 | [Hi3D 参数与报价](Hi3D/README.md)及[积分记录](Hi3D/receipt.json)。唯一任务 `bdec801c7b7d43f997a181df3e278df8` 成功，实扣 45 积分，任务后余额 495 |
| 原件 | [Blender](Hi3D/Belial-Hi3D.blend)、[未压缩 GLB](Hi3D/Belial-Hi3D.glb)、[Meshopt GLB](Hi3D/Belial-Meshopt.glb)。保留原始重建瑕疵用于对照 |
| 机构 | [49 个封闭件](Mechanical/README.md)。修复多余关节和脚趾，分离炮管与套筒。按两膝、两踝分设四套液压。双臂、三根短管、顶部六孔和喷口共 12 个挂点 |
| 游戏版 | [各级 PBR](GameReady/README.md)从 99,622 面到 9,880 面，30 个可动组及独立[碰撞代理](GameReady/Collision/Belial-Collision.glb) |
| 动作 | [可编辑工程](Motion/Belial-Motion.blend)、四级动画 GLB、62 个关节、19 段动作和 40.5 秒有声样片。网页与样片显示炮口闪光和跳喷 |
| 测试 | [导出检查](Motion/checks.json)、[复现步骤](Motion/README.md#复现)、[离线包校验清单](Motion/SHA256SUMS) |

静态原件和修模拆件的预览分别为 Belial-360.html 和 Belial-Mechanical.html。解压 Belial-Motion.zip 后双击 Inspect.html 查看动作，MP4 可单独播放。
