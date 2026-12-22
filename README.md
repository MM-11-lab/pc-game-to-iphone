# PC Game to iPhone

[English](README.en.md) · [安装](#安装) · [命令行](#命令行) · [真机检查](references/iphone.md)

一个 **Codex 技能**，帮你判断手里的 PC 游戏能否在 iPhone 上离线玩。它先看游戏用什么引擎，再检查手机上的播放器能不能读取剧本、图片和音频。适配成功后，电脑可以关机。

例如，一个 Windows 游戏目录里同时有 `AliceStart.ini`、`.ain` 和 `.afa`。这些文件提示它可能使用 AliceSoft System 4。可以让 iPhone 上支持本地网页的播放器加载兼容引擎，再由引擎读取游戏数据。这个仓库提供了用于试验的网页启动器。

**兼容性取决于具体游戏和播放器。** 本项目不运行 Windows EXE，不提供游戏、运行时、字体或存档。请只处理有权使用的资源。

## 安装

需要 Git、Python 3.10+ 和支持技能的 Codex。Python 工具只用标准库，也可独立运行。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/MM-11-lab/pc-game-to-iphone.git "$HOME/.agents/skills/pc-game-to-iphone"
```

在新对话里附上游戏目录或 ZIP，描述希望达到的效果。也可以点名调用。

> $pc-game-to-iphone 先检查这个游戏能不能在 iPhone 上离线玩。优先用我已有的播放器，暂时不要改动手机。

> 帮我做离线包，保留手机上的旧存档。先在电脑上试启动，真机能连上时再验证声音、画面和存读档。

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

## 许可

本项目代码与文档使用 [GPL-2.0-only](LICENSE)。AliceHub、xsystem4、字体和游戏内容各有其许可。本仓库不包含这些运行时和素材。生成目录供本地验证，公开分发前请逐项核对权利与许可要求。
