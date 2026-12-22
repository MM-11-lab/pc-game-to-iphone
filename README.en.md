# PC Game to iPhone

[中文](README.md) · [Skill instructions](SKILL.md) · [Device checklist](references/iphone.md)

A Codex skill and standalone Python tools for assessing whether a PC game can run offline on an iPhone. The scanner looks for engine files. The skill then checks which compatible player could read the game data and how to test it on a phone.

For example, a folder containing `AliceStart.ini`, an AIN script and AFA archives may use AliceSoft System 4. A local web player can host a compatible WebAssembly engine that reads those files. This project supplies a launcher for testing that approach. It cannot execute Windows programs or convert arbitrary games.

## Install

Use Git and Python 3.10 or newer. The CLI uses only the standard library. To install as a [Codex skill](https://learn.chatgpt.com/docs/build-skills), run the following in a POSIX shell. Check for an existing installation first if you keep local changes.

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/MM-11-lab/pc-game-to-iphone.git "$HOME/.agents/skills/pc-game-to-iphone"
cd "$HOME/.agents/skills/pc-game-to-iphone"
```

Attach a game folder or ZIP to a new conversation and try this prompt.

> $pc-game-to-iphone Check whether this game can run offline on my iPhone. Prefer my existing apps. Explain the evidence before changing any files on the phone.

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

## License and reports

Code and documentation are licensed under [GPL-2.0-only](LICENSE). The project ships no games, fonts, save data or engine binaries. Third-party components retain their own licenses. Check rights and distribution requirements separately before sharing generated folders.

When reporting an issue, include the engine, player version, steps and redacted errors. Omit game files, saves, passwords, personal paths and device identifiers.
