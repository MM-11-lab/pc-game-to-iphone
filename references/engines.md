# 从文件线索选择运行方式

| 同一游戏目录的线索 | 下一步 |
|---|---|
| index.html、js/rpg_core.js 或 js/rmmz_core.js、data/System.json | 检查 RPG Maker MV/MZ 的网页入口，常在 www 下。先检查插件是否依赖 Node、NW.js、原生窗口或本机文件 API。检查音频格式、中文文件名和资源大小写。 |
| Game.ini、RGSS 资源 | 先辨认 XP、VX 或 VX Ace，单独核对播放器支持的代际。不可直接套用 MV/MZ 的网页方案。 |
| game 下的 .rpyc、.rpa，配套 renpy 目录 | 优先核对 RenpyReader 对项目版本、Python 依赖与扩展的支持。 |
| .xp3 与启动脚本 | 核对 XP3Player、KiriKiri 版本及自定义插件。 |
| System39.ini、.ald | 走旧版 AliceSoft 引擎评估，勿套 System 4 模板。 |
| AliceStart.ini、.ain、.afa | 评估 xsystem4。检查启动配置、剧本编码、字体、外部函数、影片与音频支持。 |
| UnityPlayer.dll、同名 _Data 或其他原生引擎 | 找可用移植版、兼容运行时或用户拥有的可导出工程。改扩展名不能替代引擎。 |

播放器名称只是候选。核对设备实际安装情况、可用地区、版本与导入能力。网页入口可能仅是说明书。

## 用本地网页承载 System 4

支持 H5 的播放器可以打开本地网页。网页再启动 xsystem4.wasm，由兼容引擎读取游戏资源。先核对具体作品的外部函数、脚本编码、字体与影片支持。早期能看到标题的运行时也可能缺少后续剧情所需的接口。追踪首个实际出错的调用，避免跳过未知函数。

### 准备运行环境

从可信来源取得 [AliceHub](https://github.com/TomorrowX6/AliceHub) 编译好的 WebAssembly 网页版并解压到单独目录，或按上游 [构建脚本](https://github.com/TomorrowX6/AliceHub/blob/7e20d804017e79b6b34009cffeeef705330d4ee8/cmake/wasm/build.sh) 生成 dist-web。参考网页接口版本为 7e20d804017e79b6b34009cffeeef705330d4ee8。只运行审查过的代码。模板只检查布局和 WASM 文件头，不验证来源、签名或接口版本。

运行环境目录顶层应有 js、engines 和 assets。需要 xsystem4.js、xsystem4.wasm、MTLc3m.ttf 及 CJK 字体，详见脚本中的 REQUIRED 和 CJK。保持上游与字体许可文件完整。此仓库不分发这些依赖。

### 制作测试目录

在项目以外整理单独的资源目录。根目录放 AliceStart.ini 和一个主 .ain，保留所需 .afa、.ex、.fnl、影片及着色器的原始相对路径。排除安装器、DLL、其他游戏、说明网页和存档。只对有权使用的数据执行下列示例。目录、标识、原生尺寸与编码按作品修改。

```sh
python3 scripts/system4_shell.py ../dist-web ../staged ../offline-test \
  --key example_01 --title "Demo" --size 1024x768 --encoding auto
python3 scripts/game_files.py verify ../offline-test
```

- 编码可选 auto、sjis、gbk、utf8。按对白和文件名验证。应用和游戏的逻辑尺寸需相符。每款游戏使用独立且稳定的 key，更新时不要更换。工具只写入全新目录，入口最后生成。中断后检查未完成的输出，换新目录重试。
- 只需资源包时用 `python3 scripts/game_files.py pack ../staged ../data-only`。它读取整个输入目录，不筛选隐私文件。每块最多 2 MiB，生成 files.json 和 files/，不含播放器。加载器按偏移取块，最多缓存十块。修改块大小时需同步修改打包器、校验器与网页读取逻辑。
- 校验 ZIP 时，找出网页实际加载的清单。例如网页加载 Game/lang/files.json 而分块相对 Game 时，用 `python3 scripts/game_files.py verify ../offline.zip --manifest Game/lang/files.json --root Game`。校验清单内的分块、长度和 SHA-256。不能据此证明源文件齐全、运行时覆盖正确或每条剧情可达。
- 初测可用临时回环地址服务。生产环境依赖本地模块、fetch、WebAssembly、WebGL、Web Audio 和 IndexedDB 支持。把完整目录放入已授权的兼容播放器后关闭开发服务器，断开电脑再冷启动。只在用户同意时变更联网状态。
