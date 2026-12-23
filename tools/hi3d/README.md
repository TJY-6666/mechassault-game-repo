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
