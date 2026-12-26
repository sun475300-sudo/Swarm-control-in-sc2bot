# 스타크래프트 II 저그 AI 봇 (Swarm Control)

**한국어** | [English](README.en.md)

[![자동 시험](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml/badge.svg)](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml)

사람 대신 **스타크래프트 II를 스스로 플레이하는 프로그램**입니다. 저그 종족으로 정찰하고, 일꾼을 늘리고, 병력을 만들어 싸웁니다.

## 어떻게 동작하나요?

![봇이 게임을 하는 순서](docs/images/how-it-works-ko.svg)

스타크래프트 II는 자원을 모아 기지와 병력을 만들고 상대를 이기는 전략 게임입니다.
이 봇은 유닛 수십, 수백 기를 한꺼번에 다루는 **군집 제어**를 연구하려고 만들었습니다. 봇 이름은 `WickedZergBotPro`입니다.

목표는 게임에 들어 있는 AI의 보통(Medium) 난이도를 상대로 90% 이상 이기고, 봇끼리 겨루는 대회 [AI Arena](https://aiarena.net)에 나가는 것입니다.

## 현재 상태

<!-- VERIFIED-STATUS:START -->

검증 시각: 2026-12-26T16:52:55.500822+00:00 · 소스: `63e887ee4aac`

| 검증 항목 | 결과 |
|:---|:---|
| 봇·도구 테스트 | 1199 통과 / 0 실패 / 0 오류 / 0 건너뜀 (총 1199) |
| 실제 SC2 경기 | 미검증 — 실제 경기 결과가 제공되지 않았습니다 |

단위 테스트 통과와 실제 경기 승률은 별도 결과입니다. 대회 승리를 보장하지 않습니다.

<!-- VERIFIED-STATUS:END -->

현재 버전의 승률은 아직 재지 않았습니다. 이전 버전의 경기 기록과 남은 일은 [ROADMAP.md](ROADMAP.md)에 있습니다.

## 시작하기

준비물은 [Git](https://git-scm.com/downloads)과 [Python 3.11](https://www.python.org/downloads/)입니다. **게임이 없어도 3번까지 할 수 있습니다.**

### 1. 내려받기

```bash
git clone https://github.com/sun475300-sudo/Swarm-control-in-sc2bot.git
cd Swarm-control-in-sc2bot
```

### 2. 필요한 프로그램 설치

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

### 3. 잘 설치됐는지 확인

```bash
python -m pytest
```

마지막 줄에 `passed`만 보이고 `failed`가 없으면 정상입니다.

### 4. 경기 한 판 보기

스타크래프트 II를 설치하고, [Blizzard 안내](https://github.com/Blizzard/s2client-proto#downloads)에서 맵을 받아 게임 폴더의 `Maps`에 넣습니다.

```bash
cd wicked_zerg_challenger
python run_single_game.py --map AbyssalReefLE --enemy-race Terran --difficulty Easy
```

Windows에서는 게임 폴더를 자동으로 찾습니다. 찾지 못하거나 다른 운영체제를 쓴다면 환경 변수 `SC2PATH`에 게임 폴더 위치를 넣어 주세요.

## 실제 경기 검증

여러 경기를 이어서 하고 승률을 잽니다. 먼저 `--dry-run`을 붙여 실행하면 게임을 켜지 않고 계획만 보여 줍니다. 저장소 최상위 폴더에서 한 줄로 입력합니다.

```bash
python wicked_zerg_challenger/run_mass_test.py --opponent Terran --difficulty Medium --games 10 --min-win-rate 90 --output data/reports/medium-terran.json --dry-run
```

| 옵션 | 뜻 |
|---|---|
| `--opponent` | 상대 종족: `Terran`, `Protoss`, `Zerg` |
| `--games` | 경기 수 |
| `--min-win-rate` | 통과 기준 승률(0~100). 무승부는 승리로 세지 않습니다. |
| `--max-game-time` | 한 경기의 게임 속 제한 시간(초). 기본값 1800 |
| `--maps` | 쓸 맵 이름. 쉼표로 구분 |
| `--replay-dir` | 경기 다시 보기 파일을 저장할 폴더 |

## 대회용 파일 만들기

```bash
python create_arena_package.py --output-dir dist --name WickedZergBotPro_Arena.zip --no-open
```

`dist` 폴더에 AI Arena에 올릴 ZIP 파일이 생깁니다. 대회 서버에 실제로 접속되는지는 아직 확인하지 못했습니다.

## 폴더 안내

| 위치 | 내용 |
|---|---|
| [`wicked_zerg_challenger/`](wicked_zerg_challenger/) | 봇 본체. 정찰, 경제, 전투 코드 |
| [`wicked_zerg_challenger/local_training/`](wicked_zerg_challenger/local_training/) | 학습 코드. 경기 중에 쓰는 생산·경제 코드도 있어 지우면 안 됩니다. |
| [`wicked_zerg_challenger/tests/`](wicked_zerg_challenger/tests/), [`tests/`](tests/) | 자동 시험. 새 시험은 봇이면 앞쪽, 저장소 관리 도구면 뒤쪽에 넣습니다. |
| [`rust_accel/`](rust_accel/) | 계산을 빠르게 하는 선택 기능. 없어도 봇은 실행됩니다. |
| [`run.py`](run.py), [`ladderbots.json`](ladderbots.json) | AI Arena가 봇을 시작할 때 쓰는 파일 |
| [`scripts/`](scripts/), [`data/`](data/) | 위의 "현재 상태"를 매일 갱신하는 도구와 결과 |
| [`docs/`](docs/) | [인수인계](docs/handover-claude-code.md), [지운 파일과 옛 브랜치 찾기](docs/BRANCH_POLICY.md) |

"현재 상태"는 매일 오전 3시(한국 시간)에 [자동 시험](.github/workflows/core-readiness.yml)이 모두 통과하면 갱신됩니다. 직접 고치지 마세요.

## 라이선스

[Apache License 2.0](LICENSE)
