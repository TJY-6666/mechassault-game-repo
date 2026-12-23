# Owens · 初代资料卡

![Prima 第 16 页左栏的 Owens 原图](Prima-p16.jpg)

这张 202 × 152 的 JPEG 直接取自用户提供的 Prima 攻略 PDF 第 16 页左栏，原图对象编号 270。保留原方向、颜色和压缩数据。[单张前斜图](../concepts/README.md)已通过，[四张独立视图](../Hi3D/Review.html)已复检并用于[三维重建](../Hi3D/README.md)。

## 参数与冲突

| 项目 | Prima 攻略 | Xbox 随盒说明书 |
| --- | --- | --- |
| 位置 | [PDF 16 / 印刷 13 左栏及中栏上方][card] | [PDF 5 / 跨页标号 4 右上][manual] |
| 分类和机动 | 35 吨，速度 45，最大热量 107，冷却率 10 | Light BattleMech，35 吨，45 mph |
| 防护 | 图卡 Armor 2,946。[PDF 13 / 纸 10 总表][total]列总装甲 4,538。两数分别保留。 | 本卡未列装甲点数 |
| 进攻 | Machine Gun ×2、Crossbow SRM ×2 | 武器栏列 Machine Gun、Crossbow Missiles。说明文字另提 LRM，未列挂载数。 |
| 设备 | **Target Jamming**，正文也提到干扰与高速规避 | **Null Signature** |

机型配装优先沿用用户指定的攻略图卡。两种设备均保留来源记录，待具体游戏版本或能够识别机型的初代 HUD 佐证。[第 14 页图例][legend]说明攻略伤害和热量是连续开火十秒的组值。两挺 Machine Gun 为 1,400 和 73，两组 Crossbow SRM 为 1,000 和 125。不能将这组值当作单发数据。

- [说明书 PDF 8][weapons] 和攻略 PDF 10–11 都将 Crossbow 归为短程导弹，Javelin 归为远程导弹。说明书机型介绍里的 LRM 没有对应的武器栏条目。制作时保留两组 Crossbow，不增加 Javelin。[说明书 PDF 9][systems] 还说明升级会改变齐射弹数，不能用弹数反推开口数量。
- 说明书 PDF 8 左栏称 Machine Gun 不产热。攻略 PDF 4–5 写每发产热 1，PDF 13 总表和 16 图卡都列双机枪十秒产热 73。保留冲突，不据此增设散热结构。
- [攻略 PDF 12][special] 和说明书 PDF 9 分别介绍两套设备。Target Jamming 干扰敌方锁定，机体依然可见。Null Signature 隐蔽雷达信号，机体会随着开火或升温逐渐显形。下列第三关镜头中隐身的是前景玩家，不能用来判定敌方 Owens 的设备。

## 两次遭遇的实机对照

[查看 9 张关键帧，切换局部与全帧](../concepts/Review.html#footage)。按攻略地点、敌人出场顺序和双舱折腿轮廓识别机体。录像没有敌机名称，右下角武器栏仅对应玩家。两段画面均能看到中央舱顶部附近有黄白闪光，未能在某个开口连续辨清发射物离架。**Machine Gun 和 Crossbow SRM 的具体出口均待核。**

| 攻略与录像位置 | 关键帧 | 对制作的影响 |
| --- | --- | --- |
| 第二关 Suffer the Silence。[PDF 42][p42] 写明仅有一台敌方轻型机甲，[44][p44] 记载 Owens 从 3 号基地追入 2 号基地。[回看 16:31][film2] | [16:33.067](IA-59584.png) 可见两腿分开。[16:33.200](IA-59592.png) 可辨顶部凸起，[16:33.233](IA-59594.png) 顶部附近出现亮点，[16:33.300](IA-59598.png) 亮光扩大。 | 保留中央凸起和两侧外展舱。两机交火重叠，尚不能给凸起指定武器。 |
| 第三关 Friends Indeed。[PDF 47][p47] 左栏记述西桥遇到 Owens 和两辆坦克。取进城前的第一次遭遇，避开城北 Owens 与 Uller 同场的战斗。[回看 24:51][film3] | [24:53.167](IA-89590.png) 跨步，[24:53.300](IA-89598.png) 双腿在画面中靠拢。[24:53.333](IA-89600.png) 中央顶部附近出现亮点，[24:53.433](IA-89606.png) 扩大，[24:53.600](IA-89616.png) 与画面右侧方舱上沿重叠。 | 双腿在横移，双舱仍朝向玩家。绑定时给腿部行进与上身瞄准保留独立转动空间。无法从透视画面确定关节角度、绝对步幅或足底压力。 |

取帧来源为 Internet Archive 的 `xbox-mechassault-w` 条目、`xbox Mechassault w.mp4` 衍生文件，画面带 EightBitHD 水印。录像所用硬件和游戏修订号未核实。文件为 686 × 480、60 帧/秒，`IA-XXXXX.png` 以从零起算的视频帧号命名。保留完整 HUD 和水印。上表时间码取帧号除以 60、四舍五入到毫秒。按录像进度分别从 16:31 和 24:51 开始连续解码，另从各时间点前两秒独立解码，比对 9 张原帧的 RGB 像素一致。网页局部放大仅改变显示范围。以上均为查证画面，不用作四视图输入。

## 外形和下一步

- 两张具名图均显示橙色和暗色主甲、横向展开的高位双侧武器舱、紧凑中央机体、细长折腿和分趾足。先对比躯干宽高、舱位高度、折腿关节方向和足部支撑范围。仅有透视图，未给绝对尺寸与完整背面。
- 攻略可见两侧方舱各有三处黄色圆形细节。圆形细节的数目、实际发射器数量与出射位置分别记录。后续需要武器选择和连续发射画面才能指定射口。不要沿用 Uller 的骨骼布局或以 Hackman 的图卡替代 Owens。
- 其他录像检索入口有 [PDF 95][p95] 的两台 Owens 和 [PDF 107][p107] 中 Grinder 的第一台对手。要判定挂位仍需能分辨武器种类、朝向和发射物轨迹的连续画面。
- [对照页](../concepts/Review.html)可切换两本书的原图。侧背补绘、姿态和比例差异见[四视图复检记录](../Hi3D/README.md)。

[返回制作计划](../../../docs/PRODUCTION_PLAN.md) · [机甲图鉴](../../../docs/PRIMA_INDEX.md)

[card]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=16
[total]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=13
[legend]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=14
[manual]: https://archive.org/download/xboxmanual_MechAssault/MechAssault.pdf#page=5
[weapons]: https://archive.org/download/xboxmanual_MechAssault/MechAssault.pdf#page=8
[systems]: https://archive.org/download/xboxmanual_MechAssault/MechAssault.pdf#page=9
[special]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=12
[p42]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=42
[p44]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=44
[p47]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=47
[p95]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=95
[p107]: https://ogxbox.co.uk/media/com_eshop/attachments/Mech_Assault_Strategy_Guide_2004_Book.pdf#page=107
[film2]: https://archive.org/details/xbox-mechassault-w/xbox+Mechassault+w.mp4?start=991
[film3]: https://archive.org/details/xbox-mechassault-w/xbox+Mechassault+w.mp4?start=1491
