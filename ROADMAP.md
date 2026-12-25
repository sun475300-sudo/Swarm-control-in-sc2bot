# 구현 상태와 남은 일

목표는 Medium AI 상대 승률 90% 이상과 AI Arena 출전입니다.

## 구현 상태

2026-12-25에 코드와 시험을 대조한 결과입니다. "구현"은 코드와 단위 시험이 있다는 뜻이고, 실제 경기에서 효과가 있는지는 확인하지 못했습니다.

| 분야 | 항목 | 상태 | 주요 파일 |
| --- | --- | --- | --- |
| 방어 | 일꾼 견제 대응, 드롭 대응, 프록시·올인 감지 | 구현 | `combat_manager.py`, `combat/base_defense.py`, `strategy_manager.py` |
| 방어 | 위협 단계에 따른 긴급 생산, 스파인 추가, 확장 중단 | 2026-12-25에 복구 | `defense_coordinator.py`, `blackboard.py` |
| 정찰 | 오버로드·저글링 순찰, 적 빌드 인식, 공중·은폐 경보 | 구현 | `scouting_system.py`, `intel_manager.py` |
| 경제 | 드론 목표 조절, 종족별 가스 시점, 라바 우선순위, 자원 과잉 방지 | 구현 | `economy_manager.py` |
| 전투 | 러커·뮤탈 마이크로, 진형, 다방면 공격, 전투 중 프레임 조절 | 구현 | `combat/`, `micro_controller.py` |
| 학습 | 난이도 자동 조정, 셀프플레이, 계층 강화학습 | 구현. 경기 효과 미확인 | `local_training/`, `difficulty_progression.py` |
| 학습 | 전투 마이크로에 강화학습 적용 | 꺼져 있음 (`use_rl_micro = False`) | `combat_manager.py` |
| 구조 | 매니저 등록 방식, 거리 캐시, 주기 상수 | 구현 | `core/`, `utils/` |
| 대회 | AI Arena 진입점과 업로드 ZIP | 구현. 대회 서버 접속 미확인 | `run.py`, `create_arena_package.py` |

## 이전 버전의 실제 경기 기록

2026년 3~5월에 PC에서 내장 AI와 치른 95경기입니다. 기록에 난이도가 없어 난이도별 승률은 알 수 없습니다.

| 상대 | 승 | 패 | 무 | 승률 |
| --- | ---: | ---: | ---: | ---: |
| 테란 | 8 | 36 | 0 | 18% |
| 프로토스 | 3 | 36 | 2 | 7% |
| 저그 | 6 | 4 | 0 | 60% |
| 합계 | 17 | 76 | 2 | 18% |

원본은 [정리 전 커밋](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/tree/c28015bba1dc650eb10dc48bb02cb3461ed8901f/data/games)의 `data/games/`와 `wicked_zerg_challenger/data/games/`에 있습니다. 당시 코드에서는 기지 앞 적 병력에 따른 위협 단계가 갱신되지 않았으므로, 지금 버전으로 다시 측정해야 합니다.

`local_training/data/difficulty_progression.json`의 0승 29패(프로토스 Medium)는 승리를 기록하지 못하던 오류가 있을 때 쌓인 값이라 승률로 볼 수 없습니다.

## 남은 일

1. **실제 경기로 다시 측정한다.** 종족별 Medium 한 경기씩 돌려 오류가 없는지 본 뒤, 종족별 30경기로 승률을 잰다. 실행 방법은 [README](README.md#실제-경기-검증)에 있다.
2. **긴급 방어가 지나치지 않은지 본다.** 복구한 위협 단계 때문에 저글링 긴급 생산과 스파인 건설이 너무 자주 일어나면 `config/unit_configs.py`의 `DefenseConfig` 기준값을 조정한다.
3. **패배한 경기를 분석한다.** 확장 시점, 드론 수, 남는 자원, 병력 손실, 프레임당 시간(대회 제한 320ms)을 본다.
4. **주문 유닛 담당을 하나로 정한다.** `bot_step_integration.py`가 `SpellcasterAutomation`을 불러오는데 실제 이름은 `SpellCasterAutomation`이다. 지금은 `spell_unit_manager.py`가 대신 움직인다. 이름을 고치면 두 모듈의 역할이 바뀌므로 경기로 비교하고 정한다.
5. **AI Arena에 올린다.** 현재 시즌의 맵과 규정을 확인하고 ZIP을 올린다. [이 통계 페이지](https://aiarena.net/competitions/stats/3116/overview/winsbytime)는 내용이 화면에서만 만들어져 자동으로 읽지 못했으므로, 어느 봇의 기록인지 직접 확인해야 한다.

장기 과제: Elite AI 승률 50%, 셀프플레이 학습, Rust 가속 확대, 군집 제어 알고리즘을 드론 관제 연구에 적용.

파일별 구현 지시가 적힌 예전 로드맵 전문은 [정리 전 커밋](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/blob/c28015bba1dc650eb10dc48bb02cb3461ed8901f/ROADMAP.md)에 있습니다.
