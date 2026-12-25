# -*- coding: utf-8 -*-
"""봇 코드가 불러오는 모듈과 이름이 실제로 있는지 확인한다.

없는 이름을 try/except ImportError로 감싸 두면 그 기능이 꺼진 채 경고 없이 경기가 진행된다.
"""

import ast
import importlib
import sys
from pathlib import Path

import pytest

BOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT))
OPTIONAL_PACKAGES = {"torch", "pyopencl", "swarm_rust_accel", "winreg", "requests"}
# 아직 정하지 못한 항목. 고치면 여기서 지운다.
KNOWN_MISSING = {
    # 실제 이름은 SpellCasterAutomation. 켜면 spell_unit_manager가 멈추므로 실제 경기로 비교한 뒤 정한다.
    ("bot_step_integration.py", "spellcaster_automation", "SpellcasterAutomation"),
    # 저장소에 올라온 적이 없는 모듈. 없으면 기본 동작을 쓴다.
    (
        "local_training/production_resilience.py",
        "local_training.opening_strategy_manager",
        "OpeningStrategy",
    ),
    (
        "local_training/production_resilience.py",
        "local_training.opening_strategy_manager",
        "OpeningStrategyManager",
    ),
    ("run_with_training.py", "monitoring.server_manager", "start_local_monitoring"),
    ("run_with_training.py", "utils.checkpoint_manager", "CheckpointManager"),
    (
        "run_with_training.py",
        "tools.training_session_manager",
        "TrainingSessionManager",
    ),
    (
        "run_with_training.py",
        "tools.extract_and_train_from_training",
        "TrainingDataExtractor",
    ),
}
MODULES = sorted(
    path.relative_to(BOT).as_posix()
    for path in BOT.rglob("*.py")
    if "tests" not in path.relative_to(BOT).parts
)


def _imported_names(source: str):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from ((alias.name, None) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield from ((node.module, alias.name) for alias in node.names)


def _exists(module: str, name) -> bool:
    try:
        if name is None or hasattr(importlib.import_module(module), name):
            return importlib.import_module(module) is not None
        importlib.import_module(f"{module}.{name}")
    except ImportError:
        return False
    return True


@pytest.mark.parametrize("path", MODULES)
def test_imported_names_exist(path):
    missing = {
        (path, module, name)
        for module, name in _imported_names(
            (BOT / path).read_text(encoding="utf-8-sig")
        )
        if module.split(".")[0] not in OPTIONAL_PACKAGES | {"tests"}
        and not _exists(module, name)
    }
    assert missing <= KNOWN_MISSING
