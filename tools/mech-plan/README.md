# 初代机甲交付索引

在仓库根目录运行。生成只需 Python 3 标准库，无须联网。

```sh
python tools/mech-plan/build.py
python tools/mech-plan/check.py
```

第二条命令是浏览器复检，需要 Python 的 Playwright 和 Chromium。默认使用 `/usr/bin/chromium`，可用环境变量 `CHROMIUM` 指定浏览器路径。测试无需启动服务器。

- `tmp/mech-plan/index.html` 可放在预览站点的 `/progress.html`。Uller 动作预览使用 `/`。新机体的交付记录指向仓库内的 HTML 时，站点需另行提供对应路径，例如 Owens 的 `/owens/`，Mad Dog 的 `/mad-dog/`。当记录指向 `Hi3D/Review.html` 时，使用对应机体的 `views/` 子目录，例如 [Owens 四视图](../../art/Owens/Hi3D/README.md)使用 `/owens/views/`。交付记录按制作顺序列出，主按钮打开最后登记的预览，下面的分阶段入口保留前斜图、四视图、原模、拆件、四级模型等已发布预览。存在实机帧页面时，另设实机入口并核对 reference/。Fit/README.md 指向机体的 fit/，Hi3D 下的原始 GLB 指向 360/。Mechanical、GameReady、Motion 下的 README.md 分别指向 mechanical/、lod/、motion/。
- `tmp/mech-plan/MechAssault-Progress.html` 可单独保存，双击即可查看全部攻略图卡和进度。离线版省略需要服务器的预览链接。

## 更新与核对

1. 修改 [生产队列](../../docs/MECH_GOAL.md)，保留表头和两位序号。首页聚焦第一台尚未交付的机体。仅在复检通过并补上交付链接后，将当前阶段写作“已交付”。
2. [攻略索引](../../docs/PRIMA_INDEX.md) 提供分类、吨位和配装。[图卡清单](../../docs/review/roster/mapping.json) 保存用户上传的 Prima 攻略中原始 JPEG 的页码、栏位、PDF 对象号和 SHA-256。Owens 和 Uller 引用原有图卡。构建时核对名称、顺序、分类、页码和图片摘要。
3. [预算](budget.json)记录同价任务的已确认上限及参数。每台一次，原上限 765 积分，用户补充最后一台 Ymir 的 45 积分后累计上限为 810 积分。每次核对任务与实际扣费后，先在对应机体的记录中登记任务编号和实扣，再将 [credits.json](credits.json) 中该机体的累计实扣更新为非负整数。键与生产队列的英文机名一致，缺项计零。排除已有的 Kit Fox 和 Uller。报价和未扣费的授权不计入。
4. 重新执行上述命令。生成文件是静态快照，发布后另行打开真实预览链接，核验所指文件。

生产队列中的 [Ymir 轮廓测量](../../art/Ymir/Research/measurements.json)对应站点的 `/ymir/compare/`。先部署 Ymir 和 Ragnarok 的四视图，确保两机的拆件渲染和 Ymir 原模渲染已生成，再运行 `python tools/ymir/measure.py --site /workspace/uller-preview`。轮廓对照是辅助入口，交付后主入口为动作库。

## 批次复检

在构建离线预览和动作包后，可用下列命令检查生产队列全部十八台。省略 `--count` 时检查标记为已交付的全部机体。默认读取 tmp/ 的 ZIP。可用 `--archives` 指向实际交付目录。未提供 `--site` 时只查文件。

```sh
python tools/mech-plan/deliveries.py --count 18 --archives /workspace --site http://127.0.0.1:3000/
```

复核原始图、原模和工程摘要，检查四级文件、八向轮廓、碰撞体、跳喷适用性、动作采样、文档相对链接和压缩包成员。指定站点时，逐一访问图卡对照、四图、母版、拆件、LOD 和动作页面。该检查与逐台 WebGL 测试分别进行。

在机体验收通过后，将其零件数、活动组数、凸包数和挂点数加入 [roster.mjs](roster.mjs)。运行 `npm test` 会核对该清单与生产队列的交付顺序，并逐台检查静态和动画导出。预览构建 `npm run lod` 和 `npm run motion` 使用同一清单。

指定 `--site` 还会检查预览内容。逐台核对原始 GLB、拆件 GLB、LOD 页面六个模型、动画近景 GLB 和有声样片的分段清单，逐段通过 HTTP 读回并与仓库原件逐字节比较。站点仅返回 HTML 或仍引用旧版时检查会失败。测试用本机端口，避免重新下载外网文件。

## 单笔实扣未返回时

余额差与报价不一致时，记录任务、源文件哈希、报价、余额和空的单笔实扣字段，见 [Ymir 的待核记录](../../art/Ymir/Hi3D/billing-review.json)。索引按全额报价预留预算，计入实扣的仍只有 credits.json 中核实过的金额。不得重发该机体的订单。取得平台明细后核对记录，再同时解除预留和登记实际费用。
