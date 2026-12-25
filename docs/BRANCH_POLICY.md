# 브랜치와 보관 기록

브랜치는 `main` 하나만 씁니다. 지운 파일과 옛 브랜치는 GitHub에 그대로 남아 있습니다.

## 정리 전 파일 되살리기

2026-12-25에 봇이 쓰지 않는 파일 2,458개를 지웠습니다. 지우기 직전 상태는 커밋 [`c28015bb`](https://github.com/sun475300-sudo/Swarm-control-in-sc2bot/tree/c28015bba1dc650eb10dc48bb02cb3461ed8901f)입니다.

```bash
git show c28015bba1dc650eb10dc48bb02cb3461ed8901f:경로/파일이름 > 파일이름      # 파일 하나
git checkout c28015bba1dc650eb10dc48bb02cb3461ed8901f -- 폴더이름              # 폴더 전체
```

| 지운 것 | 지금 쓰는 곳 |
| --- | --- |
| JARVIS 봇, MCP 서버, 거래 모듈 | [project-jarvis](https://github.com/sun475300-sudo/project-jarvis) |
| `sc2-ai-dashboard/`, `jarvis-diary/` | 같은 이름의 별도 저장소 |
| `sc2-mobile-app/`, `android_app/`, `monitoring/mobile_app_android/` | 이 커밋에만 있음 |
| `agent_inspector.py`, `integration_hub.py`, `voice_trading.py`, `notion_integration.py`, `mobile_api.py`, `sc2_coach.py`, `sc2_mcp_server.py`, `llm_trade_advisor.py`, `location_mcp_server.py`, `web_dashboard.py` 등 루트의 JARVIS 보조 파일 | 이 커밋에만 있음 |
| 언어·도구 예제 폴더, 실행 기록, 예전 보고서 | 이 커밋에만 있음 |

## 옛 브랜치 찾기

2026-10-30에 브랜치 540개를 `archive/2026-10-30/<이전 브랜치 이름>` 태그로 옮겼습니다. `main`에 합쳐지지 않은 커밋도 이 태그에 있으므로 지우지 마세요.

```bash
git fetch origin refs/tags/archive/2026-10-30/claude/cool-edison-RCIW1
git log --oneline main..FETCH_HEAD
```

브랜치가 다시 쌓이면 `scripts/consolidate_branches.py`로 정리합니다. 기본 실행은 계획만 보여 주고, `--apply --manifest <새 파일>`을 붙여야 태그로 보관한 뒤 지웁니다.
