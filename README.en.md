<picture>
  <source media="(max-width: 600px)" srcset="assets/banner-en-mobile.jpg">
  <img src="assets/banner-en.jpg" width="100%" alt="PC Game to iPhone · Bring more PC games to iOS with Codex">
</picture>

[中文](README.md) · [Install](#install) · [Skill instructions](SKILL.md) · [Device checklist](references/iphone.md)

## What if your iPhone player can't open a PC game?

**Codex and this skill can adapt some unsupported PC games for offline play in an app you already have.** Once the game runs locally on your iPhone, you can turn off your computer.

### How we got one Windows game running

RPGViewer couldn't read the game's scripts directly. It could, however, open a local web page. That gave us a way to run a compatible engine inside the same app.

1. **Identify the engine.** The combination of `AliceStart.ini`, an AIN script and AFA archives pointed to AliceSoft System 4.
2. **Package a compatible runtime.** Codex paired the web build of xsystem4 with the original game data and a local launcher. RPGViewer opened `index.html`, and the engine loaded scripts, artwork and audio on demand.
3. **Test on a real iPhone.** The first build showed the game but produced no audible music. We added a media playback option and confirmed that music, dialogue progression, saving and loading worked on the phone.

This project turns that workflow into a [reusable launcher builder](scripts/system4_shell.py) for **some System 4 games**. Other games depend on the availability of a compatible engine and the plugins they use. The tools do not run Windows executables.

<picture>
  <source media="(max-width: 600px)" srcset="assets/guide-en-mobile.png">
  <img src="assets/guide-en.png" width="100%" alt="Example players include RPGViewer, RenpyReader and XP3Player. Identify the engine, adapt the game and test on a phone.">
</picture>

<sub>The artwork is illustrative. App icons identify third-party players and belong to their respective owners. No games, runtime binaries, fonts or saves are included. Only use resources you have permission to handle.</sub>

## Install

Use Git and Python 3.10 or newer. The CLI uses only the standard library. To install as a [Codex skill](https://learn.chatgpt.com/docs/build-skills), run the following in a POSIX shell. Check for an existing installation first if you keep local changes.

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/MM-11-lab/pc-game-to-iphone.git "$HOME/.agents/skills/pc-game-to-iphone"
cd "$HOME/.agents/skills/pc-game-to-iphone"
```

Attach a game folder or ZIP to a new conversation and try this prompt.

> $pc-game-to-iphone My iPhone player can't open this game. Identify its engine and try adapting it for offline play with my existing apps. Preserve my saves and test sound, graphics, saving and loading.

The skill instructions and launcher controls are in Chinese. You can ask Codex to respond in English.

## Scan and verify

```sh
python3 scripts/game_files.py scan "$HOME/Downloads/game.zip"
python3 -m unittest discover -s tests -v
```

The scanner reads names without running game code. It recognizes clues for RPG Maker, Ren’Py, KiriKiri, AliceSoft, Unity and web entry points. Detection alone does not establish compatibility. Only some System 4 games have a launcher template here.

To chunk files for a compatible reader, run the following on a curated directory. Every file in that directory is included. Keep saves, personal files and outputs outside the repository.

```sh
python3 scripts/game_files.py pack "$HOME/staged" "$HOME/data-only"
python3 scripts/game_files.py verify "$HOME/data-only"
```

This produces a manifest and 2 MiB chunks. Verification checks lengths and SHA-256 against the manifest. It cannot detect an asset missing from the original selection.

## Build a System 4 test folder

1. Supply a trusted [AliceHub](https://github.com/TomorrowX6/AliceHub) WebAssembly distribution, or build its [dist-web directory](https://github.com/TomorrowX6/AliceHub/blob/7e20d804017e79b6b34009cffeeef705330d4ee8/cmake/wasm/build.sh). The linked revision is the reference for the web API. The runtime folder must contain `js/`, `engines/` and `assets/fonts/`. See `REQUIRED` and `CJK` in the builder. Verify the runtime source yourself. Layout and WASM header checks cannot establish trust.
2. Stage only game data you are authorized to use. Keep one main AIN and AliceStart.ini at the root and preserve paths for archives, fonts, shaders and movies. Exclude saves and installers.
3. Choose a unique stable save key, native resolution and encoding (`auto`, `gbk`, `sjis` or `utf8`). Use a fresh output folder.

```sh
python3 scripts/system4_shell.py "$HOME/dist-web" "$HOME/staged" "$HOME/offline-test" \
  --key example_game_01 --title "Demo" --size 1024x768 --encoding auto
python3 scripts/game_files.py verify "$HOME/offline-test"
```

Copy the complete folder to an authorized local player supporting JavaScript modules, fetch, WASM, WebGL, Web Audio and IndexedDB. Open `index.html`. Tap **有声进入** for media playback or **普通进入** for standard playback. The **•••** menu exposes quick save and load. Back up existing saves and test in a separate namespace before updating anything.

Confirm a cold start away from the computer, audible speech and music, touch input, background recovery and a full quit followed by loading a manual save. The included tests use synthetic files. Hardware validation requires a real device.

## Contributors

| Contributor | Contribution |
| --- | --- |
| [MM-11-lab](https://github.com/MM-11-lab) | Started the project, defined the goal of offline play, and tested the game on an iPhone to identify issues. |
| [OpenAI Codex](https://github.com/codex) (AI coding assistant) | Helped design the port, write the packaging tools and web launcher, run tests, and troubleshoot issues. |

## License and reports

Code and documentation are licensed under [GPL-2.0-only](LICENSE). The project ships no games, fonts, save data or engine binaries. Third-party components retain their own licenses. Check rights and distribution requirements separately before sharing generated folders.

When reporting an issue, include the engine, player version, steps and redacted errors. Omit game files, saves, passwords, personal paths and device identifiers.
