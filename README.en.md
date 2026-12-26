# StarCraft II Zerg AI Bot (Swarm Control)

[한국어](README.md) | **English**

[![Tests](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml/badge.svg)](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml)

A program that **plays StarCraft II by itself**. It plays the Zerg race: it scouts, grows its economy, builds an army and fights.

## How does it work?

![How the bot plays](docs/images/how-it-works-en.svg)

StarCraft II is a strategy game in which you gather resources, build bases and armies, and defeat your opponent.
This bot was made to study **swarm control**: directing dozens or hundreds of units at once. The bot is called `WickedZergBotPro`.

The goals are to win at least 90% of games against the built-in Medium AI, and to enter [AI Arena](https://aiarena.net), a competition between bots.

## Current status

- The latest automated test results are in the [Korean README](README.md#현재-상태), which is updated daily. The same data is in [readiness.json](data/reports/readiness.json).
- The win rate of the current version has not been measured yet.
- Match records of an older version and the remaining work are in [ROADMAP.md](ROADMAP.md) (Korean).

## Getting started

You need [Git](https://git-scm.com/downloads) and [Python 3.11](https://www.python.org/downloads/). **Steps 1 to 3 work without the game.**

### 1. Download

```bash
git clone https://github.com/sun475300-sudo/Swarm-control-in-sc2bot.git
cd Swarm-control-in-sc2bot
```

### 2. Install

**Windows (PowerShell)**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

**Mac, Linux**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

### 3. Check the installation

```bash
python -m pytest
```

It worked if the last line shows `passed` and no `failed`.

### 4. Watch one game

Install StarCraft II, get the maps from [Blizzard's page](https://github.com/Blizzard/s2client-proto#downloads) and put them in the `Maps` folder of the game.

```bash
cd wicked_zerg_challenger
python run_single_game.py --map AbyssalReefLE --enemy-race Terran --difficulty Easy
```

On Windows the game folder is found automatically. If it is not found, or on another system, set the `SC2PATH` environment variable to the game folder.

## Measuring the win rate

This plays several games in a row. With `--dry-run` it only prints the plan and does not start the game. Run it from the top folder of the repository.

```bash
python wicked_zerg_challenger/run_mass_test.py --opponent Terran --difficulty Medium --games 10 --min-win-rate 90 --output data/reports/medium-terran.json --dry-run
```

| Option | Meaning |
|---|---|
| `--opponent` | Enemy race: `Terran`, `Protoss` or `Zerg` |
| `--games` | Number of games |
| `--min-win-rate` | Win rate needed to pass (0 to 100). Ties do not count as wins. |
| `--max-game-time` | Limit per game in in-game seconds. Default 1800 |
| `--maps` | Map names, separated by commas |
| `--replay-dir` | Folder for saving replays |

## Building the competition file

```bash
python create_arena_package.py --output-dir dist --name WickedZergBotPro_Arena.zip --no-open
```

This creates the ZIP file for AI Arena in the `dist` folder. Connecting to the competition server has not been tested yet.

## Folders

| Location | Contents |
|---|---|
| [`wicked_zerg_challenger/`](wicked_zerg_challenger/) | The bot: scouting, economy and combat |
| [`wicked_zerg_challenger/local_training/`](wicked_zerg_challenger/local_training/) | Training code. It also holds production and economy code used during games, so do not delete it. |
| [`wicked_zerg_challenger/tests/`](wicked_zerg_challenger/tests/), [`tests/`](tests/) | Automated tests. Put new bot tests in the first folder and repository tool tests in the second. |
| [`rust_accel/`](rust_accel/) | Optional speed-up. The bot runs without it. |
| [`run.py`](run.py), [`ladderbots.json`](ladderbots.json) | Files AI Arena uses to start the bot |
| [`scripts/`](scripts/), [`data/`](data/) | Tools and results for the daily status update |
| [`docs/`](docs/) | Handover notes and archive guide (Korean) |

## License

[Apache License 2.0](LICENSE)
