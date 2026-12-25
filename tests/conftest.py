"""시험 공통 설정: 저장소 루트에서 불러오고, protobuf는 sc2와 맞는 파이썬 구현을 쓴다."""

import os
import sys
from pathlib import Path

os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
PROJECT_ROOT = Path(__file__).parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
