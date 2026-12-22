<picture>
  <source media="(max-width: 600px)" srcset="assets/banner-zh-mobile.jpg">
  <img src="assets/banner-zh.jpg" width="100%" alt="PC Game to iPhone · 用 Codex 适配原本打不开的游戏">
</picture>

[English](README.en.md) · [安装](#安装) · [命令行](#命令行) · [真机检查](references/iphone.md)

## iPhone 上的模拟器打不开这款 PC 游戏，怎么办？

**用 Codex 和这个 Skill，你可以把一些模拟器原本打不开的 PC 游戏，适配成能在 iPhone 上离线玩的版本。** 适配成功后，电脑可以关机。

### 我们怎样用 RPGViewer 跑通了 System 4 游戏

我们手里的这款 Windows 游戏用的是 System 4。RPGViewer 无法直接读取它的剧本，却能打开本地网页。这个功能给了我们另一条路。

1. **找出游戏引擎。** Codex 根据 `AliceStart.ini`、`.ain` 和 `.afa` 确认这款游戏使用 AliceSoft System 4。
2. **让播放器用上兼容引擎。** Codex 把能读取原剧本的 xsystem4 网页版和游戏数据打成离线包。RPGViewer 打开包里的 `index.html`，引擎在手机上按需加载剧情、图片和声音。
3. **在真机上解决问题。** 第一次试跑有画面却听不到音乐。加入「有声进入」后，真机能听到音乐、推进对白，也能保存和读取进度。

我们把这次的做法整理成了 Skill，也把网页启动器做成了[可复用模板](scripts/system4_shell.py)。目前适用于**部分 System 4 游戏**。其他游戏要看能否找到兼容引擎、所需插件是否可用。工具不会直接运行 Windows EXE。

<picture>
  <source media="(max-width: 600px)" srcset="assets/guide-zh-mobile.png">
  <img src="assets/guide-zh.png" width="100%" alt="播放器示例：RPGViewer、RenpyReader、XP3Player。移植流程：识别引擎、用兼容引擎打包、在真机验证。">
</picture>

<sub>插画为原创示意。图标仅用于识别第三方播放器，各归原权利人所有。项目不附带游戏、模拟器、运行时、字体或存档。请只使用有权处理的资源。</sub>

## 安装

需要 Git、Python 3.10+ 和支持技能的 Codex。Python 工具只用标准库，也可独立运行。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/MM-11-lab/pc-game-to-iphone.git "$HOME/.agents/skills/pc-game-to-iphone"
```

在新对话里附上游戏目录或 ZIP，描述希望达到的效果。也可以点名调用。

> $pc-game-to-iphone 这个游戏我手机上的模拟器打不开。帮我查一下它用的引擎，试着做成能在 iPhone 上离线玩的版本。优先用我已有的播放器，保留旧存档，做好后验证音画和存读档。

已装同名技能时先比较版本，避免覆盖个人修改。参见 [Codex 技能目录说明](https://learn.chatgpt.com/docs/build-skills)。

## 支持范围

| 功能 | 能做到什么 |
|---|---|
| 识别引擎 | 通过文件名提示 RPG Maker、Ren’Py、KiriKiri、AliceSoft、Unity 和网页入口等候选。可以在一个包里找出多款游戏。 |
| 资源处理 | 将精选资源切成最多 2 MiB 的分块，按清单校验顺序、长度与 SHA-256。 |
| System 4 网页模板 | 配合另备的 AliceHub 网页运行环境，生成可测试的本地目录。支持触控、右键、媒体播放入口和独立快存。 |
| 安装与验收 | 提供文件共享、保护旧档和音画排查流程。手机传输与真机操作需要相应设备和权限。 |

**识别出引擎不代表能运行。** 目前自动生成启动页的模板只适用于部分 System 4 游戏。其他引擎按 [适配指南](references/engines.md) 分别验证。

## 命令行

在本项目目录执行。输入、运行时与生成物放在仓库之外。扫描只读取文件名，不执行游戏。

```sh
cd "$HOME/.agents/skills/pc-game-to-iphone"
python3 scripts/game_files.py scan "$HOME/Downloads/game.zip"
```

制作 System 4 测试目录前，准备可信的 [AliceHub WebAssembly 构建](https://github.com/TomorrowX6/AliceHub) 和单独整理的资源目录。按原作修改分辨率、编码、标题和存档标识。

```sh
python3 scripts/system4_shell.py "$HOME/dist-web" "$HOME/staged" "$HOME/offline-test" \
  --key example_game_01 --title "Demo" --size 1024x768 --encoding auto
python3 scripts/game_files.py verify "$HOME/offline-test"
```

将生成目录整体放入兼容的本地网页播放器，入口为 `index.html`。不要只复制入口文件。首次测试使用独立存档标识，更新同一款游戏时保持原标识和存储环境。

如果只需要资源分块，可以单独执行下列命令。它会打包输入目录里的全部文件，请先移走存档和私人文件。

```sh
python3 scripts/game_files.py pack "$HOME/staged" "$HOME/data-only"
python3 scripts/game_files.py verify "$HOME/data-only"
```

## 验证与反馈

```sh
python3 -m unittest discover -s tests -v
```

自动测试使用临时生成的数据。实际适配还需验证离线冷启动、播放语音、切到后台再返回、保存后彻底退出并重新读档。详见 [真机与存档清单](references/iphone.md)。

反馈时请提供引擎、播放器版本、操作步骤和脱敏后的错误信息。不要附游戏包、存档、密码、设备标识或个人路径。

## 贡献者

| 贡献者 | 贡献 |
| --- | --- |
| [MM-11-lab](https://github.com/MM-11-lab) | 发起项目，提出离线游玩的需求，在 iPhone 真机上测试并反馈问题。 |
| [OpenAI Codex](https://github.com/codex)（AI 编程助手） | 协助设计移植方案，编写打包工具和网页启动器，参与测试与故障排查。 |

## 许可

本项目代码与文档使用 [GPL-2.0-only](LICENSE)。AliceHub、xsystem4、字体和游戏内容各有其许可。本仓库不包含这些运行时和素材。生成目录供本地验证，公开分发前请逐项核对权利与许可要求。
