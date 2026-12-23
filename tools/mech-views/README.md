# 图卡与前斜图、四张建模视图

以下命令从仓库根目录运行。图卡按进度索引的映射读取并核验原始摘要。每台使用自己的 Review.html，分别说明能从图卡确认的特征、遮挡处的补绘和未证实的射口。

```sh
python tools/mech-views/preview.py Hackman
python tools/mech-views/compare.py Hackman
python tools/mech-views/check.py Hackman
```

网页使用 tmp/hackman-concept/index.html，子目录 views 使用 tmp/hackman-views/ 下的内容。相邻进度入口为 ../progress.html。离线使用 tmp/Hackman-Concept.html 和 tmp/Hackman-Views.html。四图 ZIP 只含正背左右原始 PNG，未混入攻略图和前斜图。检查程序依赖 Playwright 和 Chromium。
