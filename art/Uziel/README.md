# Uziel · 初代中型机甲

[精修版与对比预览](Refined/README.md) · [修正版游戏模型](Refined/README.md#修正版游戏模型)

[动作与工程](Motion/README.md) · [有声样片](Motion/Uziel-Motion.mp4) · [四级游戏模型](GameReady/README.md) · [机械拆件](Mechanical/README.md) · [第四关实机对照](Research/index.html)

![Uziel 行走](Motion/Uziel-Motion.png)

## 来源与范围

用户上传的 Prima 攻略 PDF 第 17 页中栏标为 50 吨、速度 35，装备 PPC ×2、Machine Gun、Crossbow SRM、Jump Jets 和 AMS。第四关可见双臂同时蓄能。机枪和导弹的准确出口仍需核实。装甲数值和说明书的设备差异见[资料卡](Research/README.md)。后盖、双喷口、顶筒孔数和液压结构含补绘。武器伤害、雷达和引擎逻辑另排。

| 环节 | 文件与记录 |
| --- | --- |
| 图像 | [前斜图](concepts/README.md)、[四张独立视图](Hi3D/Review.html) |
| 重建 | [Hi3D 参数与报价](Hi3D/README.md)及[积分记录](Hi3D/receipt.json)。唯一任务 `5562f4fa96514c7ea4bde3e1eb4a421b` 成功，实扣 45 积分，任务后余额 540 |
| 原件 | [Blender](Hi3D/Uziel-Hi3D.blend)、[未压缩 GLB](Hi3D/Uziel-Hi3D.glb)、[Meshopt GLB](Hi3D/Uziel-Meshopt.glb)。保留原始重建瑕疵用于对照 |
| 机构 | [48 个封闭件](Mechanical/README.md)。修正反向腿、重复足掌和错位臂炮。按两膝、两踝分设四套液压。双臂、三根短管、顶部八孔和喷口共 15 个挂点 |
| 游戏版 | [各级 PBR](GameReady/README.md)从 99,350 面到 9,638 面，29 个可动组及独立[碰撞代理](GameReady/Collision/Uziel-Collision.glb) |
| 动作 | [可编辑工程](Motion/Uziel-Motion.blend)、四级动画 GLB、64 个关节、19 段动作和 40.53 秒有声样片。网页与样片显示蓄能和喷流 |
| 测试 | [导出检查](Motion/checks.json)、[复现步骤](Motion/README.md#复现)、[离线包校验清单](Motion/SHA256SUMS) |

静态原件和修模拆件的预览分别为 Uziel-360.html 和 Uziel-Mechanical.html。解压 Uziel-Motion.zip 后双击 Inspect.html 查看动作，MP4 可单独播放。
