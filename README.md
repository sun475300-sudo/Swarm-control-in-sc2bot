# WickedZergBotPro

**StarCraft II 저그 AI 봇.** 정찰·경제·생산·전투를 맡는 매니저 36개가 공용 상태(Blackboard)를 보고 함께 움직입니다.

[![Bot CI](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml/badge.svg)](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions/workflows/core-readiness.yml)

[빠른 시작](#빠른-시작) · [실제 경기](#실제-경기) · [AI Arena 패키지](#ai-arena-패키지) · [구조](#구조) · [남은 일](ROADMAP.md)

## 검증 상태

<!-- VERIFIED-STATUS:START -->

검증 시각: 2026-12-25T09:16:08.238469+00:00 · 소스: `53fdcd66166a`

| 검증 항목 | 결과 |
|:---|:---|
| 봇·도구 테스트 | 1333 통과 / 0 실패 / 0 오류 / 0 건너뜀 (총 1333) |
| 실제 SC2 경기 | 미검증 — 실제 경기 결과가 제공되지 않았습니다 |

단위 테스트 통과와 실제 경기 승률은 별도 결과입니다. 대회 승리를 보장하지 않습니다.

<!-- VERIFIED-STATUS:END -->

목표는 **Medium AI 상대 승률 90% 이상과 AI Arena 출전**이며 아직 달성하지 못했습니다. 이전 버전의 실제 경기 기록은 [ROADMAP](ROADMAP.md#이전-버전의-실제-경기-기록)에 있습니다.

## 빠른 시작

Python 3.11을 권장합니다. 시험은 SC2 없이 실행됩니다.

```bash
git clone https://github.com/sun475300-sudo/Swarm-control-in-sc2bot.git
cd Swarm-control-in-sc2bot
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest
```

## 실제 경기

StarCraft II와 맵을 먼저 설치합니다. Windows는 Battle.net, Linux는 [Blizzard 공식 패키지](https://github.com/Blizzard/s2client-proto#downloads)를 씁니다. 맵은 설치 폴더의 `Maps/`에 두고, 설치 위치가 기본값과 다르면 환경 변수 `SC2PATH`로 지정합니다.

```bash
cd wicked_zerg_challenger

# 한 경기
python run_single_game.py --enemy-race Terran --difficulty Medium

# 승률 측정: 먼저 --dry-run으로 계획을 보고, 빼고 실행한다
python run_mass_test.py --opponent Terran --difficulty Medium --games 30 \
  --maps AbyssalReefLE,AscensiontoAiurLE,OdysseyLE \
  --min-win-rate 90 --output ../data/reports/medium-terran.json --dry-run
```

- `--min-win-rate`는 0~100 사이의 백분율이고, 무승부는 승리로 세지 않습니다.
- `--max-game-time`은 게임 안의 시간(초)이며 기본값은 1800입니다.
- 경기 오류나 승률 미달은 실패 종료 코드로 끝납니다.
- `data/reports/medium-terran.json`을 커밋하면 다음 자동 점검 때 위 검증 상태 표에 실제 승률이 표시됩니다.

`run_training_loop.py`는 결과에 따라 난이도를 올리며 반복하고, `run_with_training.py`는 강화학습을 켜고 반복합니다.

## AI Arena 패키지

```bash
python create_arena_package.py --output-dir dist --name WickedZergBotPro_Arena.zip --no-open
```

[AI Arena](https://aiarena.net)에 종족 Zerg, 종류 Python으로 올립니다. 같은 ZIP이 CI의 `arena-bot-package` 결과물에도 있습니다.

## 구조

```mermaid
flowchart LR
    SC2[StarCraft II / burnysc2] --> Loop[BotStepIntegrator]
    Loop --> Intel[정찰 · Intel]
    Intel --> State[Blackboard]
    State --> Strategy[전략 · 빌드오더]
    Strategy --> Economy[드론 · 자원 · 확장]
    Strategy --> Combat[전투 · 마이크로 · 방어]
    Economy --> SC2
    Combat --> SC2
```

| 경로 | 역할 |
| --- | --- |
| [`run.py`](run.py), [`ladderbots.json`](ladderbots.json) | AI Arena 진입점과 봇 정보 |
| [`wicked_zerg_challenger/`](wicked_zerg_challenger/) | 봇 본체. `wicked_zerg_bot_pro_impl.py`가 시작점, `bot_step_integration.py`가 매 프레임 실행 순서 |
| [`wicked_zerg_challenger/core/`](wicked_zerg_challenger/core/) | 매니저 등록과 생성 |
| [`wicked_zerg_challenger/combat/`](wicked_zerg_challenger/combat/) | 유닛별 마이크로, 진형, 견제, 기지 방어 |
| [`wicked_zerg_challenger/local_training/`](wicked_zerg_challenger/local_training/) | 생산 보조와 강화학습. 경기에도 쓰이므로 지우면 안 됩니다 |
| [`rust_accel/`](rust_accel/) | 선택 사항인 Rust 가속. 없으면 파이썬으로 계산합니다 |
| [`scripts/`](scripts/) | CI 점검, 상태 갱신, 래더 기록 도구 |

## 자동 점검

`main`에 올릴 때, PR을 열 때, 그리고 매일 03:00(한국 시간)에 [`core-readiness.yml`](.github/workflows/core-readiness.yml)이 문법 오류 검사, 전체 시험, 대회용 ZIP 생성을 실행합니다. 모두 통과하면 이 페이지의 검증 상태 표와 `data/reports/readiness.json`만 갱신해 커밋합니다.

## 문서

- [ROADMAP](ROADMAP.md): 구현 상태, 이전 경기 기록, 남은 일
- [브랜치와 보관 기록](docs/BRANCH_POLICY.md): 정리 전 파일과 옛 브랜치를 되살리는 방법
- [Claude Code 인수인계](docs/handover-claude-code.md)
