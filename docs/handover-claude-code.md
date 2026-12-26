# Claude Code 인수인계

**2026-12-25 기준.** 다른 세션이 이 저장소의 작업을 이어받을 때 읽는 문서입니다. 아래 "남은 일"을 모두 끝내면 이 파일을 지우세요.

## 시작하기 전에

**PC에서 이 저장소 폴더로 JARVIS를 실행하고 있다면 먼저 확인하세요.** JARVIS 파일(`start_jarvis_safe.py`, `JARVIS_CLEAN_START.bat` 등)이 `main`에서 빠졌기 때문에, 그 폴더에서 `git pull`을 하면 실행 파일이 사라집니다. 윈도우 시작 프로그램이 이 폴더를 가리키면 [project-jarvis](https://github.com/sun475300-sudo/project-jarvis) 폴더로 먼저 바꾸거나, 봇 작업은 새 폴더에 따로 내려받아서 하세요.

```sh
git clone https://github.com/sun475300-sudo/Swarm-control-in-sc2bot.git && cd Swarm-control-in-sc2bot
python -m venv .venv && source .venv/bin/activate      # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest                                       # 약 1분, 1,199개 통과가 기준
```

`main`에는 매일 03:00에 자동 점검이 상태 표를 커밋합니다. 올리기 직전에 `git fetch`로 확인하고, 강제 푸시는 하지 마세요.

## 끝난 일

- 봇이 쓰지 않는 파일 2,458개를 지우고 모든 브랜치의 내용을 `main`에 합쳤습니다. 되살리는 방법은 [브랜치와 보관 기록](BRANCH_POLICY.md)에 있습니다.
- CI 네 개를 [`core-readiness.yml`](../.github/workflows/core-readiness.yml) 하나로 줄였습니다. 지운 세 개 중 하나는 `main`에서 계속 실패하고 있었고, 하나는 GitHub가 비활성화한 상태였습니다.
- 고친 결함:

| 증상 | 원인 |
| --- | --- |
| 기지가 공격받아도 저글링·퀸 긴급 생산, 스파인 추가, 확장 중단이 동작하지 않음 | 세 파일이 없는 모듈(`game_state_blackboard`)을 불러와 위협 단계가 갱신되지 않음 |
| 위의 연결을 살리면 정찰 일꾼이나 대군주 하나로도 비상이 걸림 | 공격하지 못하는 유닛을 세고, 두 기지 사이의 적을 두 번 셈 |
| 비상 상태가 30초 제한을 넘어 계속됨 | 제한 시간이 지나 낮춘 단계를 다음 프레임에 다시 올림 |
| 한 번 공격받은 기지는 끝까지 공격받는 중으로 남음 | 공격받은 기지 목록을 지우지 않음 |
| 학습 루프가 이겨도 패배로 기록 | 경기 결과를 `Race.Zerg`와 비교 |
| 빌드 선택과 커리큘럼이 유닛·난이도 형식을 쓰지 못함 | `Race`, `Difficulty`를 없는 모듈에서 불러옴 |
| 경기 종료 처리에서 오류가 나면 두 번째 오류가 겹침 | 함수 안에서 `traceback`을 다시 불러와 앞쪽에서 쓸 수 없음 |
| 자동 리플레이 학습이 성공했다고 표시하지만 배우는 것이 없음 | 없는 메서드를 호출. 기능째 삭제 |

## 남은 일

순서대로 하면 됩니다. 2~4번은 StarCraft II가 설치된 PC에서만 할 수 있습니다.

1. **합친 브랜치를 지우고, 정리 전 상태에 태그를 단다.** 이전 세션은 브랜치를 지우거나 태그를 올릴 수 없는 환경이었습니다. 첫 명령은 `main`에 모두 들어 있는 브랜치만 골라 지웁니다.
   ```sh
   git fetch --prune origin
   git branch -r --merged origin/main --format='%(refname:lstrip=3)' | grep -vx -e main -e HEAD | xargs -r git push origin --delete
   git tag -a pre-cleanup-20261225 c28015bba1dc650eb10dc48bb02cb3461ed8901f -m "정리 전 상태"
   git push origin pre-cleanup-20261225
   ```
2. **실제 경기로 확인한다.** 이번 수정은 단위 시험으로만 확인했습니다. 종족별로 한 경기씩 돌려 오류가 없는지 보고, 저글링 긴급 생산과 스파인 건설이 지나치게 잦지 않은지 봅니다. 기준값은 `config/unit_configs.py`의 `DefenseConfig`에 있습니다.
   ```sh
   cd wicked_zerg_challenger
   python run_single_game.py --enemy-race Terran --difficulty Medium
   python run_single_game.py --enemy-race Protoss --difficulty Medium
   python run_single_game.py --enemy-race Zerg --difficulty Medium
   ```
3. **종족별 30경기로 승률을 잰다.** 명령은 [README](../README.md#실제-경기-검증)에 있습니다. 결과를 `data/reports/medium-terran.json`으로 커밋하면 README의 상태 표에 표시됩니다.
4. **주문 유닛 담당을 정한다.** `bot_step_integration.py`가 `SpellcasterAutomation`을 불러오지만 실제 이름은 `SpellCasterAutomation`입니다. 고치면 지금 쓰이는 `spell_unit_manager.py`가 멈추므로, 두 방식을 같은 조건으로 비교한 뒤 하나만 남기세요.
5. **없는 모듈을 부르는 코드를 정리한다.** `wicked_zerg_challenger/tests/test_imports_resolve.py`의 `KNOWN_MISSING`에 목록이 있습니다. 없어도 경기는 진행됩니다. 하나씩 없애면서 목록에서도 지우세요.
6. **CodeQL 설정에서 JavaScript를 뺀다.** 자바스크립트 파일이 없어져 GitHub의 코드 검사 중 이 항목만 실패합니다. 저장소 Settings → Code security → CodeQL analysis → Edit에서 언어 선택을 바꾸면 됩니다.
7. 나머지는 [ROADMAP](../ROADMAP.md)에 있습니다.

## 건드리면 안 되는 것

- **보관 태그.** `archive/2026-10-30/*` 540개에는 `main`에 없는 커밋이 있습니다.
- **`.gitignore`의 비밀 파일 항목.** JARVIS 관련 이름이 남아 있는 것은 PC에 있는 키와 설정 파일이 실수로 공개되지 않게 하기 위해서입니다.
- **`local_training/`.** 이름과 달리 경기 중에도 쓰는 생산·경제 모듈이 들어 있습니다.
- **README의 `VERIFIED-STATUS` 표시.** 그 사이는 자동 점검이 다시 씁니다.
- **승률 수치.** 실제로 치른 경기의 결과만 적으세요.

## 알아 두면 좋은 구조

- 러시 표시(`is_rush_detected`)는 `strategy_manager.py`가, 위협 단계(`threat.level`)는 `defense_coordinator.py`가 관리합니다. 서로의 값을 덮어쓰지 않게 하세요.
- 공격받는 일꾼은 `combat_manager.py`가 움직입니다. `defense_coordinator.py`에 있던 일꾼 대피는 같은 일꾼에게 반대 명령을 내리고 적 기지 쪽 광물로 보낼 수 있어 지웠습니다. 한 번도 실행된 적이 없던 코드입니다.

## 다 됐는지 확인하는 방법

```sh
python -m flake8 . --select=E9,F63,F7,F82 && python scripts/check_no_empty_logger_calls.py
python -m pytest
python create_arena_package.py --output-dir dist --name WickedZergBotPro_Arena.zip --no-open
```

올린 뒤에는 [GitHub Actions](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/actions)의 "Core bot readiness and README"가 초록색인지 확인합니다.
