# 高模检查与闭合切割

以下工具均在本地运行，不登录账号、上传素材或创建任务。命令从仓库根目录执行。

```sh
node tools/hi3d/preflight.mjs art/Owens/Hi3D
python tools/hi3d/test_inspect_glb.py
python tools/hi3d/inspect_glb.py art/Owens/Hi3D/Owens-Hi3D.glb
python tools/hi3d/test_shells.py
```

- Node.js 24 按 inputs.json 检验原图大小、格式、摘要和表单往返顺序。打印的积分来自本地快照。提交前另查 MCP 的实时价格和既有任务。
- 原模检查依赖 NumPy、SciPy、Pillow。仅支持默认场景无节点变换的未压缩三角网格，单套 UV 和内嵌贴图。按精确位置合并接缝，以公共边统计连通壳体，报告边界、非流形边和绕序冲突。足部由全局中线及底部 1% 高度估计，须另核实碎片与朝向。
- 拆件另需 Shapely 与 Triangle，版本见 [Uller 依赖](../uller/requirements.txt)。surface.py 按摘要读取单图元母版，转换到 Blender 轴，采用千分之一母版单位。shells.py 按切面或曲面分别插值相邻面角的 UV，支持内孔和不同的切面材质。保存前检查重复有向边、反边配对和正体积。存在独立碎片时另作判断。
- test_shells.py 使用带孔轴套检查内孔、曲面接口和 UV 接缝。抽出共享函数后将 Uller 切件输出到全新的临时目录，23 个外壳的顶点、三角索引、逐角 UV 与材质数组均与原缓存逐项一致。测试未写入 Uller 工程。

## 同价预算复核

`python tools/hi3d/test_quote_check.py` 可离线复测预算边界、重复计费、过期报价、配置和机体不符等情况。使用 Python 3.11 或更高版本。

`python tools/hi3d/quote_check.py 机体名 临时报价文件` 读取服务返回的 estimated_points、available_points、can_submit、expires_at 和 parameters，并核对队列、原图、已登记扣费和剩余预算。仅传入这些字段，保持文件在仓库外。无需传入报价 ID 或文件令牌。检查本身不会提交任务，提交前还需核对服务端任务和本地提交记录。遇到不明确的提交结果，应查询原任务。

## 制作图和母版投影的外轮廓

`python tools/hi3d/compare_views.py art/Hackman/Hi3D` 对比浅色背景的四视图和 renders 里有透明通道的四张正交渲染。按暗部估算脚底与机体范围，按背景亮度分离参考图前景。两套二值区域均填充内部封闭间隙，按高度等比归一化、左右居中，计算轮廓交并比和相对参考面积的缺失与多出比例。明亮边缘、接地阴影会影响估算。该检查只衡量外轮廓，射口、活塞、材质和关节仍需另检。

## 服务端压缩副本

`node tools/hi3d/unpack_meshopt.mjs art/Hackman/Hi3D/Hackman-Meshopt.glb tmp/hackman-expanded.glb` 只用于对照服务端的量化副本。输出文件须为新路径。使用 Three.js 附带的 MeshoptDecoder 解码单网格、单套 UV、无骨架的 Hi3D 副本，并将节点缩放和平移还原到浮点位置。原始 JPEG 字节不变。解码无法恢复量化前的精度。用 inspect_glb.py 核对解码文件，生产母版优先取同一任务的未压缩 GLB。

## 已完成的任务与实扣核对

Uziel 起，在本机用下载收据、已登记的任务号、报价快照和原始 GLB 做交叉核验。平台未返回实际费用字段时，按同次生成前后余额之差登记。若期间有其他收支导致数值不符，停止写入并核对平台记录。

```sh
python tools/hi3d/receipt.py Uziel /workspace/uziel-receipt.json
python tools/hi3d/receipt.py Uziel /workspace/uziel-receipt.json --record
```

第一条只读，第二条在本地写入精简收据及积分表。重复运行不会累计扣款。两条命令均无网络操作。原始下载地址和授权信息不入库。

## 取回已扣费的原任务

`preflight.mjs` 会核对同组四图的大小、摘要、尺寸和顺序，支持前期的方图和已提交的 1122 × 1402 竖图。显示的是存档费用，不能代替实时核价。

下载地址失效时，保留原任务。先查询该编号的输出，如服务端仍返回过期链接，可由账户持有人取回原文件。在仓库外保留下载原件。以下检查只读，不访问网络。

```sh
python tools/hi3d/recover.py Summoner ec8d75538ccb42f78c0b857f1c04713a /workspace/Summoner-Hi3D.glb
python tools/hi3d/test_recover.py
```

也可传入仅含一个 GLB 的 ZIP。脚本会检查已登记的 charge.json、原始四视图、报价参数、模型重复、单图元 UV 和内嵌基础色、金属粗糙度贴图。若需要解包到新的仓库外目录，可附加 `--stage /workspace/review-summoner`。暂存状态固定为 pending_review，不能用作下载收据。它不能从没有标识的模型推断任务编号。

核对文件确实来自原任务，再比对母版渲染和四视图。确认后记录实际文件的长度和摘要，并用 receipt.py 核查和存档。已计入账本的原任务不重复计费。

## 大文件从本地传回

优先直接传入完整 GLB。若单个附件大小受限，可在存有模型的电脑上打开 [GLB 分片页](split_glb.html)。选择原件后，依次保存每份不超过 24 MiB 的分片，保留自动生成的文件名，并将整组一起传入。页面在本地计算原件的 SHA-256，分片时不需要联网。每个文件名都记录完整摘要、序号和总数。

在云环境中把同组分片放入单独目录，再执行以下命令。输出路径应指向仓库外的新文件。

```sh
python tools/hi3d/join_glb.py /workspace/recovered.glb /workspace/parts/*.bin
python tools/hi3d/test_join_glb.py
```

接收端按序号重组，不依赖附件顺序。检查数量、长度、GLB 头与整份文件的摘要，拒绝缺片、重复、混组、损坏及覆盖已有文件。重组不会解码压缩网格、修改贴图或登记费用。随后仍要用上面的母版检查和四视图复核来确认机型。
