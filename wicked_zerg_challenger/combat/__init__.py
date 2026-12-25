# -*- coding: utf-8 -*-
"""
Combat Package - 전투 시스템 모듈화

각 모듈의 역할:
- base_defense: 기지 방어 시스템
"""

try:
    from .base_defense import BaseDefenseSystem
except ImportError:
    BaseDefenseSystem = None

try:
    from .overlord_transport import OverlordTransport
except ImportError:
    OverlordTransport = None

try:
    from .roach_burrow_heal import RoachBurrowHeal
except ImportError:
    RoachBurrowHeal = None

__all__ = [
    "BaseDefenseSystem",
    "OverlordTransport",
    "RoachBurrowHeal",
]
